"""OFF-LINE interactive CLI, a wrapper around yt-dlp. Standard library only.

    python app/cli.py                       # guided, step by step
    python app/cli.py -d ~/Music --preset mp3 URL [URL ...]
    python app/cli.py -f urls.txt --set audio_format=flac --set embed_chapters=true -y
    python app/cli.py --list-options
"""

import argparse
import os
import shutil
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import core  # noqa: E402
import tools_setup  # noqa: E402

# --------------------------------------------------------------------------- #
#  Colors
# --------------------------------------------------------------------------- #
if core.IS_WINDOWS:
    os.system("")  # enables ANSI escapes in Windows 10+ consoles
COLOR = sys.stdout.isatty() and not os.environ.get("NO_COLOR")
try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass


def c(code, s):
    return "\033[%sm%s\033[0m" % (code, s) if COLOR else s


Y = lambda s: c("1;33", s)   # noqa: E731
CY = lambda s: c("1;36", s)  # noqa: E731
M = lambda s: c("1;35", s)   # noqa: E731
G = lambda s: c("1;32", s)   # noqa: E731
R = lambda s: c("1;31", s)   # noqa: E731
DIM = lambda s: c("2", s)    # noqa: E731
B = lambda s: c("1", s)      # noqa: E731

BANNER = r"""
   ___  _____ _____     _     ___ _   _ _____
  / _ \|  ___|  ___|   | |   |_ _| \ | | ____|
 | | | | |_  | |_ _____| |    | ||  \| |  _|
 | |_| |  _| |  _|_____| |___ | || |\  | |___
  \___/|_|   |_|       |_____|___|_| \_|_____|
       a friendly face for yt-dlp
"""


def width():
    return min(shutil.get_terminal_size((80, 20)).columns, 100)


def boxed(title, lines, color=Y):
    w = width() - 4
    print(color("+" + "=" * (w + 2) + "+"))
    print(color("| ") + B(title.ljust(w)) + color(" |"))
    print(color("+" + "-" * (w + 2) + "+"))
    for ln in lines:
        for chunk in wrap(ln, w):
            print(color("| ") + chunk.ljust(w) + color(" |"))
    print(color("+" + "=" * (w + 2) + "+"))


def wrap(text, w):
    import textwrap
    return textwrap.wrap(text, w) or [""]


def shout(word, color=M):
    print("\n  " + color("*** " + word + " ***") + "\n")


def ask(prompt, default=None):
    hint = DIM(" [%s]" % default) if default not in (None, "") else ""
    try:
        ans = input(CY("  > ") + prompt + hint + " ")
    except EOFError:
        ans = ""
    ans = ans.strip()
    return ans if ans else (default if default is not None else "")


def yes(prompt, default=True):
    d = "Y/n" if default else "y/N"
    ans = ask(prompt + DIM(" (%s)" % d)).lower()
    if not ans:
        return default
    return ans.startswith("y")


# --------------------------------------------------------------------------- #
#  Steps
# --------------------------------------------------------------------------- #

def intro():
    print(Y(BANNER))
    boxed("HOLD UP! A WORD FROM THE NARRATOR", [
        "OFF-LINE is a WRAPPER built on top of yt-dlp.",
        "yt-dlp is the real hero: it finds the streams and downloads them; FFmpeg converts them. "
        "We just drew a nicer costume on it.",
        "Credit: the yt-dlp contributors (github.com/yt-dlp/yt-dlp) and the FFmpeg project (ffmpeg.org). "
        "Not affiliated with YouTube, yt-dlp or FFmpeg.",
        "Only download content you own or have permission to copy.",
    ])
    time.sleep(0.3)


def setup_gate(interactive, auto=False):
    """Make sure yt-dlp and FFmpeg exist before anything else. Returns True if ready."""
    st = tools_setup.status()
    if st["ready"] and not auto:
        return True
    shout("CHECKING THE TOOLBOX", CY)
    for comp in st["components"]:
        mark = G("found  ") if comp["found"] else (R("missing") if comp["required"] else Y("missing"))
        extra = DIM(comp["path"]) if comp["found"] else DIM("(%s) %s" % (
            "required" if comp["required"] else "optional", comp["about"]))
        print("   %s  %-18s %s" % (mark, comp["label"], extra))
    if st["node_fallback"]:
        print(DIM("   Node.js was found and will be used instead of Deno."))
    if st["ready"] and not auto:
        return True
    todo = [c for c in st["components"] if not c["found"] and c["auto"]
            and (c["required"] or not st["node_fallback"])]
    if auto:
        choice = "1"
    elif not interactive:
        print_manual(st)
        print(R("\n  Missing required tools. Install them, or rerun with --install-tools."))
        return False
    else:
        print("\n  How do you want to set them up?")
        print("     %s %s" % (M("1)"), "Download and set them up for me (into %s)" % st["tools_dir"]))
        print("     %s %s" % (M("2)"), "Show me the commands, I'll do it myself"))
        print("     %s %s" % (M("3)"), "Quit"))
        choice = ask("Pick:", "1")
    if choice == "2":
        print_manual(st)
        return False
    if choice != "1":
        return False
    if not todo:
        print(Y("  Nothing can be installed automatically on this system."))
        print_manual(st)
        return False
    if not st["writable"]:
        print(R("  Can't write to %s" % st["tools_dir"]))
        return False
    return install_tools([c["id"] for c in todo])


def print_manual(st):
    print("\n  " + B("Set them up yourself with one of these:"))
    for label, cmd in st["manual"]:
        print("   " + DIM(label))
        print("     " + CY(cmd))
    print(DIM("  Then run this again."))


def install_tools(ids):
    job = tools_setup.InstallJob(ids)
    print()
    t = job.start()
    shown = {}
    try:
        while True:
            alive = t.is_alive()
            for it in job.snapshot()["items"]:
                key = it["id"]
                if it["status"] == "downloading":
                    pct = (it["done"] * 100.0 / it["total"]) if it["total"] else 0
                    line = "  %-18s %5.1f%%  %s" % (it["label"], pct, tools_setup.fmt_bytes(it["done"]))
                    if COLOR:
                        sys.stdout.write("\r" + line.ljust(60))
                        sys.stdout.flush()
                    shown[key] = "downloading"
                elif it["status"] in ("done", "error", "cancelled") and shown.get(key) != it["status"]:
                    if COLOR:
                        sys.stdout.write("\r" + " " * 60 + "\r")
                    word = G("installed") if it["status"] == "done" else R(it["status"] + ": " + (it["error"] or ""))
                    print("  %-18s %s" % (it["label"], word))
                    shown[key] = it["status"]
            if not alive:
                break
            time.sleep(0.2)
    except KeyboardInterrupt:
        job.cancel()
        t.join(10)
        print(R("\n  Setup cancelled."))
        return False
    ok = tools_setup.status()["ready"]
    print(G("\n  Toolbox ready.") if ok else R("\n  Setup didn't finish. Try again or use the manual commands."))
    return ok


def step_urls(initial):
    urls = list(initial)
    shout("PANEL 1: GATHER THE LOOT")
    print("  Paste links one per line (several on one line works too).")
    print("  " + DIM("Commands: 'list', 'del N', 'file PATH' to import, empty line when done."))
    while True:
        if urls:
            print(DIM("  (%d link%s so far)" % (len(urls), "" if len(urls) == 1 else "s")))
        line = ask("URL #%d:" % (len(urls) + 1))
        if not line:
            if urls:
                return urls
            print(R("  Need at least one link!"))
            continue
        low = line.lower()
        if low == "list":
            for i, u in enumerate(urls, 1):
                print("   %s %s" % (M("%2d." % i), u))
            continue
        if low.startswith("del "):
            try:
                removed = urls.pop(int(line[4:]) - 1)
                print(G("  Removed ") + removed)
            except (ValueError, IndexError):
                print(R("  No such number"))
            continue
        if low.startswith("file "):
            path = os.path.expanduser(line[5:].strip().strip('"'))
            try:
                with open(path, encoding="utf-8") as f:
                    good, bad = core.clean_urls(f.read().splitlines())
                urls += good
                print(G("  Imported %d link(s)" % len(good)) + (R(", skipped %d" % len(bad)) if bad else ""))
            except OSError as e:
                print(R("  %s" % e))
            continue
        good, bad = core.clean_urls(line.replace(",", " ").split())
        for u in good:
            if u in urls:
                print(Y("  (duplicate) ") + u)
        urls += good
        if good:
            print(G("  + BAM! added %d" % len(good)))
        for b in bad:
            print(R("  ! not a link: ") + b)


def step_folder(initial):
    shout("PANEL 2: PICK THE HIDEOUT")
    print("  Where should files land? Relative paths are from: " + DIM(os.getcwd()))
    while True:
        path = ask("Save folder:", initial or core.default_save_dir())
        path = os.path.abspath(os.path.expanduser(path.strip('"')))
        if os.path.isdir(path):
            if os.access(path, os.W_OK):
                print(G("  Saving to ") + path)
                return path
            print(R("  That folder is read-only."))
            continue
        if yes("'%s' doesn't exist. Create it?" % path):
            try:
                os.makedirs(path, exist_ok=True)
                return path
            except OSError as e:
                print(R("  %s" % e))


def _fmt_value(o, v):
    if o["type"] == "bool":
        return G("on") if v else DIM("off")
    if o["type"] == "select":
        return dict((a, b) for a, b in o["choices"]).get(v, v)
    if o["type"] == "multi":
        return ", ".join(v) if v else DIM("none")
    return v if v not in ("", None) else DIM("(blank)")


def ask_option(o, current):
    print("\n  " + B(o["label"]) + DIM("  · " + o.get("help", "")))
    t = o["type"]
    if t == "bool":
        return yes("Enable?", bool(current))
    if t == "select":
        for i, (val, label) in enumerate(o["choices"], 1):
            mark = Y(" <") if val == current else ""
            print("     %s %s%s" % (M("%d)" % i), label, mark))
        while True:
            ans = ask("Pick 1-%d:" % len(o["choices"]), str([x[0] for x in o["choices"]].index(current) + 1))
            if ans.isdigit() and 1 <= int(ans) <= len(o["choices"]):
                return o["choices"][int(ans) - 1][0]
            if ans in [x[0] for x in o["choices"]]:
                return ans
            print(R("  Pick a number from the list"))
    if t == "multi":
        for i, (val, label) in enumerate(o["choices"], 1):
            print("     %s %s%s" % (M("%d)" % i), label, Y(" *") if val in current else ""))
        cur = ",".join(str([x[0] for x in o["choices"]].index(v) + 1) for v in current)
        ans = ask("Numbers, comma separated ('-' for none):", cur or "-")
        if ans.strip() in ("-", ""):
            return []
        out = []
        for part in ans.split(","):
            part = part.strip()
            if part.isdigit() and 1 <= int(part) <= len(o["choices"]):
                out.append(o["choices"][int(part) - 1][0])
        return out
    hint = o.get("placeholder", "")
    ans = ask("Value%s ('-' to clear):" % (DIM(" e.g. " + hint) if hint else ""), current)
    return "" if ans == "-" else ans


def visible(o, values):
    return all(values.get(k) in allowed for k, allowed in (o.get("show_if") or {}).items())


def step_options(values, dest, urls):
    shout("PANEL 3: SUIT UP WITH GADGETS")
    presets = list(core.PRESETS.items())
    print("  Quick presets:")
    for i, (key, p) in enumerate(presets, 1):
        print("     %s %s" % (M("%d)" % i), p["label"]))
    print("     %s %s" % (M("%d)" % (len(presets) + 1)), "Customize everything, panel by panel"))
    ans = ask("Pick:", "1")
    if ans.isdigit() and 1 <= int(ans) <= len(presets):
        values.update(presets[int(ans) - 1][1]["values"])
        if not yes("Fine-tune anything else?", False):
            return values
    elif ans.isdigit() and int(ans) == len(presets) + 1:
        pass
    groups = core.GROUPS
    while True:
        print()
        for i, g in enumerate(groups, 1):
            changed = [o for o in core.OPTIONS if o["group"] == g["id"] and values[o["id"]] != o["default"]]
            print("     %s %-18s %s%s" % (M("%2d)" % i), B(g["title"]), DIM(g["blurb"]),
                                         Y("  (%d changed)" % len(changed)) if changed else ""))
        print("     %s %s" % (M(" p)"), "Preview the yt-dlp command"))
        print("     %s %s" % (M(" g)"), G("GO! Start downloading")))
        ans = ask("Open a panel:", "g").lower()
        if ans == "g":
            try:
                core.build_args(values, dest)
                return values
            except core.OptionError as e:
                print(R("  Problem: %s" % e))
                continue
        if ans == "p":
            preview(values, dest, urls)
            continue
        if not ans.isdigit() or not 1 <= int(ans) <= len(groups):
            continue
        g = groups[int(ans) - 1]
        boxed(g["title"].upper(), [g["blurb"]], CY)
        for o in core.OPTIONS:
            if o["group"] == g["id"] and visible(o, values):
                values[o["id"]] = ask_option(o, values[o["id"]])
                try:
                    values = core.normalize(values)
                except core.OptionError as e:
                    print(R("  %s, reset to default" % e))
                    values[o["id"]] = o["default"]


def preview(values, dest, urls):
    try:
        print("\n" + DIM("  $ ") + core.command_preview(values, dest, urls[:1] if len(urls) == 1 else ["<each url>"]))
    except core.OptionError as e:
        print(R("  Problem: %s" % e))


# --------------------------------------------------------------------------- #
#  Running
# --------------------------------------------------------------------------- #

def run_job(urls, dest, values, verbose=False):
    shout("PANEL 4: ACTION!", Y)
    tools = core.find_tools()
    if not tools["yt-dlp"]:
        print(R("  yt-dlp not found. Run setup.bat / setup.sh first, or put yt-dlp on PATH."))
        return 2
    if not (tools["ffmpeg"] and tools["ffprobe"]):
        print(Y("  Heads up: FFmpeg not found. Audio conversion and merging will fail."))
    job = core.Job(urls, dest, values, tools)
    total = len(urls)
    last_draw = [0.0]

    def clr():
        if COLOR:
            sys.stdout.write("\r" + " " * width() + "\r")

    def draw(idx, force=False):
        now = time.time()
        if not force and now - last_draw[0] < 0.1:
            return
        last_draw[0] = now
        it = job.items[idx]
        w = max(10, width() - 52)
        pct = it["percent"] or 0
        filled = int(w * pct / 100)
        bar = G("#" * filled) + DIM("-" * (w - filled))
        tail = it["phase"] if it["phase"] and it["phase"] != "downloading" else "%5.1f%% %s %s" % (
            pct, it["speed"], ("ETA " + it["eta"]) if it["eta"] else "")
        line = "  [%s] %s" % (bar, tail.strip())
        if COLOR:
            sys.stdout.write("\r" + line[: width() + 20].ljust(width()))
            sys.stdout.flush()

    def on(event, payload):
        if event == "item_start":
            print("\n" + M("  [%d/%d] " % (payload + 1, total)) + DIM(job.items[payload]["url"]))
        elif event == "title":
            clr()
            print("  " + B(job.items[payload]["title"]))
        elif event == "progress":
            draw(payload)
        elif event == "file":
            clr()
            print(G("  saved ") + os.path.basename(job.items[payload]["files"][-1]))
        elif event == "item_end":
            it = job.items[payload]
            clr()
            word = {"done": G("POW! done"), "partial": Y("MOSTLY! some items failed"),
                    "error": R("KA-BLOOEY! ") + (it["error"] or ""), "cancelled": DIM("skipped")}
            print("  " + word.get(it["status"], it["status"]))
        elif event == "log" and (verbose or payload.startswith(("ERROR", "WARNING"))):
            if payload.startswith("$ ") and not verbose:
                return
            clr()
            print(DIM("    " + payload) if not payload.startswith("ERROR") else R("    " + payload))

    job.listeners.append(on)
    t = job.start()
    try:
        while t.is_alive():
            t.join(0.2)
    except KeyboardInterrupt:
        print(R("\n  STOP! Cancelling..."))
        job.cancel()
        t.join(10)

    ok = sum(1 for i in job.items if i["status"] == "done")
    bad = sum(1 for i in job.items if i["status"] in ("error", "partial"))
    files = sum(len(i["files"]) for i in job.items)
    print()
    if job.state == "cancelled":
        boxed("STOPPED COLD!", ["%d of %d links finished before you pulled the plug." % (ok, total)], R)
    elif bad:
        boxed("%d WIN%s, %d OOF%s" % (ok, "" if ok == 1 else "S", bad, "" if bad == 1 else "S"),
              ["%d file(s) saved in %s" % (files, dest), "Run again with -v to see the full yt-dlp log."], Y)
    else:
        boxed("KA-CHING! ALL DONE!", ["%d file(s) saved in %s" % (files, dest)], G)
    return 0 if not bad and job.state == "done" else 1


# --------------------------------------------------------------------------- #
#  Entry point
# --------------------------------------------------------------------------- #

def list_options():
    for g in core.GROUPS:
        print("\n" + Y(g["title"].upper()) + DIM("  " + g["blurb"]))
        for o in core.OPTIONS:
            if o["group"] != g["id"]:
                continue
            kind = o["type"]
            if kind in ("select", "multi"):
                kind += ": " + "|".join(x[0] for x in o["choices"])
            print("  %s %s" % (CY(o["id"].ljust(22)), o["label"]))
            print("  %s %s" % (" " * 22, DIM("%s  default=%r  %s" % (kind, o["default"], o.get("help", "")))))
    print("\n" + Y("PRESETS"))
    for k, p in core.PRESETS.items():
        print("  %s %s" % (CY(k.ljust(22)), p["label"]))


def main(argv=None):
    ap = argparse.ArgumentParser(
        prog="cli.py",
        description="OFF-LINE: a guided CLI around yt-dlp. Run with no arguments for the guided mode.",
        epilog="Example: python app/cli.py -d ~/Music --preset mp3 --set embed_chapters=true URL1 URL2",
    )
    ap.add_argument("urls", nargs="*", help="links to download")
    ap.add_argument("-f", "--file", help="text file with one URL per line")
    ap.add_argument("-d", "--dest", help="folder to save into")
    ap.add_argument("-p", "--preset", choices=sorted(core.PRESETS), help="start from a preset")
    ap.add_argument("-s", "--set", action="append", default=[], metavar="KEY=VALUE",
                    help="set an option (see --list-options); repeatable")
    ap.add_argument("-y", "--yes", action="store_true", help="don't ask anything; use args and defaults")
    ap.add_argument("-v", "--verbose", action="store_true", help="show the full yt-dlp log")
    ap.add_argument("--no-intro", action="store_true", help="skip the disclaimer banner")
    ap.add_argument("--list-options", action="store_true", help="list every option key and exit")
    ap.add_argument("--dry-run", action="store_true", help="print the yt-dlp command and exit")
    ap.add_argument("--install-tools", action="store_true",
                    help="download any missing yt-dlp/FFmpeg/Deno into the project folder, then continue")
    a = ap.parse_args(argv)

    if a.list_options:
        list_options()
        return 0

    urls = []
    if a.file:
        with open(os.path.expanduser(a.file), encoding="utf-8") as f:
            urls += f.read().splitlines()
    urls += a.urls
    urls, bad = core.clean_urls(urls)
    for b in bad:
        print(R("  ! not a link, ignored: ") + b)

    values = core.defaults()
    if a.preset:
        values.update(core.PRESETS[a.preset]["values"])
    for kv in a.set:
        if "=" not in kv:
            ap.error("--set needs KEY=VALUE, got %r" % kv)
        k, v = kv.split("=", 1)
        if k not in core.OPTION_BY_ID:
            ap.error("unknown option %r (see --list-options)" % k)
        values[k] = v
    try:
        values = core.normalize(values)
    except core.OptionError as e:
        ap.error(str(e))

    interactive = not a.yes and sys.stdin.isatty()
    if not a.no_intro:
        intro()
    if not a.dry_run and not setup_gate(interactive, auto=a.install_tools and not tools_setup.status()["ready"]):
        return 2

    try:
        if interactive:
            if not urls or yes("%d link(s) given. Add more?" % len(urls), False):
                urls = step_urls(urls)
            dest = os.path.abspath(os.path.expanduser(a.dest)) if a.dest else step_folder(None)
            if not (a.preset or a.set) or yes("Review options?", False):
                values = step_options(values, dest, urls)
            preview(values, dest, urls)
            if not yes("\n  Ready to roll %d link(s)?" % len(urls)):
                print("  Maybe next time!")
                return 0
        else:
            if not urls:
                ap.error("no URLs given (pass them as arguments or with -f)")
            dest = os.path.abspath(os.path.expanduser(a.dest or core.default_save_dir()))
            os.makedirs(dest, exist_ok=True)
            core.build_args(values, dest)  # validate early

        if a.dry_run:
            preview(values, dest, urls)
            return 0
        return run_job(urls, dest, values, a.verbose)
    except core.OptionError as e:
        print(R("  Problem: %s" % e))
        return 2
    except KeyboardInterrupt:
        print("\n  Bye!")
        return 130


if __name__ == "__main__":
    sys.exit(main())
