# Changelog

Every notable change to OFF-LINE is recorded here. Versions follow [Semantic Versioning](https://semver.org): `MAJOR.MINOR.PATCH`.

## Releases

| Version | Quick description | Release date | Is stable |
|---|---|---|---|
| [v2.0.0](#v200--planned) | Stable multi-source downloads: many sites and services through one flow | Not yet released | Planned |
| [v1.1.0](#v110--planned) | Spotify support (if it can be done properly) | Not yet released | Planned |
| [v1.0.0](#v100--2026-12-15) | First release: web UI, guided CLI, toolbox check and setup, Docker, security hardening | 2026-12-15 | Yes |

<br />

## v2.0.0 · Planned

**Goal:** stable multi-source downloading, where links from different sites and services go through one consistent flow.

Nothing here is built yet. The scope may change before release.

<br />

## v1.1.0 · Planned

**Goal:** accept Spotify links (tracks, albums, playlists).

Spotify audio is DRM-protected, and OFF-LINE will not break DRM. The likely approach is to read the track metadata from Spotify and find a matching source with yt-dlp, the way tools such as spotDL do. Whether that ships depends on getting the matching reliable and staying within Spotify's terms.

Nothing here is built yet. The scope may change before release.

<br />

## v1.0.0 · 2026-12-15

The first release. Before this, the repository was a set of bootstrap scripts (`setup.*`, `download-mp3.*`). Those still work and are unchanged.

### Added

**Web UI** (`python app/server.py`)
- A typed intro that credits yt-dlp and FFmpeg, then checks the toolbox live.
- A start screen for choosing between the terminal and the browser.
- **Links:** an unlimited list. Paste many at once, import a `.txt`, edit inline, duplicates flagged, and the list is kept across page refreshes.
- **Folder:** a real folder browser for Windows, Linux and macOS, with quick places, drives, and creating new folders.
- **Options:** about 50 yt-dlp settings in 10 groups, with presets (MP3, M4A, FLAC, 1080p, best video). Less common groups sit in one collapsible **Advanced options** section. A live preview shows the exact yt-dlp command.
- **Download:** a progress card per link (speed, ETA, post-processing stage, saved files), overall progress, Stop, the full log, and Open folder.
- A dark, minimal comic style in the `#0B242A` / `#115350` / `#2B845D` / `#8DBE96` palette, with no emoji.
- A pixel-art headphone logo (`app/web/logo.svg`).
- A footer crediting yt-dlp and FFmpeg, with author links and a back-to-top button.

**Toolbox check and setup**
- yt-dlp, FFmpeg, FFprobe and Deno are found **and executed** before they're trusted. A broken or wrong-platform binary counts as missing.
- Status icons in the top bar show what's installed and what isn't.
- If a required tool is missing, every screen is locked behind a blocking dialog, and the server refuses downloads.
- One-click setup downloads the official builds into the project folder, or shows copy-paste install commands for your OS.
- Node.js is used automatically when Deno is absent.

**CLI** (`python app/cli.py`)
- Runs the same four steps as guided prompts, or fully scripted with flags: `-d`, `-f`, `--preset`, `--set KEY=VALUE`, `-y`, `--dry-run`, `--install-tools`, `--list-options`, `-v`.
- Uses the same option schema and engine as the web UI.

**Docker**
- A `Dockerfile` with yt-dlp, FFmpeg and Deno built in. It runs as a non-root user and has a health check.
- A `docker-compose.yml` with a `ui` service and an on-demand `cli` service. Downloads go to a volume.

**Security**
- Local-only by default. The server **refuses to start** when exposed to the network without a password of at least 10 characters.
- HTTP Basic login with constant-time comparison and a lockout after repeated wrong passwords.
- Protection against DNS rebinding (Host allowlist) and CSRF (same-origin JSON requests only).
- Strict Content-Security-Policy and security headers.
- Extra yt-dlp flags go through an **allowlist**, so nothing can run programs, read files or write outside the save folder.
- Links and proxies pointing at private or loopback addresses are refused when exposed.
- Limits on concurrent jobs and on links per job.
- Container hardening: read-only root filesystem, all capabilities dropped, `no-new-privileges`, and memory, CPU and process limits.

**Docs**
- A README in product style, with screenshots, a feature tour, CLI and Docker guides, configuration, troubleshooting, and an honest homelab safety guide.

### Known issues
- YouTube can print "n challenge solving failed" warnings with some yt-dlp and runtime combinations. Downloads still work. Updating yt-dlp (`yt-dlp -U`, or rebuilding the image) usually fixes it.
- The Docker image has been written but not yet tested on a Docker host.
