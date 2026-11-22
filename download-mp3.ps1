$ErrorActionPreference = 'Stop'

$env:PATH = "$PSScriptRoot;$env:PATH"
$downloader = Join-Path $PSScriptRoot 'yt-dlp.exe'
$urlFile = Join-Path $PSScriptRoot 'urls.txt'

foreach ($requiredFile in @($downloader, $urlFile)) {
    if (-not (Test-Path -LiteralPath $requiredFile -PathType Leaf)) {
        throw "Required file not found: $requiredFile"
    }
}

$ffmpegArguments = @()
if ((Test-Path -LiteralPath (Join-Path $PSScriptRoot 'ffmpeg.exe') -PathType Leaf) -and
    (Test-Path -LiteralPath (Join-Path $PSScriptRoot 'ffprobe.exe') -PathType Leaf)) {
    $ffmpegArguments = @('--ffmpeg-location', $PSScriptRoot)
} elseif (-not (Get-Command ffmpeg -CommandType Application -ErrorAction SilentlyContinue) -or
          -not (Get-Command ffprobe -CommandType Application -ErrorAction SilentlyContinue)) {
    throw 'MP3 conversion needs FFmpeg. Put ffmpeg.exe and ffprobe.exe beside this script, or add both to PATH.'
}

& $downloader @ffmpegArguments `
    --batch-file $urlFile `
    --no-playlist `
    --format 'bestaudio/best' `
    --extract-audio `
    --audio-format mp3 `
    --audio-quality 0 `
    --paths (Join-Path $PSScriptRoot 'downloads1') `
    --output '%(title)s [%(id)s].%(ext)s'

exit $LASTEXITCODE