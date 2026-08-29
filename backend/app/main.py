

"""FastAPI application entrypoint.

RUN_MODE selects which subsystems boot:
  * all    -> API + workers + schedulers + broadcaster (single container)
  * api    -> HTTP/WS API + broadcaster only
  * worker -> workers + schedulers only (headless background process)
"""
from __future__ import annotations

import os
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from .broadcaster import broadcaster, manager
from .config import settings
from .redis_manager import redis_manager
from .routes import chaos, dlq, tasks, ws
from .worker import worker_pool


@asynccontextmanager
async def lifespan(app: FastAPI):
    await redis_manager.connect()

    if settings.run_mode in ("all", "worker"):
        worker_pool.start()
    if settings.run_mode in ("all", "api"):
        broadcaster.start()

    try:
        yield
    finally:
        if settings.run_mode in ("all", "api"):
            await broadcaster.stop()
        if settings.run_mode in ("all", "worker"):
            await worker_pool.stop()
        await redis_manager.close()


app = FastAPI(
    title="Distributed Task Queue Engine",
    version="1.0.0",
    description="Real-time distributed task queue visualizer backed by Redis.",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(tasks.router)
app.include_router(chaos.router)
app.include_router(dlq.router)
app.include_router(ws.router)


@app.get("/api/health")
async def health():
    ok = True
    try:
        await redis_manager.client.ping()
    except Exception:  # noqa: BLE001
        ok = False
    return {
        "ok": ok,
        "run_mode": settings.run_mode,
        "workers": settings.worker_names,
        "ws_clients": manager.count,
    }


# ---- Optionally serve the built frontend (single-service deployment) --------
_FRONTEND_DIST = os.getenv("FRONTEND_DIST", "/app/frontend_dist")
if os.path.isdir(_FRONTEND_DIST):
    app.mount(
        "/assets",
        StaticFiles(directory=os.path.join(_FRONTEND_DIST, "assets")),
        name="assets",
    )

    @app.get("/")
    async def _index():
        return FileResponse(os.path.join(_FRONTEND_DIST, "index.html"))

    @app.get("/{full_path:path}")
    async def _spa(full_path: str):
        # Let SPA client-side routing handle unknown non-API paths.
        candidate = os.path.join(_FRONTEND_DIST, full_path)
        if os.path.isfile(candidate):
            return FileResponse(candidate)
        return FileResponse(os.path.join(_FRONTEND_DIST, "index.html"))


