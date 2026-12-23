"""Serves the Swath map page and FastAPI server.

`python -m swath.map.server` (or `make mapa` / `swath --serve`) starts it on
localhost. On Cloud Run (`K_SERVICE` set) or containers (`SWATH_HOST` /
`FIELD_SHIFT_HOST` set), it listens on every interface on `$PORT` (default 8765)
without opening a browser.
"""

import os
import webbrowser

import uvicorn
from dotenv import load_dotenv

from swath.api.app import (
    conversation_available,
    create_app,
    describe_boundary,
    page_config,
)
from swath.map.conversation import AgentBridge
from swath.settings import REPO_ROOT, get_settings

HOST = "127.0.0.1"
PORT = 8765

__all__ = [
    "conversation_available",
    "create_app",
    "describe_boundary",
    "main",
    "page_config",
    "serve",
]


def _default_static_dir():
    settings = get_settings()
    if settings.static_dir is not None:
        return settings.static_dir
    candidate = REPO_ROOT / "web" / ".output" / "public"
    return candidate if (candidate / "index.html").is_file() else None


def serve(port: int = PORT, open_browser: bool = True, host: str = HOST) -> None:
    """Starts the FastAPI server via Uvicorn."""
    load_dotenv(REPO_ROOT / ".env")
    bridge = AgentBridge() if conversation_available() else None
    app = create_app(bridge=bridge, static_dir=_default_static_dir())
    url = f"http://{host}:{port}/"
    print(
        f"Mapa do talhão e conversa com o agente em {url} (Ctrl-C para sair)",
        flush=True,
    )
    if open_browser:
        webbrowser.open(url)
    uvicorn.run(app, host=host, port=port, log_level="warning")


def main() -> None:
    if os.environ.get("K_SERVICE"):
        serve(int(os.environ.get("PORT", "8080")), open_browser=False, host="0.0.0.0")
    elif host := (os.environ.get("SWATH_HOST") or os.environ.get("FIELD_SHIFT_HOST")):
        serve(int(os.environ.get("PORT", str(PORT))), open_browser=False, host=host)
    else:
        serve()


if __name__ == "__main__":
    main()
