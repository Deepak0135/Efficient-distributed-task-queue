
"""Chaos engineering endpoints: error injection and worker kills."""
from __future__ import annotations

from fastapi import APIRouter, Query

from ..queue_engine import engine

router = APIRouter(prefix="/api/chaos", tags=["chaos"])


@router.post("/toggle-error-rate")
async def toggle_error_rate(rate: float = Query(0.0, ge=0.0, le=1.0)):
    applied = await engine.set_error_rate(rate)
    return {"ok": True, "error_rate": applied}


@router.post("/kill-worker")
async def kill_worker(id: str = Query(..., description="Worker name, e.g. Worker-A")):
    await engine.kill_worker(id)
    return {"ok": True, "killed": id}


@router.post("/revive-worker")
async def revive_worker(id: str = Query(..., description="Worker name to revive")):
    await engine.revive_worker(id)
    return {"ok": True, "revived": id}


@router.get("/status")
async def chaos_status():
    return {
        "error_rate": await engine.get_error_rate(),
        "killed_workers": await engine.killed_workers(),
        "workers": await engine.worker_status(),
    }

