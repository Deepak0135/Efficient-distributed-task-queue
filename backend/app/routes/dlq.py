

"""Dead-letter queue endpoints."""
from __future__ import annotations

from fastapi import APIRouter

from ..queue_engine import engine

router = APIRouter(prefix="/api/dlq", tags=["dlq"])


@router.post("/replay")
async def replay_dlq():
    count = await engine.replay_dlq()
    return {"ok": True, "replayed": count}
