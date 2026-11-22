#!/bin/sh
set -eu

root=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)

if [ "$(uname -s)" != Linux ]; then
    echo 'This setup script requires Linux.' >&2
    exit 1
fi
case "$(uname -m)" in
    x86_64) yt_asset=yt-dlp_linux; ffmpeg_arch=linux64; deno_arch=x86_64 ;;
    aarch64|arm64) yt_asset=yt-dlp_linux_aarch64; ffmpeg_arch=linuxarm64; deno_arch=aarch64 ;;
    *) echo 'Linux setup requires an x86_64 or ARM64 processor.' >&2; exit 1 ;;
esac

for command in curl tar xz unzip; do
    if ! command -v "$command" >/dev/null 2>&1; then
        echo "Missing required command: $command" >&2
        exit 1
    fi
done

temporary_directory=$(mktemp -d)
trap 'rm -rf -- "$temporary_directory"' EXIT HUP INT TERM

if [ ! -f "$root/yt-dlp" ]; then
    echo 'Downloading yt-dlp...'
    curl -fL --retry 3 "https://github.com/yt-dlp/yt-dlp/releases/latest/download/$yt_asset" -o "$temporary_directory/yt-dlp"
    chmod +x "$temporary_directory/yt-dlp"
    mv -n "$temporary_directory/yt-dlp" "$root/yt-dlp"
fi

if [ ! -f "$root/ffmpeg" ] || [ ! -f "$root/ffprobe" ]; then
    echo 'Downloading FFmpeg...'
    curl -fL --retry 3 "https://github.com/BtbN/FFmpeg-Builds/releases/download/latest/ffmpeg-master-latest-$ffmpeg_arch-lgpl.tar.xz" -o "$temporary_directory/ffmpeg.tar.xz"
    mkdir "$temporary_directory/ffmpeg"
    tar -xJf "$temporary_directory/ffmpeg.tar.xz" -C "$temporary_directory/ffmpeg" --strip-components=1
    for binary in ffmpeg ffprobe; do
        if [ ! -f "$root/$binary" ]; then
            test -f "$temporary_directory/ffmpeg/bin/$binary"
            cp -n "$temporary_directory/ffmpeg/bin/$binary" "$root/$binary"
            chmod +x "$root/$binary"
        fi
    done
fi

if [ ! -f "$root/deno" ]; then
    echo 'Downloading Deno...'
    curl -fL --retry 3 "https://github.com/denoland/deno/releases/latest/download/deno-$deno_arch-unknown-linux-gnu.zip" -o "$temporary_directory/deno.zip"
    unzip -q "$temporary_directory/deno.zip" -d "$temporary_directory/deno"
    chmod +x "$temporary_directory/deno/deno"
    mv -n "$temporary_directory/deno/deno" "$root/deno"
fi

echo 'Setup complete. Run sh download-mp3.sh after adding URLs to urls.txt.'