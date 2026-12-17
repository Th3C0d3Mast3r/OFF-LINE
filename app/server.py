"""OFF-LINE web UI server. Standard library only.

    python app/server.py            # http://127.0.0.1:8765
    python app/server.py --port 9000 --open

Environment:
    YTW_HOST       bind address (default 127.0.0.1; Docker sets 0.0.0.0)
    YTW_PORT       port (default 8765)
    YTW_SAVE_ROOT  if set, the folder picker cannot leave this folder
                   (Docker sets it to the mounted downloads volume)
    YTW_IN_DOCKER  "1" hides host-only features (open folder, browser cookies)
    YTW_TOOLS_DIR  where yt-dlp/ffmpeg/deno are looked for and installed
    YTW_PASSWORD   if set, every request needs it (browser login prompt).
                   REQUIRED whenever the server is reachable from other machines.
    YTW_ALLOWED_HOSTS  extra host names the UI may be opened under, comma
                   separated (e.g. offline.lan,.home.arpa). IP addresses and
                   localhost always work. Guards against DNS rebinding.
    YTW_PUBLISHED_BIND  (Docker) the host interface the port is published on;
                   docker-compose.yml fills it in. Anything but loopback
                   counts as exposed and needs YTW_PASSWORD.
"""

import argparse
import base64
import hmac
import ipaddress
import json
import mimetypes
import os
import string
import subprocess
import sys
import threading
import time
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import core  # noqa: E402
import tools_setup  # noqa: E402

WEB_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "web")
SAVE_ROOT = os.path.realpath(os.environ["YTW_SAVE_ROOT"]) if os.environ.get("YTW_SAVE_ROOT") else None
IN_DOCKER = os.environ.get("YTW_IN_DOCKER") == "1"
# What /downloads is called on the host (compose passes OFFLINE_DOWNLOADS through).
HOST_DOWNLOADS = os.environ.get("YTW_HOST_DOWNLOADS") or ""

PASSWORD = os.environ.get("YTW_PASSWORD") or ""
ALLOWED_HOSTS = [h.strip().lower() for h in os.environ.get("YTW_ALLOWED_HOSTS", "").split(",") if h.strip()]
EXPOSED = False  # set in main(): reachable from other machines?

MAX_ACTIVE_JOBS = 3
MAX_URLS_PER_JOB = 1000
MAX_KEPT_JOBS = 100
FAILS = {}  # client ip -> [count, first failure time]
FAILS_LOCK = threading.Lock()
LOCKOUT_AFTER, LOCKOUT_WINDOW = 10, 600

CSP = ("default-src 'self'; script-src 'self'; style-src 'self' https://fonts.googleapis.com; "
       "font-src 'self' https://fonts.gstatic.com; img-src 'self' data:; connect-src 'self'; "
       "object-src 'none'; base-uri 'none'; form-action 'self'; frame-ancestors 'none'")

JOBS = {}
INSTALLS = {}
JOBS_LOCK = threading.Lock()
VERSION = {}  # yt-dlp path -> version string


def tools():
    """Fresh lookup each time, so newly installed binaries are picked up."""
    return core.find_tools()


# --------------------------------------------------------------------------- #
#  Filesystem helpers (folder picker)
# --------------------------------------------------------------------------- #

class FsError(Exception):
    pass


def _inside_root(path):
    if not SAVE_ROOT:
        return True
    real = os.path.realpath(path)
    return real == SAVE_ROOT or real.startswith(SAVE_ROOT.rstrip(os.sep) + os.sep)


def resolve_dir(path):
    if not path:
        path = SAVE_ROOT or os.path.expanduser("~")
    path = os.path.abspath(os.path.expanduser(path))
    if not _inside_root(path):
        raise FsError("That folder is outside the allowed save area (%s)" % SAVE_ROOT)
    return path


def quick_places():
    if SAVE_ROOT:
        return [{"label": "Downloads volume", "path": SAVE_ROOT}]
    home = os.path.expanduser("~")
    places = [{"label": "Home", "path": home}]
    for name in ("Music", "Downloads", "Videos", "Desktop", "Documents"):
        p = os.path.join(home, name)
        if os.path.isdir(p):
            places.append({"label": name, "path": p})
    places.append({"label": "This project", "path": os.path.join(core.PROJECT_ROOT, "downloads")})
    if core.IS_WINDOWS:
        for letter in string.ascii_uppercase:
            drive = letter + ":\\"
            if os.path.exists(drive):
                places.append({"label": "Drive " + letter + ":", "path": drive})
    else:
        places.append({"label": "/ (root)", "path": "/"})
        for mnt in ("/mnt", "/media", "/Volumes"):
            if os.path.isdir(mnt):
                places.append({"label": mnt, "path": mnt})
    return places


def list_dir(path):
    path = resolve_dir(path)
    exists = os.path.isdir(path)
    dirs = []
    if exists:
        try:
            with os.scandir(path) as it:
                for e in it:
                    try:
                        if e.is_dir() and not e.name.startswith((".", "$")):
                            dirs.append(e.name)
                    except OSError:
                        pass
        except PermissionError:
            raise FsError("No permission to open that folder")
    dirs.sort(key=str.lower)
    parent = os.path.dirname(path)
    if parent == path or not _inside_root(parent):
        parent = None
    writable = exists and os.access(path, os.W_OK)
    return {"path": path, "parent": parent, "dirs": dirs, "exists": exists, "writable": writable,
            "sep": os.sep, "access": None if writable else docker_access(path)}


def docker_access(path):
    """Inside Docker: explain who owns a folder we can't write to, and how to fix it."""
    if not IN_DOCKER or not hasattr(os, "getuid"):
        return None
    try:
        st = os.stat(path)
    except OSError:
        return None
    if os.access(path, os.W_OK):
        return None
    return {"uid": os.getuid(), "gid": os.getgid(), "owner_uid": st.st_uid, "owner_gid": st.st_gid,
            "host": HOST_DOWNLOADS or "./downloads"}


def make_dir(parent, name):
    name = (name or "").strip()
    if not name or name in (".", "..") or any(c in name for c in '/\\:*?"<>|'):
        raise FsError("Pick a folder name without / \\ : * ? \" < > |")
    target = os.path.join(resolve_dir(parent), name)
    if not _inside_root(target):
        raise FsError("Not allowed there")
    try:
        os.makedirs(target, exist_ok=True)
    except PermissionError:
        raise FsError("No permission to create a folder here. See the note under the folder list.")
    return target


# --------------------------------------------------------------------------- #
#  Network-exposure guards
# --------------------------------------------------------------------------- #

def _is_loopback(host):
    host = (host or "").strip("[]")
    if host in ("localhost", ""):
        return host == "localhost"
    try:
        return ipaddress.ip_address(host).is_loopback
    except ValueError:
        return False


def host_allowed(host_header):
    """Only answer to IPs, localhost or configured names (stops DNS rebinding)."""
    if not host_header:
        return False
    h = host_header.strip().lower()
    if h.startswith("["):
        h = h[1:h.find("]")] if "]" in h else h
    elif h.count(":") == 1:
        h = h.split(":", 1)[0]
    try:
        ipaddress.ip_address(h)
        return True
    except ValueError:
        pass
    if h == "localhost" or h.endswith(".localhost"):
        return True
    return any(h == a or (a.startswith(".") and h.endswith(a)) for a in ALLOWED_HOSTS)


def check_public_urls(urls):
    """When exposed, refuse links that point into the private network (SSRF)."""
    import socket
    from urllib.parse import urlsplit
    bad = []
    for u in urls:
        host = urlsplit(u).hostname or ""
        try:
            infos = socket.getaddrinfo(host, None)
        except OSError:
            continue  # yt-dlp will report the DNS failure itself
        for info in infos:
            ip = ipaddress.ip_address(info[4][0].split("%")[0])
            if not ip.is_global or ip.is_multicast:
                bad.append(u)
                break
    if bad:
        raise core.OptionError("Links to local or private network addresses aren't allowed: %s" % ", ".join(bad[:3]))


# --------------------------------------------------------------------------- #
#  HTTP handler
# --------------------------------------------------------------------------- #

class Handler(BaseHTTPRequestHandler):
    server_version = "OFF-LINE"
    sys_version = ""
    timeout = 60  # drop clients that stall mid-request

    def end_headers(self):
        self.send_header("Content-Security-Policy", CSP)
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("Cross-Origin-Opener-Policy", "same-origin")
        self.send_header("Cross-Origin-Resource-Policy", "same-origin")
        super().end_headers()

    def _guard(self):
        """Host check and login. Returns True if the request may go on."""
        if not host_allowed(self.headers.get("Host")):
            self._error("Unknown host name. Add it to YTW_ALLOWED_HOSTS to use it.", 421)
            return False
        if urlparse(self.path).path == "/healthz" or not PASSWORD:
            return True
        ip = self.client_address[0]
        with FAILS_LOCK:
            rec = FAILS.get(ip)
            if rec and time.time() - rec[1] > LOCKOUT_WINDOW:
                FAILS.pop(ip, None)
                rec = None
            if rec and rec[0] >= LOCKOUT_AFTER:
                self._error("Too many wrong passwords. Try again in a few minutes.", 429)
                return False
        auth = self.headers.get("Authorization") or ""
        ok = False
        if auth.startswith("Basic "):
            try:
                given = base64.b64decode(auth[6:], validate=True).decode("utf-8").partition(":")[2]
                ok = hmac.compare_digest(given.encode("utf-8"), PASSWORD.encode("utf-8"))
            except (ValueError, UnicodeDecodeError):
                ok = False
        if ok:
            with FAILS_LOCK:
                FAILS.pop(ip, None)
            return True
        if auth:
            with FAILS_LOCK:
                rec = FAILS.setdefault(ip, [0, time.time()])
                rec[0] += 1
            time.sleep(0.5)
        body = b"Login required"
        self.send_response(401)
        self.send_header("WWW-Authenticate", 'Basic realm="OFF-LINE", charset="UTF-8"')
        self.send_header("Content-Type", "text/plain; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)
        return False

    def log_message(self, fmt, *args):  # quieter console
        if "/api/jobs/" in str(args[0] if args else "") or "/api/tools/install/" in str(args[0] if args else ""):
            return
        sys.stderr.write("  %s\n" % (fmt % args))

    # -- helpers
    def _json(self, data, status=200):
        body = json.dumps(data).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def _error(self, msg, status=400):
        self._json({"error": msg}, status)

    def _body(self):
        n = int(self.headers.get("Content-Length") or 0)
        if n > 2_000_000:
            raise ValueError("Request too large")
        raw = self.rfile.read(n) if n else b"{}"
        return json.loads(raw.decode("utf-8") or "{}")

    def _same_origin(self):
        # Blocks other websites from driving this local API with form posts.
        origin = self.headers.get("Origin")
        if not origin:
            return True
        return urlparse(origin).netloc == self.headers.get("Host")

    # -- routes
    def do_GET(self):
        if not self._guard():
            return
        u = urlparse(self.path)
        q = {k: v[0] for k, v in parse_qs(u.query).items()}
        try:
            if u.path == "/healthz":
                return self._json({"ok": True})
            if u.path == "/api/info":
                t = tools()
                if t["yt-dlp"] and t["yt-dlp"] not in VERSION:
                    VERSION[t["yt-dlp"]] = core.ytdlp_version(t) or ""
                return self._json({
                    "ytdlp": t["yt-dlp"], "ytdlp_version": VERSION.get(t["yt-dlp"], ""),
                    "ffmpeg": bool(t["ffmpeg"] and t["ffprobe"]),
                    "js_runtime": "deno" if t["deno"] else ("node" if t["node"] else None),
                    "platform": "docker" if IN_DOCKER else sys.platform,
                    "remote": EXPOSED,
                    "host_downloads": HOST_DOWNLOADS,
                    "save_root": SAVE_ROOT, "default_dir": core.default_save_dir(),
                    "disclaimer": core.DISCLAIMER,
                })
            if u.path == "/api/options":
                opts = core.OPTIONS
                if IN_DOCKER or EXPOSED:
                    opts = [o for o in opts if o["id"] != "cookies_from_browser"]
                return self._json({"groups": core.GROUPS, "options": opts, "presets": core.PRESETS})
            if u.path == "/api/tools":
                return self._json(tools_setup.status())
            if u.path.startswith("/api/tools/install/"):
                inst = INSTALLS.get(u.path.rsplit("/", 1)[1])
                if not inst:
                    return self._error("No such install", 404)
                return self._json(inst.snapshot())
            if u.path == "/api/fs":
                return self._json(dict(list_dir(q.get("path")), places=quick_places()))
            if u.path.startswith("/api/jobs/"):
                job = JOBS.get(u.path.rsplit("/", 1)[1])
                if not job:
                    return self._error("No such job", 404)
                return self._json(job.snapshot(int(q.get("since", 0) or 0)))
            return self._static(u.path)
        except FsError as e:
            return self._error(str(e))
        except Exception as e:
            return self._error("Server error: %s" % e, 500)

    def do_POST(self):
        if not self._guard():
            return
        # JSON content type forces a CORS preflight, so other sites can't post here.
        if not self._same_origin() or "application/json" not in (self.headers.get("Content-Type") or ""):
            return self._error("Cross-origin or non-JSON request refused", 403)
        u = urlparse(self.path)
        try:
            body = self._body()
            if u.path == "/api/fs/mkdir":
                return self._json({"path": make_dir(body.get("parent"), body.get("name"))})
            if u.path == "/api/preview":
                dest = body.get("dest") or core.default_save_dir()
                return self._json({"command": core.command_preview(body.get("options"), dest, body.get("urls"))})
            if u.path == "/api/jobs":
                return self._start_job(body)
            if u.path.startswith("/api/jobs/") and u.path.endswith("/cancel"):
                job = JOBS.get(u.path.split("/")[3])
                if not job:
                    return self._error("No such job", 404)
                job.cancel()
                return self._json({"ok": True})
            if u.path == "/api/tools/install":
                if any(i.state == "running" for i in INSTALLS.values()):
                    raise core.OptionError("An install is already running")
                inst = tools_setup.InstallJob(list(body.get("components") or []))
                INSTALLS[inst.id] = inst
                inst.start()
                return self._json({"id": inst.id})
            if u.path.startswith("/api/tools/install/") and u.path.endswith("/cancel"):
                inst = INSTALLS.get(u.path.split("/")[4])
                if inst:
                    inst.cancel()
                return self._json({"ok": True})
            if u.path == "/api/open-folder":
                return self._open_folder(body.get("path"))
            return self._error("Not found", 404)
        except (core.OptionError, FsError, ValueError) as e:
            return self._error(str(e))
        except Exception as e:
            return self._error("Server error: %s" % e, 500)

    def _start_job(self, body):
        st = tools_setup.status()
        if not st["ready"]:
            raise core.OptionError("Can't start: %s not installed or not working" % " and ".join(st["missing_labels"]))
        urls, bad = core.clean_urls(body.get("urls"))
        if bad:
            raise core.OptionError("These don't look like links: %s" % ", ".join(bad[:5]))
        if not urls:
            raise core.OptionError("Add at least one URL")
        if len(urls) > MAX_URLS_PER_JOB:
            raise core.OptionError("That's more than %d links in one go; split it up" % MAX_URLS_PER_JOB)
        if EXPOSED or IN_DOCKER:
            check_public_urls(urls)
            proxy = str((body.get("options") or {}).get("proxy") or "").strip()
            if proxy:
                check_public_urls([proxy if "://" in proxy else "http://" + proxy])
        dest = resolve_dir(body.get("dest"))
        os.makedirs(dest, exist_ok=True)
        if not os.access(dest, os.W_OK):
            raise FsError("Can't write to %s" % dest)
        options = body.get("options") or {}
        if IN_DOCKER or EXPOSED:
            options.pop("cookies_from_browser", None)
        with JOBS_LOCK:
            if sum(j.state in ("queued", "running") for j in JOBS.values()) >= MAX_ACTIVE_JOBS:
                raise core.OptionError("%d downloads are already running; wait for one to finish" % MAX_ACTIVE_JOBS)
            job = core.Job(urls, dest, options, tools())
            JOBS[job.id] = job
            done = [k for k, j in JOBS.items() if j.state in ("done", "cancelled")]
            for k in done[:max(0, len(JOBS) - MAX_KEPT_JOBS)]:
                JOBS.pop(k, None)
        job.start()
        return self._json({"id": job.id})

    def _open_folder(self, path):
        if IN_DOCKER or EXPOSED:
            raise FsError("Open the folder on the machine that runs OFF-LINE")
        path = resolve_dir(path)
        if not os.path.isdir(path):
            raise FsError("Folder doesn't exist yet")
        if core.IS_WINDOWS:
            os.startfile(path)  # noqa
        elif sys.platform == "darwin":
            subprocess.Popen(["open", path])
        else:
            subprocess.Popen(["xdg-open", path])
        return self._json({"ok": True})

    def _static(self, path):
        if path in ("", "/"):
            path = "/index.html"
        full = os.path.realpath(os.path.join(WEB_DIR, path.lstrip("/")))
        if not full.startswith(os.path.realpath(WEB_DIR)) or not os.path.isfile(full):
            return self._error("Not found", 404)
        ctype = mimetypes.guess_type(full)[0] or "application/octet-stream"
        if ctype.startswith("text/") or ctype in ("application/javascript",):
            ctype += "; charset=utf-8"
        with open(full, "rb") as f:
            data = f.read()
        self.send_response(200)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-cache")
        self.end_headers()
        self.wfile.write(data)


def main():
    ap = argparse.ArgumentParser(description="OFF-LINE web UI (a wrapper around yt-dlp)")
    ap.add_argument("--host", default=os.environ.get("YTW_HOST", "127.0.0.1"))
    ap.add_argument("--port", type=int, default=int(os.environ.get("YTW_PORT", "8765")))
    ap.add_argument("--open", action="store_true", help="open the browser")
    ap.add_argument("--tools-dir", help="where to look for / install yt-dlp, ffmpeg, deno (default: project folder)")
    a = ap.parse_args()
    if a.tools_dir:
        core.TOOLS_DIR = os.path.abspath(a.tools_dir)
    global EXPOSED
    if IN_DOCKER:
        # Inside a container we always bind 0.0.0.0; what matters is where Docker publishes it.
        EXPOSED = not _is_loopback(os.environ.get("YTW_PUBLISHED_BIND", ""))
    else:
        EXPOSED = not _is_loopback(a.host)
    if EXPOSED and not PASSWORD and os.environ.get("YTW_ALLOW_NO_PASSWORD") != "1":
        sys.exit("\n  OFF-LINE refuses to start: it would be reachable from other machines\n"
                 "  (%s) without a password, and it can read folders and write files.\n\n"
                 "  Either keep it local (bind 127.0.0.1), or set YTW_PASSWORD\n"
                 "  (Docker: OFFLINE_PASSWORD in .env). See README > Security.\n"
                 % (("published on " + (os.environ.get("YTW_PUBLISHED_BIND") or "an unknown interface"))
                    if IN_DOCKER else ("bound to " + a.host)))
    if PASSWORD and len(PASSWORD) < 10:
        sys.exit("\n  YTW_PASSWORD is too short; use at least 10 characters.\n")
    mimetypes.add_type("application/javascript", ".js")
    mimetypes.add_type("text/css", ".css")
    srv = ThreadingHTTPServer((a.host, a.port), Handler)
    url = "http://%s:%d" % ("localhost" if a.host in ("0.0.0.0", "127.0.0.1") else a.host, a.port)
    print("\n  OFF-LINE is live at %s" % url)
    t = tools()
    print("  yt-dlp: %s" % (t["yt-dlp"] or "not found - the UI will offer to set it up"))
    print("  ffmpeg: %s" % (t["ffmpeg"] or "not found - the UI will offer to set it up"))
    if SAVE_ROOT:
        problem = docker_access(SAVE_ROOT)
        if problem:
            print("  WARNING: %s is not writable by this container (runs as %d:%d, folder owned by %d:%d)."
                  % (SAVE_ROOT, problem["uid"], problem["gid"], problem["owner_uid"], problem["owner_gid"]))
            print("  Fix on the host:  sudo chown -R %d:%d %s" % (problem["uid"], problem["gid"], problem["host"]))
            print("  or rebuild as your user:  OFFLINE_UID=$(id -u) OFFLINE_GID=$(id -g) docker compose up -d --build")
        elif HOST_DOWNLOADS:
            print("  Downloads: %s (host)  =  %s (container)" % (HOST_DOWNLOADS, SAVE_ROOT))
    if EXPOSED:
        print("  Exposed to the network: %s" % ("password required" if PASSWORD else
                                                "NO PASSWORD (YTW_ALLOW_NO_PASSWORD=1)"))
    print("  Press Ctrl+C to stop.\n")
    if a.open:
        threading.Timer(0.6, lambda: webbrowser.open(url)).start()
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        print("\n  Bye!")
        for j in JOBS.values():
            j.cancel()


if __name__ == "__main__":
    main()
