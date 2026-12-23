# Stage 1: build the Nuxt 4 SPA statically (zero Node.js in runtime).
FROM node:25-slim AS web-builder

RUN npm install -g pnpm@12
WORKDIR /web
COPY web/package.json web/pnpm-lock.yaml web/pnpm-workspace.yaml ./
RUN pnpm install --frozen-lockfile
COPY web/ ./
RUN pnpm generate

# Stage 2: Python 3.12 runtime serving FastAPI + static Nuxt SPA on a single port.
FROM python:3.12-slim

COPY --from=ghcr.io/astral-sh/uv:0.13.6 /uv /bin/uv
ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PYTHON_DOWNLOADS=0 \
    PYTHONUNBUFFERED=1

WORKDIR /app
RUN useradd --create-home --uid 10001 app && chown app /app
USER app

# Dependencies first, in their own layer: they change less than the code.
COPY --chown=app pyproject.toml uv.lock README.md ./
RUN uv sync --locked --no-dev --no-install-project

COPY --chown=app src ./src
# The recorded NASA responses start the cache; live mode adds to it while the
# instance runs (mount /app/fixtures for persistence).
COPY --chown=app fixtures ./fixtures
COPY --from=web-builder --chown=app /web/.output/public ./web-public
RUN uv sync --locked --no-dev

# Conversations go to /app/data; mount a volume there (and on /app/fixtures,
# the NASA cache) to keep them when the container is replaced.
RUN mkdir /app/data
ENV PATH="/app/.venv/bin:$PATH" \
    SWATH_HOST=0.0.0.0 \
    PORT=8765 \
    SWATH_STATIC_DIR=/app/web-public \
    SWATH_SESSION_URI=sqlite:////app/data/session.db
EXPOSE 8765

HEALTHCHECK --interval=30s --timeout=5s --start-period=15s --retries=3 \
  CMD python -c "import os, urllib.request; urllib.request.urlopen(f'http://127.0.0.1:{os.environ.get(\"PORT\", \"8765\")}/health', timeout=3)" || exit 1

CMD ["python", "-m", "swath.map.server"]
