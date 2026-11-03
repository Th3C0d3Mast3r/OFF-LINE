# YT Audio to MP3 BootStrapper

> [!NOTE]
> This repo is not an ORIGINAL WORK- rather, this is a quick setup based project. Big creds to `yt-dlp` project for making this software- in this repo, I am just going to provide a script by which you can bootstrap fast and start downloading the music!

A small Windows PowerShell script that reads one YouTube URL per line from `urls.txt`, downloads audio using [yt-dlp](https://github.com/yt-dlp/yt-dlp), and converts it to MP3 using [FFmpeg](https://ffmpeg.org/).

## Requirements

- A Windows PC with an Intel or AMD 64-bit processor and PowerShell 5.1 or later.
- An internet connection and space for your downloaded audio.

## Quick Setup

### 1. Get This Project

On this repository's GitHub page, click **Code > Download ZIP**, then right-click the downloaded ZIP and choose **Extract All**. Open the extracted folder containing `download-mp3.ps1`.

### 2. Download yt-dlp

Visit the [official yt-dlp releases page](https://github.com/yt-dlp/yt-dlp/releases/latest). Under **Assets** (click **Show all assets** if necessary), download **`yt-dlp.exe`**, not a source-code ZIP. Put it beside `download-mp3.ps1`.

### 3. Download FFmpeg

Visit the [BtbN FFmpeg builds GitHub releases page](https://github.com/BtbN/FFmpeg-Builds/releases/latest).

Under **Assets**, download **`ffmpeg-master-latest-win64-lgpl.zip`** (click **Show all assets** if needed). Right-click it and choose **Extract All**. Open the extracted folder, then its **`bin`** folder. Copy **both `ffmpeg.exe` and `ffprobe.exe`** beside `download-mp3.ps1`. You do not need `ffplay.exe`.

No installer, administrator permissions, or PATH changes are needed for this setup. Keep antivirus protection enabled and download only from the linked sources; no download is guaranteed risk-free.

### 4. Add Your URLs

Create a plain text file named **`urls.txt`** in the project folder. Paste one YouTube URL per line, then save it. For example:

```text
# Replace this example with content you are authorized to download.
https://www.youtube.com/watch?v=VIDEO_ID
```

Blank lines and lines beginning with `#` are ignored. In File Explorer, enable **View > Show > File name extensions** (Windows 11) or **View > File name extensions** (Windows 10) to make sure the file is not accidentally named `urls.txt.txt`.

Your folder should now look like this:

```text
project-folder/
	download-mp3.ps1
	yt-dlp.exe
	ffmpeg.exe
	ffprobe.exe
	urls.txt
```

The executables and personal URL lists are not included with this repository; you add them locally.

## Run

In File Explorer, open the project folder, type `powershell` in the address bar, and press Enter. Run:

```powershell
.\download-mp3.ps1
```

The script saves MP3 files in `downloads1`, using the video title and ID as the filename. It selects the best available audio and uses FFmpeg's highest-quality MP3 VBR setting. Conversion cannot improve the original source quality. A video URL containing a playlist parameter downloads only that video, not the entire playlist.

To run yt-dlp directly instead, with output in `downloads`:

```powershell
.\yt-dlp.exe --ffmpeg-location . -f bestaudio/best -x --audio-format mp3 --audio-quality 0 --no-playlist -a urls.txt -P downloads
```

If the script reports missing FFmpeg tools, check that **both** `ffmpeg.exe` and `ffprobe.exe` are beside it or available on PATH.

If PowerShell blocks the script, use the direct yt-dlp command above instead; it does not require changing your execution policy.

## Responsible Use and Fair Use

Use this project only to download and convert content you own, have permission to use, or are otherwise legally entitled to copy. Follow applicable copyright law, license conditions, and the relevant service's terms.

**Fair use is not automatic permission to download copyrighted music.** In the United States it is a case-specific legal analysis; other countries have different exceptions. Personal use, educational intent, or crediting the creator alone does not establish fair use. This project makes no claim that any particular download qualifies, and this README is not legal advice.

Do not use this project to infringe copyright, redistribute content without authorization, or bypass DRM or access controls. Technical ability to download something does not grant rights to it.

## Third-Party Software

This project is an independent wrapper, not affiliated with or endorsed by YouTube, yt-dlp, or FFmpeg. Their executables are not distributed here.

yt-dlp and FFmpeg remain subject to their own licenses and notices. Consult [yt-dlp's licensing information](https://github.com/yt-dlp/yt-dlp#license) and [FFmpeg's legal information](https://ffmpeg.org/legal.html). FFmpeg licensing depends on the build and enabled components. A disclaimer in this README does not replace any obligations that would apply if you redistribute third-party binaries.