# YT Audio to MP3 BootStrapper

> [!NOTE]
> This repo is not an ORIGINAL WORK- rather, this is a quick setup based project. Big creds to `yt-dlp` project for making this software- in this repo, I am just going to provide a script by which you can bootstrap fast and start downloading the music!

A small Windows and Linux bootstrapper that reads one YouTube URL per line from `urls.txt`, downloads audio using [yt-dlp](https://github.com/yt-dlp/yt-dlp), and converts it to MP3 using [FFmpeg](https://ffmpeg.org/).

## Requirements

- Windows 10 or later on an Intel or AMD 64-bit PC, with PowerShell 5.1 or later; or Linux on x86_64 or ARM64 with glibc.
- On Linux, `curl`, `tar`, `xz`, and `unzip` must be installed.
- An internet connection and space for your downloaded audio.

## Quick Setup

### 1. Get This Project

Download or clone this repository and open its folder in a terminal.

### 2. Install The Tools

Windows (Command Prompt or PowerShell):

```powershell
.\setup.bat
```

Linux:

```sh
sh setup.sh
```

Setup downloads missing binaries from the latest [yt-dlp release](https://github.com/yt-dlp/yt-dlp/releases/latest), [FFmpeg builds](https://github.com/BtbN/FFmpeg-Builds/releases/tag/latest), and [Deno release](https://github.com/denoland/deno/releases/latest). Deno is needed for full YouTube support. The downloads are large. Existing files are kept, so rerunning setup does not update them. No administrator permissions or permanent PATH changes are needed.

### 3. Add Your URLs

Create a plain text file named **`urls.txt`** in the project folder. Paste one YouTube URL per line, then save it. For example:

```text
# Replace this example with content you are authorized to download.
https://www.youtube.com/watch?v=VIDEO_ID
```

Blank lines and lines beginning with `#` are ignored. The executables and personal URL lists are not included with this repository.

## Run

Windows:

```powershell
.\download-mp3.bat
```

Linux:

```sh
sh download-mp3.sh
```

Both launchers save MP3 files in `downloads1`, using the video title and ID as the filename. They select the best available audio and use FFmpeg's highest-quality MP3 VBR setting. Conversion cannot improve the original source quality. A video URL containing a playlist parameter downloads only that video, not the entire playlist.

To run yt-dlp directly, for example to check its version:

```powershell
.\yt-dlp.exe --version
```

```sh
./yt-dlp --version
```

When using yt-dlp directly for YouTube, make Deno available on PATH or specify it with `--js-runtimes deno:PATH_TO_DENO`. Use `--ffmpeg-location .` to select the local FFmpeg tools. To update yt-dlp, run `./yt-dlp -U` on Linux or `.\yt-dlp.exe -U` on Windows. To refresh FFmpeg or Deno, remove the corresponding local binaries and rerun setup.

## Responsible Use and Fair Use

Use this project only to download and convert content you own, have permission to use, or are otherwise legally entitled to copy. Follow applicable copyright law, license conditions, and the relevant service's terms.

**Fair use is not automatic permission to download copyrighted music.** In the United States it is a case-specific legal analysis; other countries have different exceptions. Personal use, educational intent, or crediting the creator alone does not establish fair use. This project makes no claim that any particular download qualifies, and this README is not legal advice.

Do not use this project to infringe copyright, redistribute content without authorization, or bypass DRM or access controls. Technical ability to download something does not grant rights to it.

## Third-Party Software

This project is an independent wrapper, not affiliated with or endorsed by YouTube, yt-dlp, or FFmpeg. Their executables are not distributed here.

yt-dlp and FFmpeg remain subject to their own licenses and notices. Consult [yt-dlp's licensing information](https://github.com/yt-dlp/yt-dlp#license) and [FFmpeg's legal information](https://ffmpeg.org/legal.html). FFmpeg licensing depends on the build and enabled components. A disclaimer in this README does not replace any obligations that would apply if you redistribute third-party binaries.