$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12

if (-not [Environment]::Is64BitOperatingSystem -or $env:PROCESSOR_ARCHITECTURE -eq 'ARM64') {
    throw 'Windows setup requires a 64-bit Intel or AMD PC.'
}

$temporaryDirectory = Join-Path ([IO.Path]::GetTempPath()) ([Guid]::NewGuid().ToString())
New-Item -ItemType Directory -Path $temporaryDirectory | Out-Null
try {
    $downloader = Join-Path $PSScriptRoot 'yt-dlp.exe'
    if (-not (Test-Path -LiteralPath $downloader -PathType Leaf)) {
        Write-Host 'Downloading yt-dlp...'
        $download = Join-Path $temporaryDirectory 'yt-dlp.exe'
        Invoke-WebRequest -UseBasicParsing -Uri 'https://github.com/yt-dlp/yt-dlp/releases/latest/download/yt-dlp.exe' -OutFile $download
        Move-Item -LiteralPath $download -Destination $downloader
    }

    $ffmpeg = Join-Path $PSScriptRoot 'ffmpeg.exe'
    $ffprobe = Join-Path $PSScriptRoot 'ffprobe.exe'
    if (-not (Test-Path -LiteralPath $ffmpeg -PathType Leaf) -or -not (Test-Path -LiteralPath $ffprobe -PathType Leaf)) {
        Write-Host 'Downloading FFmpeg...'
        $archive = Join-Path $temporaryDirectory 'ffmpeg.zip'
        Invoke-WebRequest -UseBasicParsing -Uri 'https://github.com/BtbN/FFmpeg-Builds/releases/download/latest/ffmpeg-master-latest-win64-lgpl.zip' -OutFile $archive
        Expand-Archive -LiteralPath $archive -DestinationPath (Join-Path $temporaryDirectory 'ffmpeg')
        foreach ($name in @('ffmpeg.exe', 'ffprobe.exe')) {
            $destination = Join-Path $PSScriptRoot $name
            if (-not (Test-Path -LiteralPath $destination -PathType Leaf)) {
                $source = @(Get-ChildItem -LiteralPath (Join-Path $temporaryDirectory 'ffmpeg') -Filter $name -File -Recurse)
                if ($source.Count -ne 1) { throw "Could not find $name in the FFmpeg archive." }
                Copy-Item -LiteralPath $source[0].FullName -Destination $destination
            }
        }
    }

    $deno = Join-Path $PSScriptRoot 'deno.exe'
    if (-not (Test-Path -LiteralPath $deno -PathType Leaf)) {
        Write-Host 'Downloading Deno...'
        $archive = Join-Path $temporaryDirectory 'deno.zip'
        Invoke-WebRequest -UseBasicParsing -Uri 'https://github.com/denoland/deno/releases/latest/download/deno-x86_64-pc-windows-msvc.zip' -OutFile $archive
        Expand-Archive -LiteralPath $archive -DestinationPath (Join-Path $temporaryDirectory 'deno')
        Copy-Item -LiteralPath (Join-Path $temporaryDirectory 'deno\deno.exe') -Destination $deno
    }

    Write-Host 'Setup complete. Run download-mp3.bat after adding URLs to urls.txt.'
} finally {
    Remove-Item -LiteralPath $temporaryDirectory -Recurse -Force -ErrorAction SilentlyContinue
}