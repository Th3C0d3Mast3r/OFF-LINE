# syntax=docker/dockerfile:1
#
# OFF-LINE: a friendly face for yt-dlp.
#
#   docker compose up -d            # web UI on http://localhost:8765
#   docker compose run --rm cli     # interactive CLI
#
# Everything the app needs is baked in:
#   - yt-dlp  (pip, with its default extras such as the YouTube challenge solver)
#   - FFmpeg  (Debian package)
#   - Deno    (official binary, the JavaScript runtime yt-dlp uses for YouTube)

ARG PYTHON_VERSION=3.12
# "bin" = latest Deno; pin with e.g. --build-arg DENO_TAG=bin-2.5.6
ARG DENO_TAG=bin

# Deno ships a tiny image that only contains its binary.
FROM denoland/deno:${DENO_TAG} AS deno

FROM python:${PYTHON_VERSION}-slim

# Pin with: docker build --build-arg YTDLP_VERSION=2026.10.26 .
ARG YTDLP_VERSION=""
ARG UID=1000
ARG GID=1000

LABEL org.opencontainers.image.title="OFF-LINE" \
      org.opencontainers.image.description="A local web UI and CLI for yt-dlp" \
      org.opencontainers.image.source="https://github.com/Th3C0d3Mast3r/mp3-downloader-bootstrap" \
      org.opencontainers.image.licenses="CC0-1.0" \
      org.opencontainers.image.authors="Devesh Acharya <https://deveshacharya.is-a.dev>"

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    YTW_HOST=0.0.0.0 \
    YTW_PORT=8765 \
    YTW_IN_DOCKER=1 \
    YTW_SAVE_ROOT=/downloads \
    YTW_DEFAULT_DIR=/downloads \
    YTW_TOOLS_DIR=/opt/off-line/tools \
    HOME=/tmp/home \
    XDG_CACHE_HOME=/tmp/cache \
    DENO_DIR=/tmp/deno

RUN apt-get update \
 && apt-get install -y --no-install-recommends ffmpeg ca-certificates \
 && rm -rf /var/lib/apt/lists/*

COPY --from=deno /deno /usr/local/bin/deno

RUN pip install --upgrade "yt-dlp[default]${YTDLP_VERSION:+==${YTDLP_VERSION}}"

RUN groupadd --gid "${GID}" offline \
 && useradd --uid "${UID}" --gid "${GID}" --create-home --shell /usr/sbin/nologin offline \
 && mkdir -p /downloads /opt/off-line/tools \
 && chown offline:offline /downloads

# App code is owned by root and read-only for the app user: a compromised
# process can't rewrite the server it runs in.
WORKDIR /opt/off-line
COPY app/ ./app/
COPY LICENSE README.md ./
RUN chmod -R a-w /opt/off-line

USER offline
VOLUME ["/downloads"]
EXPOSE 8765

HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=3 \
  CMD python -c "import os,urllib.request; urllib.request.urlopen('http://127.0.0.1:%s/healthz' % os.environ.get('YTW_PORT','8765'), timeout=4)" || exit 1

CMD ["python", "app/server.py"]
