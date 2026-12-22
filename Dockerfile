# The map page: the form (no key needed) and, with GOOGLE_API_KEY, the
# conversation with the agent. Runs on any Docker host (see "Rodar no seu
# servidor" in the README) and on Cloud Run (make deploy).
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
# instance runs (the container's disk, gone when the instance stops).
COPY --chown=app fixtures ./fixtures
RUN uv sync --locked --no-dev

# Conversations go to /app/data; mount a volume there (and on /app/fixtures,
# the NASA cache) to keep them when the container is replaced.
RUN mkdir /app/data
ENV PATH="/app/.venv/bin:$PATH" \
    FIELD_SHIFT_HOST=0.0.0.0 \
    PORT=8765 \
    FIELD_SHIFT_SESSION_URI=sqlite:////app/data/session.db
EXPOSE 8765
CMD ["python", "-m", "field_shift.map.server"]
