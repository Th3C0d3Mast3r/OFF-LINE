# syntax=docker/dockerfile:1
#
# OFF-LINE: a friendly face for yt-dlp.
#
#   docker compose up -d            # web UI on http://localhost:8765
#   docker compose run --rm cli     # interactive CLI
#
# Two phases, so the image people download only holds what runs:
#   build     downloads and unpacks everything, then is thrown away
#   runtime   Python + the finished pieces copied out of build (this is pushed)
#
# What ends up in the runtime image:
#   - yt-dlp  (pip, with its default extras such as the YouTube challenge solver)
#   - FFmpeg  (BtbN shared build: ffmpeg, ffprobe and their libraries only.
#              Debian's package would drag in ~490 MB of GPU drivers, fonts...)
#   - Deno    (official binary, the JavaScript runtime yt-dlp uses for YouTube)

ARG PYTHON_VERSION=3.12
# "bin" = latest Deno; pin with e.g. --build-arg DENO_TAG=bin-2.5.6
ARG DENO_TAG=bin
# FFmpeg stable release branch, as named by github.com/BtbN/FFmpeg-Builds
ARG FFMPEG_BRANCH=8.1

# ---------------------------------------------------------------- downloads --
# Deno ships a tiny image that only contains its binary.
FROM denoland/deno:${DENO_TAG} AS deno

# One stage per CPU type; only the one being built for is downloaded.
FROM scratch AS ffmpeg-amd64
ARG FFMPEG_BRANCH
ADD https://github.com/BtbN/FFmpeg-Builds/releases/download/latest/ffmpeg-n${FFMPEG_BRANCH}-latest-linux64-gpl-shared-${FFMPEG_BRANCH}.tar.xz /ffmpeg.tar.xz

FROM scratch AS ffmpeg-arm64
ARG FFMPEG_BRANCH
ADD https://github.com/BtbN/FFmpeg-Builds/releases/download/latest/ffmpeg-n${FFMPEG_BRANCH}-latest-linuxarm64-gpl-shared-${FFMPEG_BRANCH}.tar.xz /ffmpeg.tar.xz

FROM ffmpeg-${TARGETARCH} AS ffmpeg

# ------------------------------------------------------------ phase 1: build --
FROM python:${PYTHON_VERSION}-slim AS build

# Pin with: docker build --build-arg YTDLP_VERSION=2026.10.26 .
ARG YTDLP_VERSION=""
ENV PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

# yt-dlp in its own folder, without a second copy of pip
RUN python -m venv --without-pip /opt/venv \
 && pip --python /opt/venv/bin/python install "yt-dlp[default]${YTDLP_VERSION:+==${YTDLP_VERSION}}"

# Keep ffmpeg, ffprobe, the shared libraries and the license; drop ffplay,
# headers and docs. (Python unpacks it because the slim image has no xz.)
COPY --from=ffmpeg /ffmpeg.tar.xz /tmp/ffmpeg.tar.xz
RUN mkdir -p /tmp/ff /out/bin /out/lib /out/share/licenses/ffmpeg \
 && python -c "import tarfile; tarfile.open('/tmp/ffmpeg.tar.xz').extractall('/tmp/ff', filter='data')" \
 && cp /tmp/ff/*/bin/ffmpeg /tmp/ff/*/bin/ffprobe /out/bin/ \
 && cp -a /tmp/ff/*/lib/*.so* /out/lib/ \
 && cp /tmp/ff/*/LICENSE* /out/share/licenses/ffmpeg/ \
 && chown -R root:root /out

# App code is owned by root and read-only for the app user: a compromised
# process can't rewrite the server it runs in.
COPY app/ /opt/off-line/app/
COPY LICENSE /opt/off-line/
RUN mkdir -p /opt/off-line/tools && chmod -R a+rX,a-w /opt/off-line

# ---------------------------------------------------------- phase 2: runtime --
FROM python:${PYTHON_VERSION}-slim AS runtime

ARG UID=1000
ARG GID=1000

LABEL org.opencontainers.image.title="OFF-LINE" \
      org.opencontainers.image.description="A local web UI and CLI for yt-dlp" \
      org.opencontainers.image.source="https://github.com/Th3C0d3Mast3r/mp3-downloader-bootstrap" \
      org.opencontainers.image.licenses="CC0-1.0" \
      org.opencontainers.image.authors="Devesh Acharya <https://deveshacharya.is-a.dev>"

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PATH=/opt/venv/bin:$PATH \
    YTW_HOST=0.0.0.0 \
    YTW_PORT=8765 \
    YTW_IN_DOCKER=1 \
    YTW_SAVE_ROOT=/downloads \
    YTW_DEFAULT_DIR=/downloads \
    YTW_TOOLS_DIR=/opt/off-line/tools \
    HOME=/tmp/home \
    XDG_CACHE_HOME=/tmp/cache \
    DENO_DIR=/tmp/deno

COPY --from=deno /deno /usr/local/bin/deno
COPY --from=build /out/ /usr/local/
COPY --from=build /opt/venv /opt/venv
COPY --from=build /opt/off-line /opt/off-line

# Register FFmpeg's libraries, create the app user, then prove every tool
# starts: a missing library fails the build here, not on someone's computer.
RUN ldconfig \
 && groupadd --gid "${GID}" offline \
 && useradd --uid "${UID}" --gid "${GID}" --create-home --shell /usr/sbin/nologin offline \
 && mkdir -p /downloads \
 && chown offline:offline /downloads \
 && ffmpeg -hide_banner -version && ffprobe -hide_banner -version \
 && deno --version && yt-dlp --version \
 && rm -rf /tmp/*

WORKDIR /opt/off-line
USER offline
VOLUME ["/downloads"]
EXPOSE 8765

HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=3 \
  CMD python -c "import os,urllib.request; urllib.request.urlopen('http://127.0.0.1:%s/healthz' % os.environ.get('YTW_PORT','8765'), timeout=4)" || exit 1

CMD ["python", "app/server.py"]
