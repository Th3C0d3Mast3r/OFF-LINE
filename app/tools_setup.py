"""Detects yt-dlp / FFmpeg / Deno and can download them into the tools folder.

Downloads come only from the official release pages the setup scripts use:
  yt-dlp  https://github.com/yt-dlp/yt-dlp/releases
  FFmpeg  https://github.com/BtbN/FFmpeg-Builds/releases (LGPL builds)
  Deno    https://github.com/denoland/deno/releases
"""

import os
import platform
import shutil
import stat
import subprocess
import tarfile
import tempfile
import threading
import urllib.request
import uuid
import zipfile

import core

YT = "https://github.com/yt-dlp/yt-dlp/releases/latest/download/"
FF = "https://github.com/BtbN/FFmpeg-Builds/releases/download/latest/"
DENO = "https://github.com/denoland/deno/releases/latest/download/"

COMPONENTS = [
    {"id": "yt-dlp", "label": "yt-dlp", "required": True, "size": "about 25 MB",
     "about": "The downloader itself.", "bins": ["yt-dlp"]},
    {"id": "ffmpeg", "label": "FFmpeg + FFprobe", "required": True, "size": "about 100-200 MB",
     "about": "Converts audio and merges video with sound.", "bins": ["ffmpeg", "ffprobe"]},
    {"id": "deno", "label": "Deno", "required": False, "size": "about 45 MB",
     "about": "JavaScript runtime yt-dlp needs for full YouTube support.", "bins": ["deno"]},
]
COMPONENT_BY_ID = {c["id"]: c for c in COMPONENTS}


def platform_key():
    system = platform.system()
    machine = platform.machine().lower()
    arch = "arm64" if machine in ("arm64", "aarch64") else "x64" if machine in ("amd64", "x86_64") else machine
    return system, arch


def sources():
    """component id -> (kind, url). Missing id = no automatic install here."""
    system, arch = platform_key()
    if system == "Windows" and arch == "x64":
        return {"yt-dlp": ("file", YT + "yt-dlp.exe"),
                "ffmpeg": ("zip", FF + "ffmpeg-master-latest-win64-lgpl.zip"),
                "deno": ("zip", DENO + "deno-x86_64-pc-windows-msvc.zip")}
    if system == "Windows" and arch == "arm64":
        return {"yt-dlp": ("file", YT + "yt-dlp_arm64.exe"),
                "ffmpeg": ("zip", FF + "ffmpeg-master-latest-winarm64-lgpl.zip")}
    if system == "Linux" and arch == "x64":
        return {"yt-dlp": ("file", YT + "yt-dlp_linux"),
                "ffmpeg": ("tar", FF + "ffmpeg-master-latest-linux64-lgpl.tar.xz"),
                "deno": ("zip", DENO + "deno-x86_64-unknown-linux-gnu.zip")}
    if system == "Linux" and arch == "arm64":
        return {"yt-dlp": ("file", YT + "yt-dlp_linux_aarch64"),
                "ffmpeg": ("tar", FF + "ffmpeg-master-latest-linuxarm64-lgpl.tar.xz"),
                "deno": ("zip", DENO + "deno-aarch64-unknown-linux-gnu.zip")}
    if system == "Darwin":
        return {"yt-dlp": ("file", YT + "yt-dlp_macos"),
                "deno": ("zip", DENO + ("deno-aarch64-apple-darwin.zip" if arch == "arm64"
                                        else "deno-x86_64-apple-darwin.zip"))}
    return {}


def manual_commands():
    system, _ = platform_key()
    if system == "Windows":
        return [
            ["This project's setup script (installs into the project folder)", r".\setup.bat"],
            ["Or install system-wide with winget, then restart this app",
             "winget install yt-dlp.yt-dlp Gyan.FFmpeg DenoLand.Deno"],
        ]
    if system == "Darwin":
        return [["With Homebrew, then restart this app", "brew install yt-dlp ffmpeg deno"]]
    return [
        ["This project's setup script (installs into the project folder)", "sh setup.sh"],
        ["Or with apt + pip, then restart this app",
         'sudo apt install ffmpeg && python3 -m pip install -U "yt-dlp[default]"'],
        ["Deno (optional, recommended for YouTube)", "curl -fsSL https://deno.land/install.sh | sh"],
    ]


VERSION_ARGS = {"yt-dlp": ["--version"], "ffmpeg": ["-version"], "ffprobe": ["-version"],
                "deno": ["--version"], "node": ["--version"]}
_probe_cache = {}
_probe_lock = threading.Lock()


def probe(name, path):
    """Actually run the binary. Returns (works, version, problem). Cached per file version."""
    try:
        st = os.stat(path)
    except OSError:
        return False, None, "file disappeared"
    key = (path, st.st_mtime, st.st_size)
    with _probe_lock:
        if key in _probe_cache:
            return _probe_cache[key]
    kw = {"creationflags": 0x08000000} if core.IS_WINDOWS else {}
    try:
        r = subprocess.run([path] + VERSION_ARGS[name], capture_output=True, text=True, timeout=60,
                           encoding="utf-8", errors="replace", **kw)
        first = ((r.stdout or "").strip() or (r.stderr or "").strip()).splitlines()
        if r.returncode == 0 and first:
            words = first[0].split()
            if name in ("ffmpeg", "ffprobe") and "version" in words:
                ver = words[words.index("version") + 1]
            elif name == "deno" and len(words) > 1:
                ver = words[1]
            else:
                ver = words[0] if words else ""
            res = (True, ver[:40], None)
        else:
            res = (False, None, "exited with code %s" % r.returncode)
    except subprocess.TimeoutExpired:
        res = (False, None, "didn't respond within 60 s")
    except OSError as e:
        res = (False, None, "can't be started (%s)" % (e.strerror or e))
    with _probe_lock:
        _probe_cache[key] = res
    return res


def status():
    tools = core.find_tools()
    src = sources()
    names = [n for n in ("yt-dlp", "ffmpeg", "ffprobe", "deno", "node") if tools.get(n)]
    threads, results = [], {}

    def run(n):
        results[n] = probe(n, tools[n])
    for n in names:
        t = threading.Thread(target=run, args=(n,))
        t.start()
        threads.append(t)
    for t in threads:
        t.join()

    comps = []
    for c in COMPONENTS:
        located = all(tools.get(b) for b in c["bins"])
        problems = []
        for b in c["bins"]:
            if not tools.get(b):
                problems.append("%s not found" % b)
            elif not results[b][0]:
                problems.append("%s found at %s but %s" % (b, tools[b], results[b][2]))
        found = located and not problems
        version = results[c["bins"][0]][1] if found else None
        comps.append(dict(c, found=found, located=located, path=tools.get(c["bins"][0]), version=version,
                          problem="; ".join(problems) or None, auto=c["id"] in src))
    missing_required = [c["id"] for c in comps if c["required"] and not c["found"]]
    node_ok = bool(tools.get("node")) and results.get("node", (False,))[0]
    deno_ok = any(c["id"] == "deno" and c["found"] for c in comps)
    return {
        "components": comps,
        "ready": not missing_required,
        "missing_required": missing_required,
        "missing_labels": [COMPONENT_BY_ID[i]["label"] for i in missing_required],
        "node_fallback": bool(node_ok) and not deno_ok,
        "tools_dir": core.TOOLS_DIR,
        "writable": os.access(core.TOOLS_DIR, os.W_OK),
        "manual": manual_commands(),
        "platform": "%s %s" % platform_key(),
    }


class InstallJob:
    CHUNK = 256 * 1024

    def __init__(self, component_ids, dest_dir=None):
        src = sources()
        bad = [c for c in component_ids if c not in src]
        if bad:
            raise core.OptionError("Can't install %s automatically on this system" % ", ".join(bad))
        if not component_ids:
            raise core.OptionError("Nothing selected")
        self.id = uuid.uuid4().hex[:12]
        self.dest = dest_dir or core.TOOLS_DIR
        self.items = [{"id": c, "label": COMPONENT_BY_ID[c]["label"], "status": "queued", "done": 0,
                       "total": 0, "error": None} for c in component_ids]
        self.state = "queued"
        self._src = src
        self._cancel = threading.Event()
        self._lock = threading.Lock()

    def start(self):
        t = threading.Thread(target=self.run, daemon=True)
        t.start()
        return t

    def cancel(self):
        self._cancel.set()

    def snapshot(self):
        with self._lock:
            return {"id": self.id, "state": self.state, "dest": self.dest, "items": [dict(i) for i in self.items]}

    def run(self):
        self.state = "running"
        os.makedirs(self.dest, exist_ok=True)
        for item in self.items:
            if self._cancel.is_set():
                item["status"] = "cancelled"
                continue
            kind, url = self._src[item["id"]]
            tmp = tempfile.mkdtemp(prefix=".ytw-setup-", dir=self.dest)
            try:
                item["status"] = "downloading"
                archive = os.path.join(tmp, "download")
                self._download(url, archive, item)
                item["status"] = "installing"
                bins = COMPONENT_BY_ID[item["id"]]["bins"]
                if kind == "file":
                    self._place(archive, bins[0])
                else:
                    self._extract(kind, archive, bins, tmp)
                item["status"] = "done"
            except Exception as e:
                item["status"] = "cancelled" if self._cancel.is_set() else "error"
                item["error"] = str(e)
            finally:
                shutil.rmtree(tmp, ignore_errors=True)
        failed = any(i["status"] == "error" for i in self.items)
        self.state = "cancelled" if self._cancel.is_set() else ("error" if failed else "done")

    def _download(self, url, path, item):
        req = urllib.request.Request(url, headers={"User-Agent": "off-line-setup"})
        with urllib.request.urlopen(req, timeout=60) as r, open(path, "wb") as f:
            item["total"] = int(r.headers.get("Content-Length") or 0)
            while True:
                if self._cancel.is_set():
                    raise RuntimeError("Cancelled")
                chunk = r.read(self.CHUNK)
                if not chunk:
                    break
                f.write(chunk)
                item["done"] += len(chunk)
        if item["total"] and item["done"] != item["total"]:
            raise RuntimeError("Download was cut short")

    def _target(self, name):
        return os.path.join(self.dest, name + core.EXE)

    def _place(self, src, name):
        dst = self._target(name)
        os.chmod(src, os.stat(src).st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
        os.replace(src, dst)

    def _extract(self, kind, archive, bins, tmp):
        wanted = {b + core.EXE: b for b in bins}
        found = {}
        if kind == "zip":
            with zipfile.ZipFile(archive) as z:
                for info in z.infolist():
                    base = os.path.basename(info.filename)
                    if base in wanted and not info.is_dir():
                        out = os.path.join(tmp, base)
                        with z.open(info) as s, open(out, "wb") as d:
                            shutil.copyfileobj(s, d)
                        found[base] = out
        else:
            with tarfile.open(archive, "r:xz") as t:
                for m in t:
                    base = os.path.basename(m.name)
                    if base in wanted and m.isfile() and "/bin/" in "/" + m.name:
                        out = os.path.join(tmp, base)
                        with t.extractfile(m) as s, open(out, "wb") as d:
                            shutil.copyfileobj(s, d)
                        found[base] = out
        missing = [w for w in wanted if w not in found]
        if missing:
            raise RuntimeError("Archive didn't contain %s" % ", ".join(missing))
        for base, path in found.items():
            self._place(path, wanted[base])


def fmt_bytes(n):
    for unit in ("B", "KB", "MB", "GB"):
        if n < 1024 or unit == "GB":
            return ("%d %s" if unit == "B" else "%.1f %s") % (n, unit)
        n /= 1024.0


if __name__ == "__main__":
    import json
    print(json.dumps(status(), indent=2))
