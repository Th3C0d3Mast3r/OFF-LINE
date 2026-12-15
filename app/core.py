"""OFF-LINE shared engine for the web UI and the CLI.

Holds the option schema (one source of truth for both front-ends), turns the
user's choices into a yt-dlp argument list, finds the binaries, and runs
download jobs while parsing yt-dlp's progress output.

Standard library only, so the app runs anywhere Python 3.8+ runs.
"""

import os
import re
import shlex
import subprocess
import sys
import threading
import time
import uuid

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
IS_WINDOWS = os.name == "nt"
EXE = ".exe" if IS_WINDOWS else ""
# Where binaries are looked for first and where the installer puts them.
TOOLS_DIR = os.path.abspath(os.environ.get("YTW_TOOLS_DIR") or PROJECT_ROOT)

# --------------------------------------------------------------------------- #
#  Binaries
# --------------------------------------------------------------------------- #


def _which(name):
    """PATH lookup that never falls back to the current folder (Windows' which does)."""
    exts = [""]
    if IS_WINDOWS:
        exts = [e.lower() for e in os.environ.get("PATHEXT", ".EXE;.BAT;.CMD").split(";") if e]
    for d in os.environ.get("PATH", "").split(os.pathsep):
        d = d.strip('"')
        if not d or not os.path.isabs(d):
            continue
        for ext in exts:
            p = os.path.join(d, name + ext)
            if os.path.isfile(p) and os.access(p, os.X_OK):
                return os.path.abspath(p)
    return None


def _find_binary(name, env_var=None):
    """Env var override -> tools folder -> PATH."""
    if env_var and os.environ.get(env_var):
        path = os.environ[env_var]
        if os.path.isfile(path):
            return path
    local = os.path.join(TOOLS_DIR, name + EXE)
    if os.path.isfile(local):
        return local
    return _which(name)


def find_tools():
    ytdlp = _find_binary("yt-dlp", "YTDLP_BIN")
    ffmpeg = _find_binary("ffmpeg", "FFMPEG_BIN")
    ffprobe = _find_binary("ffprobe")
    deno = _find_binary("deno", "DENO_BIN")
    node = None if deno else _which("node")
    return {"yt-dlp": ytdlp, "ffmpeg": ffmpeg, "ffprobe": ffprobe, "deno": deno, "node": node}


def ytdlp_version(tools=None):
    tools = tools or find_tools()
    if not tools["yt-dlp"]:
        return None
    try:
        out = subprocess.run([tools["yt-dlp"], "--version"], capture_output=True, text=True, timeout=20)
        return out.stdout.strip() or None
    except Exception:
        return None


def base_args(tools):
    """Arguments that only depend on the environment, not on user choices."""
    args = []
    if tools.get("ffmpeg") and tools.get("ffprobe"):
        args += ["--ffmpeg-location", os.path.dirname(tools["ffmpeg"])]
    if tools.get("deno"):
        args += ["--js-runtimes", "deno:" + tools["deno"]]
    elif tools.get("node"):
        # Deno is yt-dlp's default JS runtime for YouTube; Node works too.
        args += ["--js-runtimes", "node:" + tools["node"]]
    return args


# --------------------------------------------------------------------------- #
#  Option schema
#
#  type: bool | select | multi | text | number
#  show_if: {"option_id": [allowed values]} — only shown/applied when matched
# --------------------------------------------------------------------------- #

OUTPUT_TEMPLATES = {
    "title_id": "%(title)s [%(id)s].%(ext)s",
    "title": "%(title)s.%(ext)s",
    "uploader_title": "%(uploader)s - %(title)s.%(ext)s",
    "playlist_index": "%(playlist_index|00)s - %(title)s.%(ext)s",
    "date_title": "%(upload_date>%Y-%m-%d)s - %(title)s.%(ext)s",
}

SPONSOR_CATS = [
    ("sponsor", "Sponsor"), ("intro", "Intro"), ("outro", "Outro"),
    ("selfpromo", "Self promo"), ("preview", "Preview / recap"),
    ("filler", "Filler"), ("interaction", "Like/subscribe nag"),
    ("music_offtopic", "Non-music part"),
]

GROUPS = [
    {"id": "format", "title": "Format", "blurb": "Audio or video, and what shape it comes out in."},
    {"id": "playlist", "title": "Playlists", "blurb": "What to do when a link points at a playlist."},
    {"id": "naming", "title": "File Names", "blurb": "How saved files and folders are named."},
    {"id": "extras", "title": "Metadata & Extras", "blurb": "Tags, cover art, chapters and side files."},
    {"id": "subs", "title": "Subtitles", "blurb": "Grab captions alongside the video."},
    {"id": "sponsor", "title": "SponsorBlock", "blurb": "Cut or mark community-flagged segments."},
    {"id": "filters", "title": "Filters & Clips", "blurb": "Pick only some videos, or only part of one."},
    {"id": "network", "title": "Network", "blurb": "Speed limits, retries and proxies."},
    {"id": "behavior", "title": "Behavior", "blurb": "Overwrites, archives and error handling."},
    {"id": "advanced", "title": "Advanced", "blurb": "Raw yt-dlp flags for power users."},
]

OPTIONS = [
    # ---- format
    {"id": "mode", "group": "format", "type": "select", "label": "What do you want?", "default": "audio",
     "choices": [["audio", "Audio only"], ["video", "Video"]],
     "help": "Audio extracts the sound track (-x). Video keeps picture and sound."},
    {"id": "audio_format", "group": "format", "type": "select", "label": "Audio format", "default": "mp3",
     "show_if": {"mode": ["audio"]},
     "choices": [["mp3", "MP3"], ["m4a", "M4A (AAC)"], ["opus", "Opus"], ["flac", "FLAC (lossless container)"],
                 ["wav", "WAV"], ["aac", "AAC"], ["vorbis", "Vorbis (OGG)"], ["alac", "ALAC"],
                 ["best", "Keep original (no re-encode)"]],
     "help": "--audio-format. Converting never improves on the source quality."},
    {"id": "audio_quality", "group": "format", "type": "select", "label": "Audio quality", "default": "0",
     "show_if": {"mode": ["audio"]},
     "choices": [["0", "Best (VBR 0)"], ["2", "High (VBR 2)"], ["5", "Medium (VBR 5)"], ["9", "Smallest (VBR 9)"],
                 ["320K", "320 kbps"], ["256K", "256 kbps"], ["192K", "192 kbps"], ["128K", "128 kbps"]],
     "help": "--audio-quality. Ignored for lossless formats."},
    {"id": "keep_video", "group": "format", "type": "bool", "label": "Keep the original video too", "default": False,
     "show_if": {"mode": ["audio"]}, "help": "-k: keep the downloaded file after extracting audio."},
    {"id": "video_quality", "group": "format", "type": "select", "label": "Max resolution", "default": "best",
     "show_if": {"mode": ["video"]},
     "choices": [["best", "Best available"], ["2160", "2160p (4K)"], ["1440", "1440p"], ["1080", "1080p"],
                 ["720", "720p"], ["480", "480p"], ["360", "360p"], ["240", "240p"]],
     "help": "Picks the best stream at or below this height."},
    {"id": "video_codec", "group": "format", "type": "select", "label": "Preferred video codec", "default": "any",
     "show_if": {"mode": ["video"]},
     "choices": [["any", "Any (best quality)"], ["h264", "H.264 / AVC (plays everywhere)"], ["vp9", "VP9"],
                 ["av01", "AV1"]],
     "help": "-S vcodec:... — a preference, not a hard requirement."},
    {"id": "container", "group": "format", "type": "select", "label": "Container", "default": "mp4",
     "show_if": {"mode": ["video"]},
     "choices": [["mp4", "MP4"], ["mkv", "MKV"], ["webm", "WebM"], ["any", "Whatever the site gives"]],
     "help": "--merge-output-format / --remux-video."},

    # ---- playlist
    {"id": "playlist", "group": "playlist", "type": "select", "label": "Playlist links", "default": "single",
     "choices": [["single", "Only the video in the link"], ["all", "Download the whole playlist"]],
     "help": "--no-playlist / --yes-playlist for links that carry both a video and a list."},
    {"id": "playlist_items", "group": "playlist", "type": "text", "label": "Only these items", "default": "",
     "placeholder": "1:5,8,-3:", "show_if": {"playlist": ["all"]},
     "help": "-I. Comma list of indexes or ranges. Blank = everything."},
    {"id": "playlist_reverse", "group": "playlist", "type": "bool", "label": "Download in reverse order",
     "default": False, "show_if": {"playlist": ["all"]}, "help": "--playlist-reverse"},
    {"id": "max_downloads", "group": "playlist", "type": "number", "label": "Stop after N downloads", "default": "",
     "placeholder": "no limit", "help": "--max-downloads"},

    # ---- naming
    {"id": "output_template", "group": "naming", "type": "select", "label": "File name pattern", "default": "title_id",
     "choices": [["title_id", "Title [id]"], ["title", "Title"], ["uploader_title", "Uploader - Title"],
                 ["playlist_index", "## - Title (playlist number)"], ["date_title", "YYYY-MM-DD - Title"],
                 ["custom", "Custom template..."]],
     "help": "-o. The extension is always added correctly."},
    {"id": "custom_template", "group": "naming", "type": "text", "label": "Custom template",
     "default": "%(title)s.%(ext)s", "show_if": {"output_template": ["custom"]},
     "help": "yt-dlp output template, e.g. %(channel)s/%(title)s.%(ext)s"},
    {"id": "folder_by", "group": "naming", "type": "select", "label": "Sub-folders", "default": "none",
     "choices": [["none", "None, all in one folder"], ["uploader", "One folder per uploader"],
                 ["playlist", "One folder per playlist"]],
     "help": "Prefixes the file name pattern with a folder."},
    {"id": "restrict_filenames", "group": "naming", "type": "bool", "label": "Plain ASCII names (no spaces/emoji)",
     "default": False, "help": "--restrict-filenames"},
    {"id": "windows_filenames", "group": "naming", "type": "bool", "label": "Force Windows-safe names",
     "default": False, "help": "--windows-filenames. Handy if files will move to a Windows PC."},
    {"id": "trim_filenames", "group": "naming", "type": "number", "label": "Max file name length", "default": "",
     "placeholder": "no limit", "help": "--trim-filenames"},

    # ---- extras
    {"id": "embed_metadata", "group": "extras", "type": "bool", "label": "Embed tags (title, artist...)",
     "default": True, "help": "--embed-metadata"},
    {"id": "embed_thumbnail", "group": "extras", "type": "bool", "label": "Embed cover art / thumbnail",
     "default": True, "help": "--embed-thumbnail. Not every format supports it (e.g. WAV)."},
    {"id": "embed_chapters", "group": "extras", "type": "bool", "label": "Embed chapter markers",
     "default": False, "help": "--embed-chapters"},
    {"id": "split_chapters", "group": "extras", "type": "bool", "label": "Split into one file per chapter",
     "default": False, "help": "--split-chapters. Great for albums uploaded as one video."},
    {"id": "write_thumbnail", "group": "extras", "type": "bool", "label": "Save thumbnail as an image file",
     "default": False, "help": "--write-thumbnail"},
    {"id": "convert_thumbnails", "group": "extras", "type": "select", "label": "Thumbnail image format",
     "default": "none", "show_if": {"write_thumbnail": [True]},
     "choices": [["none", "As downloaded"], ["jpg", "JPG"], ["png", "PNG"], ["webp", "WebP"]],
     "help": "--convert-thumbnails"},
    {"id": "write_description", "group": "extras", "type": "bool", "label": "Save description (.description)",
     "default": False, "help": "--write-description"},
    {"id": "write_info_json", "group": "extras", "type": "bool", "label": "Save all metadata (.info.json)",
     "default": False, "help": "--write-info-json"},

    # ---- subs
    {"id": "subs", "group": "subs", "type": "select", "label": "Subtitles", "default": "none",
     "choices": [["none", "Don't download"], ["manual", "Uploaded subtitles"],
                 ["auto", "Uploaded + auto-generated"]],
     "help": "--write-subs / --write-auto-subs"},
    {"id": "sub_langs", "group": "subs", "type": "text", "label": "Languages", "default": "en.*",
     "placeholder": "en.*,ja", "show_if": {"subs": ["manual", "auto"]},
     "help": "--sub-langs. Regex list; 'all' for everything."},
    {"id": "sub_format", "group": "subs", "type": "select", "label": "Convert subtitles to", "default": "none",
     "show_if": {"subs": ["manual", "auto"]},
     "choices": [["none", "Keep as is"], ["srt", "SRT"], ["vtt", "VTT"], ["ass", "ASS"], ["lrc", "LRC (lyrics)"]],
     "help": "--convert-subs"},
    {"id": "embed_subs", "group": "subs", "type": "bool", "label": "Embed into the video file", "default": False,
     "show_if": {"subs": ["manual", "auto"], "mode": ["video"]}, "help": "--embed-subs (mp4, webm, mkv)"},

    # ---- sponsorblock
    {"id": "sponsorblock_remove", "group": "sponsor", "type": "multi", "label": "Cut these segments out",
     "default": [], "choices": [list(c) for c in SPONSOR_CATS],
     "help": "--sponsorblock-remove. Re-encodes around the cuts."},
    {"id": "sponsorblock_mark", "group": "sponsor", "type": "multi", "label": "Mark these as chapters",
     "default": [], "choices": [list(c) for c in SPONSOR_CATS],
     "help": "--sponsorblock-mark. Non-destructive."},

    # ---- filters
    {"id": "download_sections", "group": "filters", "type": "text", "label": "Only download a time range",
     "default": "", "placeholder": "*00:30-02:15", "help": "--download-sections. Start with * for a time range."},
    {"id": "date_after", "group": "filters", "type": "date", "label": "Uploaded on/after", "default": "",
     "help": "--dateafter"},
    {"id": "date_before", "group": "filters", "type": "date", "label": "Uploaded on/before", "default": "",
     "help": "--datebefore"},
    {"id": "title_filter", "group": "filters", "type": "text", "label": "Title must contain", "default": "",
     "placeholder": "live|acoustic", "help": "Regex, case-insensitive. Uses --match-filters."},
    {"id": "min_filesize", "group": "filters", "type": "text", "label": "Min file size", "default": "",
     "placeholder": "1M", "help": "--min-filesize, e.g. 50k or 44.6M"},
    {"id": "max_filesize", "group": "filters", "type": "text", "label": "Max file size", "default": "",
     "placeholder": "500M", "help": "--max-filesize"},
    {"id": "skip_live", "group": "filters", "type": "bool", "label": "Skip live streams", "default": True,
     "help": "--match-filters !is_live"},

    # ---- network
    {"id": "limit_rate", "group": "network", "type": "text", "label": "Speed limit", "default": "",
     "placeholder": "2M", "help": "-r, bytes per second, e.g. 500K or 4.2M"},
    {"id": "concurrent_fragments", "group": "network", "type": "number", "label": "Parallel fragments",
     "default": "", "placeholder": "1", "help": "-N. Speeds up DASH/HLS downloads."},
    {"id": "retries", "group": "network", "type": "number", "label": "Retries", "default": "",
     "placeholder": "10", "help": "-R"},
    {"id": "sleep_interval", "group": "network", "type": "number", "label": "Pause between videos (seconds)",
     "default": "", "placeholder": "0", "help": "--sleep-interval. Be polite with big batches."},
    {"id": "proxy", "group": "network", "type": "text", "label": "Proxy", "default": "",
     "placeholder": "socks5://127.0.0.1:1080", "help": "--proxy"},
    {"id": "force_ipv4", "group": "network", "type": "bool", "label": "Force IPv4", "default": False,
     "help": "-4"},

    # ---- behavior
    {"id": "overwrite", "group": "behavior", "type": "select", "label": "If the file already exists",
     "default": "skip", "choices": [["skip", "Skip it"], ["force", "Overwrite it"]],
     "help": "--no-overwrites / --force-overwrites"},
    {"id": "download_archive", "group": "behavior", "type": "bool", "label": "Remember what I've downloaded",
     "default": False, "help": "--download-archive. Keeps archive.txt in the save folder and skips repeats."},
    {"id": "ignore_errors", "group": "behavior", "type": "bool", "label": "Keep going when one video fails",
     "default": True, "help": "-i"},
    {"id": "cookies_from_browser", "group": "behavior", "type": "select", "label": "Use cookies from browser",
     "default": "none",
     "choices": [["none", "No"], ["chrome", "Chrome"], ["firefox", "Firefox"], ["edge", "Edge"],
                 ["brave", "Brave"], ["chromium", "Chromium"], ["opera", "Opera"], ["vivaldi", "Vivaldi"],
                 ["safari", "Safari"]],
     "help": "--cookies-from-browser. Only for content your own account can see. Not available in Docker."},

    # ---- advanced
    {"id": "extra_args", "group": "advanced", "type": "text", "label": "Extra yt-dlp flags", "default": "",
     "placeholder": "--geo-bypass --no-mtime",
     "help": "Only a vetted list of flags is accepted (rates, retries, formats, filters, geo, impersonation...). Anything that could run programs, read files or write elsewhere is refused."},
]

OPTION_BY_ID = {o["id"]: o for o in OPTIONS}

PRESETS = {
    "mp3": {"label": "Audio - MP3, best quality", "values": {"mode": "audio", "audio_format": "mp3"}},
    "m4a": {"label": "Audio - M4A (no re-encode on YouTube)", "values": {"mode": "audio", "audio_format": "m4a"}},
    "flac": {"label": "Audio - FLAC", "values": {"mode": "audio", "audio_format": "flac"}},
    "video1080": {"label": "Video - 1080p MP4", "values": {"mode": "video", "video_quality": "1080",
                                                          "container": "mp4"}},
    "videobest": {"label": "Video - best quality MKV", "values": {"mode": "video", "video_quality": "best",
                                                                 "container": "mkv"}},
}

# "Extra yt-dlp flags" is an ALLOWLIST, not a blocklist: yt-dlp has hundreds of
# flags plus aliases (--alias), short-flag bundling (-ia FILE) and output paths
# (-o /etc/..., --download-archive ...), so blocking "the bad ones" always leaks.
# Only flags listed here pass, each with how many values it takes. None of them
# runs a program, reads a local file, or writes outside the save folder.
EXTRA_FLAGS = {
    # no value
    "--geo-bypass": 0, "--no-geo-bypass": 0, "--no-mtime": 0, "--no-part": 0,
    "--no-continue": 0, "--prefer-free-formats": 0, "--check-formats": 0,
    "--live-from-start": 0, "--no-live-from-start": 0, "--lazy-playlist": 0,
    "--no-lazy-playlist": 0, "--abort-on-error": 0, "--no-abort-on-error": 0,
    "--skip-unavailable-fragments": 0, "--abort-on-unavailable-fragments": 0,
    "--hls-use-mpegts": 0, "--no-hls-use-mpegts": 0, "--force-keyframes-at-cuts": 0,
    "--embed-info-json": 0, "--no-embed-info-json": 0, "--ignore-no-formats-error": 0,
    "--no-warnings": 0, "--no-cache-dir": 0, "--write-link": 0,
    "--no-sponsorblock": 0, "--no-embed-thumbnail": 0, "--no-embed-metadata": 0,
    # one value
    "-f": 1, "--format": 1, "-S": 1, "--format-sort": 1, "--merge-output-format": 1,
    "--remux-video": 1, "--recode-video": 1, "--audio-format": 1, "--audio-quality": 1,
    "--sub-langs": 1, "--convert-subs": 1, "--convert-thumbnails": 1,
    "-r": 1, "--limit-rate": 1, "--throttled-rate": 1, "-R": 1, "--retries": 1,
    "--fragment-retries": 1, "--extractor-retries": 1, "--retry-sleep": 1,
    "--sleep-interval": 1, "--min-sleep-interval": 1, "--max-sleep-interval": 1,
    "--sleep-requests": 1, "--sleep-subtitles": 1, "-N": 1, "--concurrent-fragments": 1,
    "--socket-timeout": 1, "--http-chunk-size": 1, "--wait-for-video": 1,
    "--geo-bypass-country": 1, "--xff": 1, "--impersonate": 1, "--compat-options": 1,
    "--extractor-args": 1, "--add-headers": 1,
    "--sponsorblock-chapter-title": 1, "-I": 1, "--playlist-items": 1,
    "--match-filters": 1, "--break-match-filters": 1, "--age-limit": 1, "--date": 1,
    "--datebefore": 1, "--dateafter": 1, "--min-filesize": 1, "--max-filesize": 1,
    "--download-sections": 1, "--max-downloads": 1, "--trim-filenames": 1,
}


class OptionError(ValueError):
    pass


def defaults():
    return {o["id"]: (list(o["default"]) if isinstance(o["default"], list) else o["default"]) for o in OPTIONS}


def _visible(opt, values):
    for key, allowed in (opt.get("show_if") or {}).items():
        if values.get(key) not in allowed:
            return False
    return True


def normalize(raw):
    """Merge user values over defaults, coerce types, and drop unknown keys."""
    values = defaults()
    for key, val in (raw or {}).items():
        opt = OPTION_BY_ID.get(key)
        if not opt:
            continue
        t = opt["type"]
        if t == "bool":
            values[key] = val in (True, "true", "1", 1, "yes", "y", "on")
        elif t == "select":
            allowed = [c[0] for c in opt["choices"]]
            sval = str(val)
            if sval not in allowed:
                raise OptionError("%s: '%s' is not one of %s" % (opt["label"], sval, ", ".join(allowed)))
            values[key] = sval
        elif t == "multi":
            allowed = {c[0] for c in opt["choices"]}
            items = val if isinstance(val, list) else [v.strip() for v in str(val).split(",") if v.strip()]
            bad = [v for v in items if v not in allowed]
            if bad:
                raise OptionError("%s: unknown %s" % (opt["label"], ", ".join(bad)))
            values[key] = items
        elif t == "number":
            sval = str(val).strip()
            if sval and not re.fullmatch(r"\d+(\.\d+)?", sval):
                raise OptionError("%s must be a number" % opt["label"])
            values[key] = sval
        elif t == "date":
            sval = str(val).strip().replace("-", "")
            if sval and not re.fullmatch(r"\d{8}", sval):
                raise OptionError("%s must be a date (YYYY-MM-DD)" % opt["label"])
            values[key] = sval
        else:
            values[key] = str(val).strip()
    return values


def _template(values):
    if values["output_template"] == "custom":
        tpl = values["custom_template"] or OUTPUT_TEMPLATES["title_id"]
    else:
        tpl = OUTPUT_TEMPLATES[values["output_template"]]
    if ".." in tpl.replace("\\", "/").split("/") or os.path.isabs(tpl) or re.match(r"^[A-Za-z]:", tpl):
        raise OptionError("Custom template must stay inside the save folder")
    prefix = {"none": "", "uploader": "%(uploader|Unknown)s/", "playlist": "%(playlist_title|Singles)s/"}
    return prefix[values["folder_by"]] + tpl


def _check_extra(extra):
    if not extra:
        return []
    try:
        parts = shlex.split(extra, posix=True)
    except ValueError as e:
        raise OptionError("Extra flags: %s" % e)
    out, i = [], 0
    while i < len(parts):
        p = parts[i]
        flag, eq, inline = p.partition("=")
        if not flag.startswith("-"):
            if re.match(r"^https?://", p):
                raise OptionError("Extra flags: put URLs in the URL list, not in extra flags")
            raise OptionError("Extra flags: unexpected value '%s'" % p)
        if flag not in EXTRA_FLAGS or (eq and not flag.startswith("--")):
            raise OptionError("Extra flags: %s isn't on the allowed list. Use the options above, "
                              "or see the README for what's allowed." % flag)
        n = EXTRA_FLAGS[flag]
        if eq:
            if n != 1:
                raise OptionError("Extra flags: %s doesn't take '=value'" % flag)
            values = [inline]
        else:
            values = parts[i + 1:i + 1 + n]
            if len(values) < n:
                raise OptionError("Extra flags: %s needs %d value(s)" % (flag, n))
        for val in values:
            if val.startswith("-") and not re.fullmatch(r"-\d+(:\d+)?|-[\d:,-]*", val):
                raise OptionError("Extra flags: %s is missing its value" % flag)
            if flag == "--extractor-args" and re.search(r"[/\\]|path|file|script|cmd", val, re.I):
                raise OptionError("Extra flags: extractor arguments can't point at files or scripts")
        out += [flag] + values
        i += 1 + (0 if eq else n)
    return out


def build_args(raw_values, dest):
    """User choices -> yt-dlp arguments (without binary, env args or URLs)."""
    v = normalize(raw_values)
    shown = {k: _visible(OPTION_BY_ID[k], v) for k in v}
    on = lambda k: shown[k] and v[k]  # noqa: E731

    a = []
    if v["mode"] == "audio":
        a += ["-f", "bestaudio/best", "-x", "--audio-format", v["audio_format"]]
        if v["audio_format"] not in ("best", "flac", "wav", "alac"):
            a += ["--audio-quality", v["audio_quality"]]
        if on("keep_video"):
            a += ["-k"]
    else:
        h = v["video_quality"]
        if h == "best":
            a += ["-f", "bv*+ba/b"]
        else:
            a += ["-f", "bv*[height<=%s]+ba/b[height<=%s]/b" % (h, h)]
        sort = []
        if h != "best":
            sort.append("res:%s" % h)
        if v["video_codec"] != "any":
            sort.append("vcodec:%s" % v["video_codec"])
        if sort:
            a += ["-S", ",".join(sort)]
        if v["container"] != "any":
            a += ["--merge-output-format", v["container"], "--remux-video", v["container"]]

    a += ["--yes-playlist" if v["playlist"] == "all" else "--no-playlist"]
    if on("playlist_items"):
        a += ["-I", v["playlist_items"]]
    if on("playlist_reverse"):
        a += ["--playlist-reverse"]
    if v["max_downloads"]:
        a += ["--max-downloads", v["max_downloads"]]

    a += ["-P", dest, "-o", _template(v)]
    if v["restrict_filenames"]:
        a += ["--restrict-filenames"]
    if v["windows_filenames"]:
        a += ["--windows-filenames"]
    if v["trim_filenames"]:
        a += ["--trim-filenames", v["trim_filenames"]]

    for key, flag in (("embed_metadata", "--embed-metadata"), ("embed_thumbnail", "--embed-thumbnail"),
                      ("embed_chapters", "--embed-chapters"), ("split_chapters", "--split-chapters"),
                      ("write_thumbnail", "--write-thumbnail"), ("write_description", "--write-description"),
                      ("write_info_json", "--write-info-json")):
        if v[key]:
            a.append(flag)
    if v["embed_thumbnail"] and v["mode"] == "audio" and v["audio_format"] == "wav":
        a.remove("--embed-thumbnail")
    if on("convert_thumbnails") and v["convert_thumbnails"] != "none":
        a += ["--convert-thumbnails", v["convert_thumbnails"]]

    if v["subs"] != "none":
        a += ["--write-subs"]
        if v["subs"] == "auto":
            a += ["--write-auto-subs"]
        a += ["--sub-langs", v["sub_langs"] or "en.*"]
        if v["sub_format"] != "none":
            a += ["--convert-subs", v["sub_format"]]
        if on("embed_subs"):
            a += ["--embed-subs"]

    if v["sponsorblock_remove"]:
        a += ["--sponsorblock-remove", ",".join(v["sponsorblock_remove"])]
    if v["sponsorblock_mark"]:
        a += ["--sponsorblock-mark", ",".join(v["sponsorblock_mark"])]

    if v["download_sections"]:
        a += ["--download-sections", v["download_sections"]]
    if v["date_after"]:
        a += ["--dateafter", v["date_after"]]
    if v["date_before"]:
        a += ["--datebefore", v["date_before"]]
    # Repeated --match-filters are OR'd by yt-dlp, so AND them into one.
    conds = []
    if v["title_filter"]:
        pattern = v["title_filter"].replace("'", "\\'")
        conds.append("title~='(?i)%s'" % pattern)
    if v["skip_live"]:
        conds.append("!is_live")
    if conds:
        a += ["--match-filters", " & ".join(conds)]
    if v["min_filesize"]:
        a += ["--min-filesize", v["min_filesize"]]
    if v["max_filesize"]:
        a += ["--max-filesize", v["max_filesize"]]

    if v["limit_rate"]:
        a += ["-r", v["limit_rate"]]
    if v["concurrent_fragments"]:
        a += ["-N", v["concurrent_fragments"]]
    if v["retries"]:
        a += ["-R", v["retries"]]
    if v["sleep_interval"]:
        a += ["--sleep-interval", v["sleep_interval"]]
    if v["proxy"]:
        a += ["--proxy", v["proxy"]]
    if v["force_ipv4"]:
        a += ["-4"]

    a += ["--force-overwrites" if v["overwrite"] == "force" else "--no-overwrites"]
    if v["download_archive"]:
        a += ["--download-archive", os.path.join(dest, "archive.txt")]
    if v["ignore_errors"]:
        a += ["-i"]
    if v["cookies_from_browser"] != "none":
        a += ["--cookies-from-browser", v["cookies_from_browser"]]

    a += _check_extra(v["extra_args"])
    return a


def command_preview(raw_values, dest, urls):
    args = ["yt-dlp"] + build_args(raw_values, dest) + list(urls or ["<url>"])
    if IS_WINDOWS:
        return subprocess.list2cmdline(args)
    return " ".join(shlex.quote(x) for x in args)


URL_RE = re.compile(r"^https?://[^\s/$.?#][^\s]*$", re.I)


def clean_urls(urls):
    out, bad = [], []
    for u in urls or []:
        u = str(u).strip()
        if not u or u.startswith("#"):
            continue
        (out if URL_RE.match(u) else bad).append(u)
    return out, bad


# --------------------------------------------------------------------------- #
#  Jobs
# --------------------------------------------------------------------------- #

PROGRESS_TAG = "[[YTW-P]]"
FILE_TAG = "[[YTW-F]]"
TITLE_TAG = "[[YTW-T]]"
PROGRESS_TEMPLATE = (
    "download:" + PROGRESS_TAG + "%(progress.status)s|%(progress._percent_str)s|%(progress._speed_str)s|"
    "%(progress._eta_str)s|%(progress._total_bytes_str)s"
)
ANSI_RE = re.compile(r"\x1b\[[0-9;]*m")


def runtime_args():
    """Progress/printing flags the runner relies on for parsing."""
    return [
        "--newline", "--progress", "--no-simulate", "--no-quiet", "--no-colors",
        "--progress-template", PROGRESS_TEMPLATE,
        "--print", "video:" + TITLE_TAG + "%(title)s",
        "--print", "after_move:" + FILE_TAG + "%(filepath)s",
    ]


class Job:
    """Runs yt-dlp once per URL, sequentially, and records structured progress."""

    MAX_LOG = 4000

    def __init__(self, urls, dest, options, tools=None):
        self.id = uuid.uuid4().hex[:12]
        self.tools = tools or find_tools()
        if not self.tools["yt-dlp"]:
            raise OptionError("yt-dlp was not found. Run setup first, or put it on PATH.")
        self.dest = dest
        self.user_args = build_args(options, dest)
        self.items = [{"url": u, "status": "queued", "title": None, "percent": 0.0, "speed": "", "eta": "",
                       "size": "", "files": [], "error": None, "phase": ""} for u in urls]
        self.log = []
        self.state = "queued"  # queued | running | done | cancelled
        self.started = time.time()
        self.finished = None
        self._proc = None
        self._cancel = threading.Event()
        self._lock = threading.Lock()
        self.listeners = []  # callables(event, payload) for the CLI

    # -- public
    def start(self):
        t = threading.Thread(target=self.run, daemon=True)
        t.start()
        return t

    def cancel(self):
        self._cancel.set()
        p = self._proc
        if p and p.poll() is None:
            try:
                if IS_WINDOWS:
                    subprocess.run(["taskkill", "/PID", str(p.pid), "/T", "/F"], capture_output=True)
                else:
                    p.terminate()
            except Exception:
                pass

    def snapshot(self, since=0):
        with self._lock:
            return {
                "id": self.id, "state": self.state, "dest": self.dest,
                "items": [dict(i) for i in self.items],
                "log": self.log[since:], "log_total": len(self.log),
                "started": self.started, "finished": self.finished,
            }

    # -- internals
    def _emit(self, event, payload=None):
        for fn in list(self.listeners):
            try:
                fn(event, payload)
            except Exception:
                pass

    def _add_log(self, line):
        with self._lock:
            self.log.append(line)
            if len(self.log) > self.MAX_LOG:
                del self.log[: len(self.log) - self.MAX_LOG]
        self._emit("log", line)

    def run(self):
        self.state = "running"
        os.makedirs(self.dest, exist_ok=True)
        env = dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONUTF8="1")
        for idx, item in enumerate(self.items):
            if self._cancel.is_set():
                item["status"] = "cancelled"
                continue
            item["status"] = "running"
            self._emit("item_start", idx)
            cmd = [self.tools["yt-dlp"]] + base_args(self.tools) + runtime_args() + self.user_args + [item["url"]]
            self._add_log("$ " + command_preview_args(cmd))
            had_error = False
            try:
                kw = {}
                if IS_WINDOWS:
                    kw["creationflags"] = 0x08000000  # CREATE_NO_WINDOW
                self._proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, env=env,
                                              cwd=self.dest, **kw)
                for raw in iter(self._proc.stdout.readline, b""):
                    line = ANSI_RE.sub("", raw.decode("utf-8", errors="replace")).rstrip("\r\n")
                    if line:
                        if self._handle_line(idx, item, line):
                            had_error = True
                code = self._proc.wait()
            except Exception as e:  # binary vanished, permissions, ...
                self._add_log("ERROR: %s" % e)
                item["error"] = str(e)
                code = -1
            self._proc = None
            if self._cancel.is_set():
                item["status"] = "cancelled"
            elif code == 0 or (code == 101 and item["files"]):  # 101 = --max-downloads reached
                item["status"] = "done"
                item["percent"] = 100.0
            elif item["files"]:
                item["status"] = "partial"  # playlist with some failures
            else:
                item["status"] = "error"
                if not item["error"]:
                    item["error"] = "yt-dlp exited with code %s" % code if not had_error else "See log"
            item["phase"] = ""
            self._emit("item_end", idx)
        self.state = "cancelled" if self._cancel.is_set() else "done"
        self.finished = time.time()
        self._emit("job_end", None)

    def _handle_line(self, idx, item, line):
        if line.startswith(PROGRESS_TAG):
            parts = line[len(PROGRESS_TAG):].split("|")
            parts += [""] * (5 - len(parts))
            status, pct, speed, eta, size = [p.strip() for p in parts[:5]]
            try:
                item["percent"] = float(pct.rstrip("%"))
            except ValueError:
                pass
            item["speed"] = "" if speed in ("NA", "Unknown B/s") else speed
            item["eta"] = "" if eta in ("NA", "Unknown") else eta
            item["size"] = "" if size == "NA" else size
            item["phase"] = "downloading" if status == "downloading" else item["phase"]
            self._emit("progress", idx)
            return False
        if line.startswith(TITLE_TAG):
            item["title"] = line[len(TITLE_TAG):]
            item["percent"] = 0.0
            self._add_log("== " + item["title"])
            self._emit("title", idx)
            return False
        if line.startswith(FILE_TAG):
            path = line[len(FILE_TAG):]
            item["files"].append(path)
            self._add_log("Saved: " + path)
            self._emit("file", idx)
            return False
        m = re.match(r"^\[(ExtractAudio|Merger|VideoRemuxer|EmbedThumbnail|Metadata|SponsorBlock|"
                     r"ModifyChapters|SplitChapters|FFmpeg\w*|ThumbnailsConvertor)\]", line)
        if m:
            item["phase"] = {"ExtractAudio": "converting", "Merger": "merging", "VideoRemuxer": "remuxing",
                             "EmbedThumbnail": "adding cover art", "Metadata": "tagging"}.get(m.group(1),
                                                                                              "post-processing")
            self._emit("progress", idx)
        self._add_log(line)
        if line.startswith("ERROR:"):
            item["error"] = line[6:].strip()
            return True
        return False


def command_preview_args(cmd):
    if IS_WINDOWS:
        return subprocess.list2cmdline(cmd)
    return " ".join(shlex.quote(x) for x in cmd)


def default_save_dir():
    env = os.environ.get("YTW_DEFAULT_DIR")
    if env:
        return env
    return os.path.join(PROJECT_ROOT, "downloads")


DISCLAIMER = (
    "This is a WRAPPER built on top of yt-dlp. All the real work (finding streams, downloading, "
    "converting) is done by yt-dlp and FFmpeg. Huge credit to the yt-dlp contributors: "
    "https://github.com/yt-dlp/yt-dlp. This project is not affiliated with YouTube, yt-dlp or FFmpeg. "
    "Only download content you own or have permission to copy."
)


if __name__ == "__main__":  # tiny self-check
    print(command_preview({}, default_save_dir(), ["https://example.com/watch?v=x"]))
    print(sys.version)
