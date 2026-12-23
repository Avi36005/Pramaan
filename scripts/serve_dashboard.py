"""Serve the recorded dashboard and local v4 CUDA reader together on loopback."""

import inspect
import sys
import threading
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import uvicorn
from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from pramaan.app import api
from pramaan.intake import split
from pramaan.render import RenderError, render_bytes


def upright(data):
    """Turn phone photos the right way up before the frozen renderer sees them."""
    try:
        parts = split("upload", data)
    except ValueError as e:
        raise RenderError(str(e)) from None
    if len(parts) != 1:
        raise RenderError(f"{len(parts)} pages; upload one page, or use scripts/run_on_folder.py")
    return render_bytes(parts[0][2])


api.render_bytes = upright  # api.py itself is locked by docs/FROZEN.sha256


class SharedStore(api.Store):
    """The server answers requests in several threads but keeps one SQLite connection, so take turns."""

    def __init__(self, path):
        self._turn = threading.RLock()
        super().__init__(path)

    def __getattribute__(self, name):
        value = super().__getattribute__(name)
        if not inspect.ismethod(value):
            return value

        def locked(*args, **kwargs):
            with self._turn:
                return value(*args, **kwargs)
        return locked


api.Store = SharedStore  # store.py is locked as well


def dashboard(db=ROOT / "var/dashboard-v4.sqlite", backend="patram-cuda", fixtures=None):
    dist = ROOT / "dashboard/dist"
    if not (dist / "data/bundle.json").exists():
        raise SystemExit("Build the dashboard first. See docs/guides/INSTALL.md.")
    service = api.create_app(
        db_path=str(db),
        backend=backend,
        fixtures=fixtures,
        policy_path=str(ROOT / "policies/policy-v4.json"),
    )
    app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)

    @app.get("/")
    def index():
        return FileResponse(dist / "index.html")

    for name in ("assets", "data", "figures"):
        app.mount("/" + name, StaticFiles(directory=dist / name))
    app.mount("/", service)
    return app


if __name__ == "__main__":
    uvicorn.run(dashboard(), host="127.0.0.1", port=8765)
