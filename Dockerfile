FROM ghcr.io/astral-sh/uv:python3.13-bookworm-slim

LABEL local.repo="mailu-cli" \
      local.purpose="python test and uvx runner" \
      local.lifecycle="disposable"

ENV UV_CACHE_DIR=/uv-cache \
    UV_LINK_MODE=copy \
    HOME=/tmp \
    XDG_CACHE_HOME=/tmp/.cache \
    XDG_CONFIG_HOME=/tmp/.config \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

RUN mkdir -p /uv-cache /app && chmod 1777 /uv-cache /app

WORKDIR /app
