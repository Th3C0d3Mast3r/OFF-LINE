#!/bin/sh
set -eu

root=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
for file in yt-dlp ffmpeg ffprobe; do
    if [ ! -x "$root/$file" ]; then
        echo "Missing executable $file. Run sh setup.sh first." >&2
        exit 1
    fi
done
if [ ! -f "$root/urls.txt" ]; then
    echo 'Missing urls.txt. Add one URL per line.' >&2
    exit 1
fi

PATH="$root:$PATH"
export PATH
exec "$root/yt-dlp" --ffmpeg-location "$root" \
    --batch-file "$root/urls.txt" --no-playlist --format 'bestaudio/best' \
    --extract-audio --audio-format mp3 --audio-quality 0 \
    --paths "$root/downloads1" --output '%(title)s [%(id)s].%(ext)s'