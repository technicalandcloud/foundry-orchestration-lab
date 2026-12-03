"""Local web page: ``python -m orchestration_lab --web``.

A single page (``web/index.html``) that runs the patterns and shows live what
the agents do: text, tools, handoffs, speaking turns, Magentic plan. It is
available in French and English (FR/EN switch in the page).

The server only listens on 127.0.0.1: it cannot be reached from the network.
The browser and the server talk over a WebSocket:

- the browser sends ``{"type": "run", "pattern", "provider", "task", "lang", "delay"}``;
- the server sends the workflow events back, one per message;
- in handoff, it sends ``{"type": "waiting"}`` and expects ``{"type": "reply", "text"}``.
"""

from __future__ import annotations

import asyncio
import contextlib
import inspect
import os
import threading
import webbrowser
from collections.abc import AsyncIterator
from importlib.resources import files
from typing import Any

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.responses import HTMLResponse

from .config import PROVIDERS, get_provider, load_env
from .i18n import LANGUAGES, default_language, set_language, t
from .patterns import PATTERNS
from .runner import enable_tracing, run_pattern

# Provider whose tracing is turned on at startup (--trace option), or None.
_tracing: str | None = None


@contextlib.asynccontextmanager
async def _lifespan(_: FastAPI) -> AsyncIterator[None]:
    if _tracing:
        await enable_tracing(get_provider(_tracing))
    yield


app = FastAPI(title="Multi-agent orchestration lab", docs_url=None, redoc_url=None, lifespan=_lifespan)


@app.get("/", response_class=HTMLResponse)
def page() -> str:
    return files("orchestration_lab").joinpath("web/index.html").read_text(encoding="utf-8")


def pattern_source(module) -> str:
    """The pattern's real code (the module's functions, in file order), shown as is."""
    functions = [f for _, f in inspect.getmembers(module, inspect.isfunction) if f.__module__ == module.__name__]
    functions.sort(key=lambda f: f.__code__.co_firstlineno)
    return "\n\n".join(inspect.getsource(f).rstrip() for f in functions)


@app.get("/api/config")
def configuration() -> dict[str, Any]:
    load_env()
    return {
        "languages": list(LANGUAGES),
        "default_language": default_language(),
        "patterns": [
            {
                "key": key,
                # Both languages at once: the page switches without reloading.
                "name": m.NAME,
                "description": m.DESCRIPTION,
                "task": m.TASK,
                "file": f"src/orchestration_lab/patterns/{m.__name__.rsplit('.', 1)[-1]}.py",
                "code": pattern_source(m),
            }
            for key, m in PATTERNS.items()
        ],
        "providers": list(PROVIDERS),
        "default_provider": (os.getenv("MODEL_PROVIDER") or "demo").lower(),
    }


LOCAL_HOSTS = ("127.0.0.1", "localhost")


def is_local_page(ws: WebSocket) -> bool:
    """True if the WebSocket comes from the lab's own page (or from a non-browser client).

    Listening on 127.0.0.1 is not enough: browsers do not apply CORS to WebSockets, so
    any website open in the same browser could connect to ws://127.0.0.1:8000/ws and
    start runs on Foundry or Gemini, at your expense. A browser always sends ``Origin``;
    it must be this very server. The ``Host`` check also blocks DNS rebinding.
    """
    host = ws.headers.get("host", "")
    if host.rsplit(":", 1)[0] not in LOCAL_HOSTS:
        return False
    origin = ws.headers.get("origin")
    return origin is None or origin == f"http://{host}"


@app.websocket("/ws")
async def stream(ws: WebSocket) -> None:
    if not is_local_page(ws):
        await ws.close(code=1008)  # policy violation
        return
    await ws.accept()
    with contextlib.suppress(WebSocketDisconnect):
        while True:
            request = await ws.receive_json()
            if request.get("type") == "run":
                await _run(ws, request)


async def _run(ws: WebSocket, request: dict[str, Any]) -> None:
    queue: asyncio.Queue[dict[str, Any] | None] = asyncio.Queue()

    async def sender() -> None:
        # A single sender: events leave in the order they were produced.
        while (message := await queue.get()) is not None:
            await ws.send_json(message)

    async def ask_user() -> str:
        queue.put_nowait({"type": "waiting"})
        while True:
            message = await ws.receive_json()
            if message.get("type") == "reply":
                return str(message.get("text", ""))

    sending = asyncio.create_task(sender())
    try:
        # The language lives in a context variable: it only applies to this run.
        set_language(request.get("lang"))
        key = request.get("pattern")
        if key not in PATTERNS:
            raise ValueError(f"Unknown pattern '{key}'.")
        module = PATTERNS[key]
        p = get_provider(request.get("provider"))
        if p.name == "demo" and request.get("delay") is not None:
            # Demo speed (pause between two scripted answers), handy when filming. Kept on
            # this run's provider: another tab running at the same time keeps its own speed.
            p.demo_delay = max(0.0, min(5.0, float(request["delay"])))
        task = (request.get("task") or "").strip() or t(module.TASK)
        queue.put_nowait({"type": "start", "pattern": key, "name": t(module.NAME), "provider": p.name, "task": task})
        await run_pattern(module, p, task, verbose=False, listener=queue.put_nowait, ask_user=ask_user)
    except WebSocketDisconnect:
        raise
    except (Exception, SystemExit) as e:  # noqa: BLE001 — show everything in the page; SystemExit: incomplete .env
        queue.put_nowait({"type": "error", "message": str(e) or type(e).__name__})
        queue.put_nowait({"type": "done", "result": "", "speakers": [], "tools": [], "handoffs": []})
    finally:
        queue.put_nowait(None)
        with contextlib.suppress(Exception):
            await sending


def start_server(port: int = 8000, open_browser: bool = True, tracing: str | None = None) -> None:
    """Starts the local server and opens the page in the default browser."""
    import uvicorn

    global _tracing
    _tracing = tracing
    url = f"http://127.0.0.1:{port}"
    print(f"Web page / page web : {url}   (Ctrl+C)")
    if open_browser:
        # Give the server a moment to start before opening the tab.
        threading.Timer(1.0, webbrowser.open, args=(url,)).start()
    uvicorn.run(app, host="127.0.0.1", port=port, log_level="warning")
