<br />

<p align="center">
  <img src="app/web/logo.svg" alt="OFF-LINE logo: pixel-art headphones" width="132" />
</p>

<h1 align="center">OFF-LINE</h1>

<p align="center">
  <b>A friendly face for <a href="https://github.com/yt-dlp/yt-dlp">yt-dlp</a>.</b><br />
  Paste links, pick a folder, flip a few switches, and take your audio and video off-line.<br />
  A local web UI and a guided CLI, both running on your own machine.
</p>

<p align="center">
  <a href="CHANGELOG.md"><img alt="Version 1.0.1" src="https://img.shields.io/badge/version-1.0.1-8DBE96?style=flat-square&labelColor=0B242A" /></a>
  <a href="LICENSE"><img alt="License: CC0-1.0" src="https://img.shields.io/badge/license-CC0--1.0-2B845D?style=flat-square&labelColor=0B242A" /></a>
  <img alt="Python 3.8+" src="https://img.shields.io/badge/python-3.8%2B-2B845D?style=flat-square&labelColor=0B242A&logo=python&logoColor=8DBE96" />
  <img alt="No pip dependencies" src="https://img.shields.io/badge/pip%20dependencies-none-2B845D?style=flat-square&labelColor=0B242A" />
  <a href="#docker"><img alt="Docker ready" src="https://img.shields.io/badge/docker-ready-2B845D?style=flat-square&labelColor=0B242A&logo=docker&logoColor=8DBE96" /></a>
  <img alt="Platforms" src="https://img.shields.io/badge/platform-windows%20%7C%20linux%20%7C%20macos-115350?style=flat-square&labelColor=0B242A" />
  <br />
  <a href="https://github.com/yt-dlp/yt-dlp"><img alt="Powered by yt-dlp" src="https://img.shields.io/badge/powered%20by-yt--dlp-8DBE96?style=flat-square&labelColor=0B242A" /></a>
  <a href="https://ffmpeg.org"><img alt="Uses FFmpeg" src="https://img.shields.io/badge/uses-FFmpeg-8DBE96?style=flat-square&labelColor=0B242A&logo=ffmpeg&logoColor=8DBE96" /></a>
  <a href="https://github.com/Th3C0d3Mast3r/mp3-downloader-bootstrap/commits"><img alt="Last commit" src="https://img.shields.io/github/last-commit/Th3C0d3Mast3r/mp3-downloader-bootstrap?style=flat-square&labelColor=0B242A&color=115350" /></a>
  <a href="https://github.com/Th3C0d3Mast3r/mp3-downloader-bootstrap/stargazers"><img alt="GitHub stars" src="https://img.shields.io/github/stars/Th3C0d3Mast3r/mp3-downloader-bootstrap?style=flat-square&labelColor=0B242A&color=115350" /></a>
</p>

<p align="center">
  <a href="#quick-start">Quick start</a> ·
  <a href="#a-tour-of-the-ui">Tour</a> ·
  <a href="#cli">CLI</a> ·
  <a href="#docker">Docker</a> ·
  <a href="#configuration">Configuration</a> ·
  <a href="#homelab-safety-the-honest-version">Homelab safety</a> ·
  <a href="#troubleshooting">Troubleshooting</a> ·
  <a href="CHANGELOG.md">Changelog</a>
</p>

<br />

<p align="center">
  <img src="docs/screenshots/05-landing.png" alt="OFF-LINE start screen: choose between the terminal and the browser UI" width="900" />
</p>

> [!IMPORTANT]
> **OFF-LINE is a wrapper, not a downloader.** Every byte is fetched by [yt-dlp](https://github.com/yt-dlp/yt-dlp) and every conversion is done by [FFmpeg](https://ffmpeg.org). OFF-LINE only gives them a friendlier face. All credit for the hard parts goes to their contributors. OFF-LINE is not affiliated with YouTube, yt-dlp or FFmpeg.

<br />

## Why OFF-LINE?

yt-dlp is brilliant, but it has hundreds of flags. OFF-LINE puts the useful ones behind a calm, four-step flow, and always shows you the exact yt-dlp command it's about to run.

| | |
|---|---|
| **Four steps, no guesswork** | Links → folder → options → download. Each step is one screen. |
| **Unlimited link list** | Add links one by one, paste a pile at once, or import a `.txt`. Duplicates and typos are flagged. |
| **Real folder picker** | Browse the machine the app runs on (Windows, Linux or macOS), create folders, or type a path. |
| **Sensible presets, deep options** | MP3 / M4A / FLAC / 1080p / best-quality presets up front. Formats, playlists, file names, metadata, subtitles, SponsorBlock, filters and network live under one **Advanced options** fold. |
| **Transparent** | A live preview shows the exact yt-dlp command. Nothing is hidden. |
| **Toolbox check** | On launch, OFF-LINE runs yt-dlp, FFmpeg and Deno to confirm they work, not just that the files exist. It won't let you continue until they do. |
| **One-click setup** | Missing tools? Let OFF-LINE fetch the official builds for you, or copy the install commands and do it yourself. |
| **Live progress** | Per-link progress, speed, ETA, post-processing stage, saved files and a full log. Stop at any time. |
| **CLI too** | The same engine and options as a guided terminal wizard, or fully scriptable with flags. |
| **Zero dependencies** | Pure Python standard library. No `pip install`, no build step, no Node. |
| **Docker ready** | `docker compose up` gives you everything in one container, with yt-dlp, FFmpeg and Deno already included. |

<br />

## Quick start

You need **Python 3.8+**. That's it: OFF-LINE fetches yt-dlp and FFmpeg for you on first launch if they're missing.

```sh
git clone https://github.com/Th3C0d3Mast3r/mp3-downloader-bootstrap.git off-line
cd off-line
```

<table>
<tr><th>Windows (PowerShell / VS Code terminal)</th><th>Linux / macOS</th></tr>
<tr>
<td>

```powershell
python app\server.py --open
```
or double-click **`start-ui.bat`**

</td>
<td>

```sh
python3 app/server.py --open
```
or `sh start-ui.sh`

</td>
</tr>
</table>

Your browser opens **http://localhost:8765**. Press <kbd>Ctrl</kbd>+<kbd>C</kbd> in the terminal to stop it.

> Port taken? Use `--port 8770`. Prefer the terminal? Run `python app/cli.py` ([more](#cli)). Prefer containers? See [Docker](#docker).

<br />

## A tour of the UI

### 1 · First launch: a word, and a toolbox check

A short typed disclaimer credits yt-dlp and FFmpeg. Then OFF-LINE **runs** each tool to make sure it really works. A corrupt or wrong-platform binary counts as missing.

<p align="center"><img src="docs/screenshots/01-intro.png" alt="Typed intro with toolbox check: yt-dlp found, FFmpeg found, Deno replaced by Node.js" width="820" /></p>

### 2 · Missing something? You can't go further until it's fixed

If yt-dlp or FFmpeg is missing, every screen is locked behind a blurred dialog that names exactly what's wrong. The server refuses downloads as well, so the lock can't be bypassed from outside the UI.

<table>
<tr>
<td width="50%"><img src="docs/screenshots/02-intro-missing.png" alt="Intro showing yt-dlp and FFmpeg missing" /></td>
<td width="50%"><img src="docs/screenshots/03-blocked.png" alt="Blocking dialog: required tools are missing" /></td>
</tr>
</table>

### 3 · Set the tools up, your way

**Option A** downloads the official builds (yt-dlp releases, BtbN FFmpeg LGPL builds, Deno releases) into the project folder, with a progress bar for each. Nothing is installed system-wide. **Option B** gives you copy-paste commands (`setup.bat`, `winget`, `apt` + `pip`, `brew`) and a **Check again** button.

<p align="center"><img src="docs/screenshots/04-setup.png" alt="Setup screen with automatic and manual options" width="820" /></p>

The top-right corner always shows the toolbox: a green tick for each working tool, a cross for anything missing. Click it any time to come back here, for example to add Deno later.

### 4 · Add your links

As many as you like. Paste several at once, import a `.txt` (one URL per line, `#` comments ignored), and edit or remove any entry inline. The list survives a page refresh.

<p align="center"><img src="docs/screenshots/06-links.png" alt="Link list with three links" width="820" /></p>

### 5 · Pick where files land

A real folder browser for the machine OFF-LINE runs on, with quick jumps to Home, Music, Downloads and every drive, plus **Create folder here**. In Docker it's locked to the mounted downloads folder.

<p align="center"><img src="docs/screenshots/07-folder.png" alt="Folder picker" width="820" /></p>

### 6 · Choose options

Presets and the essentials up front. Everything else lives under **Advanced options**, which stays collapsed until you want it. Changed settings are marked, and the exact yt-dlp command is always shown at the bottom.

<table>
<tr>
<td width="50%"><img src="docs/screenshots/08-options.png" alt="Options: presets and format" /></td>
<td width="50%"><img src="docs/screenshots/09-options-advanced.png" alt="Advanced options expanded" /></td>
</tr>
</table>

<details>
<summary><b>Everything you can set</b> (each maps to a real yt-dlp flag)</summary>

| Group | Options |
|---|---|
| **Format** | Audio or video · audio format (MP3, M4A, Opus, FLAC, WAV, AAC, Vorbis, ALAC, original) · audio quality (VBR 0–9, 128–320 kbps) · keep original video · max resolution (240p–4K) · preferred codec (H.264, VP9, AV1) · container (MP4, MKV, WebM) |
| **Playlists** | Single video vs whole playlist · item ranges (`-I`) · reverse order · stop after N downloads |
| **File names** | Name patterns (Title [id], Uploader - Title, numbered, dated, custom template) · sub-folders per uploader or playlist · ASCII-only names · Windows-safe names · max length |
| **Metadata & extras** | Embed tags, cover art, chapters · split by chapter · save thumbnail (JPG/PNG/WebP), description, info JSON |
| **Subtitles** | Uploaded or auto-generated · languages · convert to SRT/VTT/ASS/LRC · embed in video |
| **SponsorBlock** | Remove or mark sponsor, intro, outro, self-promo, preview, filler, interaction, non-music segments |
| **Filters & clips** | Time range only (`--download-sections`) · upload date window · title regex · min/max file size · skip live streams |
| **Network** | Speed limit · parallel fragments · retries · pause between videos · proxy · force IPv4 |
| **Behavior** | Skip or overwrite existing files · download archive (never fetch the same thing twice) · keep going on errors · cookies from your browser (not in Docker) |
| **Advanced** | Extra raw flags from a vetted allowlist: formats and sorting, rates and retries, sleeps, geo bypass, impersonation, match filters, compat options and similar. Anything that could run a program, read a file or write outside the save folder is refused. |

</details>

### 7 · Download

Per-link progress with speed and ETA, post-processing stages (converting, merging, adding cover art), the list of saved files, a full yt-dlp log, a **Stop** button, and **Open folder** when it's done.

<p align="center"><img src="docs/screenshots/10-download.png" alt="Finished download" width="820" /></p>

<br />

## CLI

Same engine, same options, no browser.

```powershell
python app\cli.py            # Windows (or start-cli.bat)
```
```sh
python3 app/cli.py           # Linux / macOS (or sh start-cli.sh)
```

With no arguments it runs the same four steps as prompts: the toolbox check (offering to download missing tools), links, folder, options (preset or panel-by-panel), then a final confirmation. Or skip every question:

```sh
# MP3s into ~/Music, no questions asked
python app/cli.py -y -d ~/Music --preset mp3 https://www.youtube.com/watch?v=jNQXAC9IVRw

# A list of links, as FLAC, with chapters embedded and sponsor segments cut
python app/cli.py -y -f urls.txt -d ./downloads --set audio_format=flac \
  --set embed_chapters=true --set sponsorblock_remove=sponsor,selfpromo

# 1080p MP4 video, fetching yt-dlp/FFmpeg first if they're missing
python app/cli.py -y --install-tools --preset video1080 https://vimeo.com/76979871

# Just show the yt-dlp command
python app/cli.py -y --dry-run --preset mp3 -d ~/Music https://www.youtube.com/watch?v=jNQXAC9IVRw
#   $ yt-dlp -f bestaudio/best -x --audio-format mp3 --audio-quality 0 --no-playlist -P ~/Music
#     -o "%(title)s [%(id)s].%(ext)s" --embed-metadata --embed-thumbnail --match-filters !is_live
#     --no-overwrites -i https://www.youtube.com/watch?v=jNQXAC9IVRw
```

| Flag | What it does |
|---|---|
| `URL ...` / `-f FILE` | Links as arguments and/or from a text file |
| `-d DIR` | Save folder (created if needed) |
| `-p, --preset` | `mp3`, `m4a`, `flac`, `video1080`, `videobest` |
| `-s, --set KEY=VALUE` | Any option; repeatable. `--list-options` prints every key and its allowed values |
| `-y, --yes` | Never prompt |
| `--install-tools` | Download missing yt-dlp / FFmpeg / Deno, then continue |
| `--dry-run` | Print the yt-dlp command and exit |
| `-v` | Stream the full yt-dlp log |

<br />

## Docker

Everything in one image: Python, yt-dlp (via pip, with its default extras), FFmpeg ([BtbN build](https://github.com/BtbN/FFmpeg-Builds)) and Deno (official binary). It's built in two phases: the first downloads and unpacks everything, and only the finished pieces go into the image you run. It runs the same on **Linux, Windows and macOS**, and saves to **any folder on your computer** that you choose.

There are two ways to get it: [pull the ready-made image](#pull-the-ready-made-image) from Docker Hub (quickest), or [build it yourself](#build-it-yourself) from this repository.

**You need:** [Docker Engine](https://docs.docker.com/engine/install/) on Linux, or [Docker Desktop](https://www.docker.com/products/docker-desktop/) on Windows and macOS. On Linux, put `sudo` in front of the `docker` commands if your user isn't in the `docker` group.

### Pull the ready-made image

The image is [`dcodemaster/offline`](https://hub.docker.com/r/dcodemaster/offline) on Docker Hub, about 190 MB to download. No clone and no build needed:

```sh
docker pull dcodemaster/offline:latest
```

Use `dcodemaster/offline:1.0.2` instead to stay on one version. The image is built for Intel/AMD (`linux/amd64`). On ARM machines such as a Raspberry Pi, [build it yourself](#build-it-yourself).

Then start it. Replace the `source` folder with the one you want your files in; it must already exist.

**Linux / macOS:**

```sh
docker run -d --name off-line -p 127.0.0.1:8765:8765 \
  --user "$(id -u):$(id -g)" \
  -e YTW_PUBLISHED_BIND=127.0.0.1 -e YTW_HOST_DOWNLOADS="$HOME/Music" \
  --mount type=bind,source="$HOME/Music",target=/downloads \
  --read-only --tmpfs /tmp:size=512m --cap-drop ALL --security-opt no-new-privileges:true \
  --restart unless-stopped dcodemaster/offline:latest
```

**Windows** (PowerShell):

```powershell
docker run -d --name off-line -p 127.0.0.1:8765:8765 `
  -e YTW_PUBLISHED_BIND=127.0.0.1 -e YTW_HOST_DOWNLOADS="C:/Users/you/Music" `
  --mount type=bind,source="C:/Users/you/Music",target=/downloads `
  --read-only --tmpfs /tmp:size=512m --cap-drop ALL --security-opt no-new-privileges:true `
  --restart unless-stopped dcodemaster/offline:latest
```

Open http://localhost:8765. To stop and remove it: `docker rm -f off-line`. Your files stay.

Prefer the terminal? This runs the guided CLI once and cleans up after itself (Linux / macOS):

```sh
docker run --rm -it --user "$(id -u):$(id -g)" \
  --mount type=bind,source="$HOME/Music",target=/downloads \
  dcodemaster/offline:latest python app/cli.py
```

**To update:** run `docker pull dcodemaster/offline:latest`, then `docker rm -f off-line`, then the `docker run` command again.

### Build it yourself

This also needs the Compose plugin, which Docker Desktop includes. Check with `docker compose version`.

### 1. Get the code and pick your folder

```sh
git clone https://github.com/Th3C0d3Mast3r/mp3-downloader-bootstrap.git
cd mp3-downloader-bootstrap
cp .env.example .env          # Windows PowerShell: copy .env.example .env
```

Open `.env` and set `OFFLINE_DOWNLOADS` to the folder you want your files in. It must **already exist**. Use an absolute path, with no `~` and no quotes:

| Your computer | Example `.env` line | Notes |
|---|---|---|
| Linux | `OFFLINE_DOWNLOADS=/home/you/Music` | Also set `OFFLINE_UID` and `OFFLINE_GID` to the output of `id -u` and `id -g`, so the files belong to you. |
| macOS | `OFFLINE_DOWNLOADS=/Users/you/Music` | Anything under `/Users` works out of the box. Other locations (an external drive under `/Volumes`) must be added in Docker Desktop > Settings > Resources > File sharing. |
| Windows | `OFFLINE_DOWNLOADS=C:/Users/you/Music` | Forward slashes. Any drive letter works. If Docker Desktop asks to share the drive, allow it. |

Leave it as `./downloads` to use the folder that ships with the repository.

### 2a. Run it with Docker Compose (recommended)

```sh
docker compose up -d --build      # build the image and start the web UI on http://localhost:8765
docker compose run --rm cli       # or: the interactive CLI in your terminal
docker compose run --rm cli -y --preset mp3 https://www.youtube.com/watch?v=jNQXAC9IVRw
docker compose logs -f            # follow the server log
docker compose down               # stop it (your files stay)
```

These are the same on all three systems. Compose reads `.env` by itself.

### 2b. Or with plain `docker build` and `docker run`

No Compose, no `.env`: you pass everything on the command line. Use `--mount` rather than `-v`, so a mistyped folder gives an error instead of Docker silently creating an empty, root-owned one.

**Linux** (bash):

```sh
docker build --build-arg UID=$(id -u) --build-arg GID=$(id -g) -t off-line .
docker run -d --name off-line -p 127.0.0.1:8765:8765 \
  -e YTW_PUBLISHED_BIND=127.0.0.1 -e YTW_HOST_DOWNLOADS="$HOME/Music" \
  --mount type=bind,source="$HOME/Music",target=/downloads \
  --read-only --tmpfs /tmp:size=512m --cap-drop ALL --security-opt no-new-privileges:true \
  --restart unless-stopped off-line
```

**macOS** (zsh): the same two commands. You can leave out the two `--build-arg` options.

**Windows** (PowerShell):

```powershell
docker build -t off-line .
docker run -d --name off-line -p 127.0.0.1:8765:8765 `
  -e YTW_PUBLISHED_BIND=127.0.0.1 -e YTW_HOST_DOWNLOADS="C:/Users/you/Music" `
  --mount type=bind,source="C:/Users/you/Music",target=/downloads `
  --read-only --tmpfs /tmp:size=512m --cap-drop ALL --security-opt no-new-privileges:true `
  --restart unless-stopped off-line
```

Then open http://localhost:8765. To stop and remove it: `docker rm -f off-line`.

`-e YTW_PUBLISHED_BIND=127.0.0.1` is required here. The container can't see where its port was published, so without it, it assumes it's exposed to the network and refuses to start without a password. Compose sets this for you. `YTW_HOST_DOWNLOADS` is optional: it only lets the UI show you the real folder name.

### Updating an image you built

The build installs the newest **stable** yt-dlp and Deno, and the current FFmpeg 8.1 build, available on the day you build. After that, nothing updates by itself. An old yt-dlp is the most common reason YouTube downloads start failing, so rebuild every few weeks:

```sh
git pull
docker compose build --pull --no-cache && docker compose up -d
```

With plain Docker: `git pull`, then rerun `docker build --pull --no-cache ...`, `docker rm -f off-line` and the `docker run` command. To build exactly a release rather than the latest `main`, clone with `git clone --branch v1.0.1 ...`.

### What each command actually does

| Command | What happens |
|---|---|
| `docker compose up -d --build` | Builds the `off-line:latest` image (once, or when files change), then starts **one** container named `off-line` in the background. It runs `python app/server.py`, mounts your downloads folder at `/downloads`, and publishes port 8765 on `127.0.0.1` only. Docker restarts it if it crashes or the machine reboots, and checks `/healthz` every 30 s. |
| `docker compose run --rm cli` | Starts a **separate, temporary** container from the same image running `python app/cli.py` in your terminal, with the same downloads folder. It opens no port and is deleted when you exit. The `cli` service has a compose *profile*, so `up` never starts it. |
| `docker compose logs -f` | Streams the UI container's log. |
| `docker compose down` | Stops and removes the UI container. The image and your downloads stay. |

Nothing else runs: no database, no background workers, no outbound connections except the downloads you start (and services they use, such as SponsorBlock), plus Google Fonts loaded by your browser.

### Where do my files go?

A container can't see your disk. It only sees the folders you mount into it, and OFF-LINE mounts exactly **one**:

```
your computer                        inside the container
OFFLINE_DOWNLOADS   <==== same folder ====>   /downloads
(default ./downloads)
```

So when the folder screen shows `/downloads`, that **is** your `OFFLINE_DOWNLOADS` folder. Anything saved there, or in sub-folders you create in the UI, appears on your computer straight away and survives restarts and rebuilds. The folder screen also prints the real path on your computer.

The UI deliberately can't browse the rest of your disk; that's part of the [security model](#security). To use several destinations, point `OFFLINE_DOWNLOADS` at a parent folder (such as `/home/you/Media` or `D:/Media`) and pick or create sub-folders in the UI. To change the folder later, edit `.env` and run `docker compose up -d`.

**"bind source path does not exist"?** The folder in `OFFLINE_DOWNLOADS` doesn't exist yet (or has a typo). Create it and try again. Compose is set up not to create it for you, because Docker would create it owned by root, and the container couldn't write to it.

**Shows "READ-ONLY" or "The container can't write here"? (Linux)** The container runs as UID/GID `1000:1000` (or your `OFFLINE_UID`/`OFFLINE_GID`), not root, and the folder belongs to someone else. That happens when Docker created the folder, when your user isn't UID 1000, or when the folder is on a VirtualBox shared folder (`root:vboxsf`). Fix it on the host, once:

```sh
sudo chown -R 1000:1000 /path/to/your/folder        # or ./downloads
# or, if your user isn't 1000, build the image as you instead:
OFFLINE_UID=$(id -u) OFFLINE_GID=$(id -g) docker compose up -d --build
```

On a VirtualBox shared folder (`/media/sf_*`), `chown` doesn't work. Point `OFFLINE_DOWNLOADS` at a folder on the VM's own disk and copy files across, or mount the share with your user's `uid`/`gid`. The UI and `docker compose logs` both tell you the exact UIDs involved. On Windows and macOS, Docker Desktop handles ownership for you, so this doesn't come up.

### Settings

All set in `.env` next to `docker-compose.yml` (start from [`.env.example`](.env.example)), or as environment variables:

| Variable | Default | Meaning |
|---|---|---|
| `OFFLINE_DOWNLOADS` | `./downloads` | Folder on your computer mounted at `/downloads`. Must exist |
| `OFFLINE_UID` / `OFFLINE_GID` | `1000` | Linux only: the user the container runs as, and so the owner of downloaded files. Set to your own (`id -u`, `id -g`) |
| `OFFLINE_PORT` | `8765` | Port for the UI on your computer |
| `OFFLINE_BIND` | `127.0.0.1` | Interface the port is published on. Anything else **requires** `OFFLINE_PASSWORD` |
| `OFFLINE_PASSWORD` | *(none)* | Login for the UI (at least 10 characters). Required when exposed |
| `OFFLINE_HOSTNAMES` | *(none)* | Host names you'll open it under, e.g. `offline.lan,.home.arpa`. IPs and `localhost` always work |
| `OFFLINE_MEMORY` / `OFFLINE_CPUS` | `2g` / `2` | Resource caps for the container |
| `TZ` | `UTC` | Container time zone |

They're not called plain `UID`/`GID` because bash treats `UID` as a read-only variable, so `UID=... docker compose up` fails.

Build arguments: `PYTHON_VERSION` (3.12), `YTDLP_VERSION` (latest stable), `DENO_TAG` (`bin`, i.e. latest stable), `UID`/`GID` (1000).

### On a home server

By default the UI only answers on the server itself. To use it from other devices on your LAN, create a `.env` next to `docker-compose.yml` (it's git-ignored):

```sh
OFFLINE_BIND=192.168.1.20                 # the server's LAN IP (or 0.0.0.0 for all interfaces)
OFFLINE_PASSWORD=pick-a-long-passphrase    # required; the container refuses to start without it
OFFLINE_HOSTNAMES=offline.lan              # only if you use a host name instead of the IP
OFFLINE_DOWNLOADS=/srv/media/music         # an existing folder on the server
OFFLINE_UID=1000
OFFLINE_GID=1000
```

Then open `http://192.168.1.20:8765` and log in (any user name, your password). Recommended:

- **Keep it on your LAN.** Don't port-forward it to the internet. For access from outside, use a VPN such as WireGuard or Tailscale.
- **Behind a reverse proxy** (Caddy, Traefik, Nginx Proxy Manager): keep `OFFLINE_BIND=127.0.0.1` or put both on a Docker network without publishing the port, add HTTPS at the proxy, and set `OFFLINE_HOSTNAMES` to the proxy's host name. Basic login over plain HTTP can be sniffed on the network, so use HTTPS whenever anything other than your own devices can see the traffic.
- If your proxy already handles login (Authelia, Authentik, ...), you can set `YTW_ALLOW_NO_PASSWORD=1` in the service's `environment`. Only do this when the port isn't reachable any other way.

<br />

## Configuration

The server reads these environment variables (Docker sets most of them for you):

| Variable | Default | Meaning |
|---|---|---|
| `YTW_HOST` | `127.0.0.1` | Bind address |
| `YTW_PORT` | `8765` | Port |
| `YTW_DEFAULT_DIR` | `./downloads` | Folder the picker opens first |
| `YTW_SAVE_ROOT` | *(none)* | If set, the picker and downloads can't leave this folder |
| `YTW_TOOLS_DIR` | project folder | Where yt-dlp/FFmpeg/Deno are looked for first, and where **Set it up for me** installs them |
| `YTDLP_BIN` / `FFMPEG_BIN` / `DENO_BIN` | *(none)* | Explicit paths to the binaries |
| `YTW_IN_DOCKER` | *(none)* | `1` hides host-only features (open folder, browser cookies) |
| `YTW_PASSWORD` | *(none)* | Login password (10+ characters). **Required** if the server can be reached from other machines |
| `YTW_ALLOWED_HOSTS` | *(none)* | Extra host names the UI answers to (comma separated, `.suffix` for a whole domain) |
| `YTW_PUBLISHED_BIND` | *(none)* | Docker only: the host interface the port is published on (compose fills it in). Unset or non-loopback counts as exposed |
| `YTW_ALLOW_NO_PASSWORD` | *(none)* | `1` lets it run exposed without a password, for setups where a reverse proxy does the login |

Command-line flags: `python app/server.py --host --port --open --tools-dir`.

Tools are looked up in this order: explicit `*_BIN` variable → tools folder → `PATH`. Each candidate is then **executed** with `--version` before OFF-LINE trusts it.

<br />

## Project structure

```
off-line/
├── app/
│   ├── core.py          # option schema, yt-dlp argument builder, job runner
│   ├── tools_setup.py   # toolbox check (runs each binary) + one-click installer
│   ├── server.py        # local web server + JSON API (stdlib http.server)
│   ├── cli.py           # guided / scriptable CLI
│   └── web/             # index.html, style.css, app.js, logo.svg (no build step)
├── docs/screenshots/    # images used in this README
├── Dockerfile
├── docker-compose.yml
├── start-ui.bat / .sh   # launchers
├── start-cli.bat / .sh
├── setup.bat / .ps1 / .sh        # classic: fetch yt-dlp, FFmpeg, Deno into the project folder
└── download-mp3.bat / .ps1 / .sh # classic: urls.txt -> MP3 in one shot
```

The web UI and the CLI share **one** option schema (`core.OPTIONS`). Add an option there and it appears in both.

<details>
<summary><b>Classic one-shot scripts</b> (the original bootstrapper)</summary>

Before OFF-LINE, this repo was a tiny bootstrapper, and those scripts still work:

1. `.\setup.bat` (Windows) or `sh setup.sh` (Linux) downloads yt-dlp, FFmpeg and Deno into the project folder. Existing files are kept.
2. Put one URL per line in `urls.txt` (blank lines and `#` comments are ignored).
3. `.\download-mp3.bat` or `sh download-mp3.sh` saves best-quality MP3s into `downloads1/`.

</details>

<br />

## Security

OFF-LINE can list folders and write files, so it treats the network as hostile. In order of defence:

**Who can reach it**
- The server binds to **`127.0.0.1`**, and Docker publishes the port on `127.0.0.1` only. Out of the box, no other machine can connect.
- If it would be reachable from other machines (a non-loopback `--host`, or Docker published anywhere else), it **refuses to start without a password** of at least 10 characters. It does not just warn.
- Logins use constant-time comparison. After 10 wrong passwords from one address, that address is locked out for 10 minutes.

**What a web page can do to it**
- **DNS rebinding:** requests whose `Host` isn't an IP address, `localhost` or a name in `YTW_ALLOWED_HOSTS` are refused, so a malicious website can't pose as your server.
- **CSRF:** writes need a same-origin `application/json` request, which browsers won't send cross-site without permission.
- A strict Content-Security-Policy (scripts only from OFF-LINE itself), `X-Frame-Options: DENY`, `nosniff` and `no-referrer` on every response.

**What a logged-in user can make it do**
- Extra yt-dlp flags go through an **allowlist**. A blocklist would leak through aliases (`--alias`), bundled short flags (`-ia FILE`), `-o /path`, `--download-archive /path` and so on, so only vetted flags that can't run programs, read files or write outside the save folder are accepted.
- File name templates can't be absolute or contain `..`. The folder picker and downloads are jailed to `/downloads` in Docker (`YTW_SAVE_ROOT` elsewhere).
- When exposed (and always in Docker), links and proxies that resolve to **private, loopback or link-local addresses are refused**, so the server can't be used to reach your router, NAS admin pages or other homelab services. A public page that *redirects* inward isn't caught by this check; if that matters to you, add a firewall rule blocking the container from your LAN.
- Browser cookies and "open folder" are disabled when exposed. At most 3 downloads can run at once, with up to 1000 links each.

**If something still goes wrong** (container)
- It runs as an unprivileged user, with a **read-only root filesystem** (only `/downloads` and a 512 MB `/tmp` are writable) and the app code read-only even to itself.
- All Linux capabilities are dropped and `no-new-privileges` is set, with memory, CPU and process-count limits.

Found a security problem? Please open a private security advisory on GitHub rather than a public issue.

<br />

## Homelab safety: the honest version

The Security section above lists what OFF-LINE defends against. This section covers the rest: what's genuinely fine, what's risky, and what's on you. Read it before exposing OFF-LINE beyond `localhost`.

### The one-line summary

OFF-LINE is a **single-user tool for a trusted LAN**. It is reasonably hardened for that. It is **not** a multi-user service and **not** built to face the internet.

### Deployment scenarios, rated

| Setup | Verdict | Why |
|---|---|---|
| Default compose (`127.0.0.1`), used on the server itself or through an SSH tunnel (`ssh -L 8765:127.0.0.1:8765 server`) | **Safe** | Nothing else on the network can connect. The SSH tunnel also encrypts the traffic. |
| LAN-exposed with `OFFLINE_PASSWORD`, plain HTTP, home network with only your own devices | **Acceptable** | The password protects it, but it travels unencrypted. Anyone who can watch your LAN traffic (a compromised IoT device, a guest on your Wi-Fi) could read it. |
| Behind a reverse proxy with HTTPS, on the LAN or over a VPN (WireGuard, Tailscale) | **Recommended** for multi-device use | Encrypted, authenticated, and not reachable from the internet. |
| Port-forwarded to the internet, even with a password | **Don't** | There's one shared password, no 2FA, no audit log, and nobody watching the logs. Bots scan for open ports within hours. Use a VPN instead. |
| Shared with people you don't fully trust (flatmates, friends) | **Don't** | Anyone with the password has full use: they can fill your disk, download things in your name from your IP, and see every file name in `/downloads`. There are no separate users or permissions. |
| `YTW_ALLOW_NO_PASSWORD=1` with the port reachable directly | **Never** | That's an open file-writing service on your network. Only use it when an authenticating proxy is the *only* way in. |

### What the hardening really buys you

- **A stranger on your network without the password** can see that something is there (`/healthz` answers without a login) and can guess passwords at about 10 per 10 minutes per IP. That's it.
- **A malicious website you visit** can't drive OFF-LINE through your browser (same-origin checks, the Host allowlist, the CSP).
- **Someone with the password** can use every feature: download anything to `/downloads`, browse and create folders inside it, change options, and fetch any public URL from your server's IP. They **cannot** (barring a bug in OFF-LINE, Python, yt-dlp or FFmpeg) run commands, read files outside `/downloads`, write outside it, or reach your private network directly.
- **If the container is compromised anyway**, the attacker runs as your unprivileged UID. Only `/downloads` and `/tmp` are writable, they have no Linux capabilities and can't gain more, and memory, CPU and process counts are capped. They **can** still read and write everything in `/downloads` and make outbound connections from your network.

### Real risks that remain

These aren't hypothetical. Know them before you deploy.

1. **Untrusted media goes through FFmpeg.** Every download is parsed and re-encoded by FFmpeg, a large C codebase with a long history of memory-safety bugs. A crafted file could, in principle, exploit it. The container limits the damage but doesn't remove the risk. **Keep the image updated.**
2. **Your downloads folder feeds other software.** If Jellyfin, Plex or Navidrome scans the same folder, *their* media parsers process whatever lands there, usually with less isolation than OFF-LINE has. Mount OFF-LINE's folder read-only in those services if you can.
3. **Redirects can still reach your LAN.** OFF-LINE checks where a link points before downloading, but a public page that *redirects* to `192.168.x.x` is followed by yt-dlp. If your LAN has unauthenticated admin pages (routers, printers, old NAS UIs), block the container from your LAN at the firewall. For example, with iptables on the Docker host: `iptables -I DOCKER-USER -s <off-line container subnet> -d 192.168.0.0/16 -j DROP` (adjust the ranges to your network).
4. **The lockout can lock you out.** Failed logins are counted per IP. Behind a reverse proxy, every client looks like the proxy's IP, so someone hammering wrong passwords locks out **everyone** for 10 minutes. That's annoying, not a breach. If your proxy supports it, add rate limiting or login protection there (fail2ban, CrowdSec, Authelia).
5. **No logout, no sessions.** Browsers keep HTTP Basic credentials until they're closed. On a shared computer, close the browser completely when you're done. To change the password, change `OFFLINE_PASSWORD` and run `docker compose up -d`.
6. **Disk exhaustion.** Nothing limits how much ends up in `/downloads`. One playlist of 4K videos can fill a drive, and a full drive can break other services on the same disk. Put `/downloads` on its own dataset, partition or quota if that matters.
7. **Your IP does the downloading.** Sites see your home IP. Heavy use can get it rate-limited or blocked by YouTube, and copyright notices go to *your* ISP account. OFF-LINE adds no anonymity. See [Responsible use](#responsible-use).
8. **Supply chain, unpinned by default.** The build pulls the *latest* yt-dlp (pip), Deno (`denoland/deno:bin`) and `python:3.12-slim`. That gets you fixes quickly, but a compromised upstream release would flow straight in. For a reproducible build, pin `YTDLP_VERSION` and `DENO_TAG`, and pin the base image by digest.
9. **Google Fonts.** Each browser that opens the UI requests the fonts from Google, which reveals your IP and the visit to Google. The UI works without them, falling back to system fonts, if you block `fonts.googleapis.com`.
10. **No independent audit.** These protections were designed and tested by the author, not reviewed by an outside security firm. Treat them as solid defaults, not guarantees.

### Checklist before you expose it

- [ ] `OFFLINE_PASSWORD` is long (a 4+ word passphrase) and not reused anywhere else.
- [ ] `OFFLINE_BIND` is your LAN IP, or `127.0.0.1` behind a proxy. Not `0.0.0.0` unless you know every interface the server has.
- [ ] No port-forward on your router for this port. Check from outside, for example with your phone on mobile data.
- [ ] HTTPS in front of it if anyone other than you shares the network.
- [ ] `/downloads` is on storage where filling it up won't take other services down.
- [ ] The container is blocked from your LAN at the firewall (risk 3) if you have unauthenticated devices.
- [ ] `.env` is not committed (it's in `.gitignore`) and not readable by other users: `chmod 600 .env`.
- [ ] `OFFLINE_UID`/`OFFLINE_GID` match a normal user, never `0` (root).

### What to keep an eye on

| What | How | Why |
|---|---|---|
| Updates | `docker compose build --pull --no-cache && docker compose up -d`, monthly or whenever downloads start failing | yt-dlp, FFmpeg and Python security fixes only arrive when you rebuild. Nothing updates itself. |
| Failed logins | `docker compose logs ui \| grep -E " (401\|429) "` | A steady stream of 401s or 429s means something is guessing your password. Find out where it's coming from. |
| Unexpected downloads | Look at `/downloads` now and then | Files you didn't request mean someone else has the password. Change it. |
| Disk space | `df -h` on the downloads volume | See risk 6. |
| Container health | `docker ps`. The status should say `healthy` | `unhealthy` means the server stopped answering. Check the logs. |
| Odd outbound traffic | Your router or firewall logs | Normal traffic is only video sites and their CDNs. Anything else is worth a look. |

**If you suspect a compromise:** `docker compose down`, change `OFFLINE_PASSWORD`, rebuild with `--pull --no-cache`, and check `/downloads` for files you don't recognise before letting any media server scan them.

<br />

## Troubleshooting

<details>
<summary><b>Docker: the folder screen shows /downloads as READ-ONLY, or I can't find my files</b></summary>

`/downloads` in the container is `./downloads` (or `OFFLINE_DOWNLOADS`) on your computer. It's not a separate place. "Read-only" means the folder is owned by a different user than the container's. Run `sudo chown -R 1000:1000 ./downloads` on the host, or rebuild with `OFFLINE_UID=$(id -u) OFFLINE_GID=$(id -g) docker compose up -d --build`. See [Where do my files go?](#where-do-my-files-go)
</details>

<details>
<summary><b>"Address already in use" / the page won't open</b></summary>

Something else (maybe another OFF-LINE) is on port 8765. Run `python app/server.py --port 8770 --open`.
</details>

<details>
<summary><b>Warnings about the YouTube "n challenge" or a JavaScript runtime</b></summary>

YouTube needs a JavaScript runtime for full format support. Install **Deno** (Setup screen → Option A, or `winget install DenoLand.Deno` / `brew install deno`). OFF-LINE falls back to Node.js if that's all you have. If warnings persist, update yt-dlp: `.\yt-dlp.exe -U` (Windows), or rebuild the Docker image. YouTube changes often, and fresh yt-dlp releases follow.
</details>

<details>
<summary><b>The toolbox says a tool is "found but can't be started"</b></summary>

The file exists but won't run: wrong platform (for example a Windows `.exe` on Linux), a corrupt download, or no execute permission. Delete it and use **Set it up for me**, or install it with your package manager.
</details>

<details>
<summary><b>I installed tools with winget / apt / brew, but OFF-LINE still can't see them</b></summary>

A running process keeps the `PATH` it started with. Stop OFF-LINE (<kbd>Ctrl</kbd>+<kbd>C</kbd>), open a new terminal, and start it again.
</details>

<details>
<summary><b>Downloads in Docker are owned by root / the wrong user</b></summary>

Build with your IDs: `OFFLINE_UID=$(id -u) OFFLINE_GID=$(id -g) docker compose up -d --build`.
</details>

<br />

## Responsible use

Use OFF-LINE only to download and convert content you own, have permission to use, or are otherwise legally entitled to copy. Follow applicable copyright law, license conditions and each service's terms.

**Fair use is not automatic permission to download copyrighted music.** In the United States it is a case-by-case legal analysis, and other countries have different exceptions. Personal use, educational intent or crediting the creator does not by itself establish fair use. This project makes no claim that any particular download qualifies, and this README is not legal advice.

Do not use OFF-LINE to infringe copyright, redistribute content without authorization, or bypass DRM or access controls. Being technically able to download something does not give you rights to it.

<br />

## Credits

OFF-LINE stands entirely on the shoulders of:

- **[yt-dlp](https://github.com/yt-dlp/yt-dlp)**, the engine that does all the real work ([license](https://github.com/yt-dlp/yt-dlp#license))
- **[FFmpeg](https://ffmpeg.org)**, which converts, merges and tags ([legal](https://ffmpeg.org/legal.html); licensing depends on the build)
- **[Deno](https://deno.com)**, the JavaScript runtime yt-dlp uses for YouTube
- **[Bangers](https://fonts.google.com/specimen/Bangers)** and **[Comic Neue](https://fonts.google.com/specimen/Comic+Neue)** fonts (SIL Open Font License)

None of these projects are affiliated with or endorse OFF-LINE, and their binaries are not shipped in this repository. Redistributing them carries their own license obligations.

<br />

## Roadmap

| Version | What | Status |
|---|---|---|
| v1.0.0 | Web UI, guided CLI, toolbox check and setup, Docker, security hardening | Released 2026-12-15 |
| v1.0.1 | Docker on Linux, Windows and macOS, saving to any folder you choose | Released 2026-12-17 |
| v1.0.2 | Ready-made image on [Docker Hub](https://hub.docker.com/r/dcodemaster/offline) | Image published 2026-12-27; automatic publishing still planned |
| v1.1.0 | Spotify support (if it can be done properly) | Planned |
| v2.0.0 | Stable multi-source downloads | Planned |

Full details in the [changelog](CHANGELOG.md).

<br />

## License

[CC0 1.0 Universal](LICENSE). OFF-LINE's own code is in the public domain. Third-party tools keep their own licenses.

<br />

<p align="center">
  <img src="app/web/logo.svg" alt="" width="44" /><br />
  Designed and built by <a href="https://deveshacharya.is-a.dev"><b>Devesh Acharya</b></a>
</p>
