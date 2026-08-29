
"""WebSocket live-stream endpoint."""
from __future__ import annotations

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from ..broadcaster import manager
from ..queue_engine import engine

router = APIRouter(tags=["ws"])


@router.websocket("/ws/live-stream")
async def live_stream(ws: WebSocket):
    await manager.connect(ws)
    try:
        # Send an immediate snapshot so the client renders without waiting.
        await ws.send_json({"kind": "snapshot", "data": await engine.snapshot()})
        while True:
            # We don't require inbound messages, but keep the socket drained so
            # pings/pongs and client keepalives are handled.
            await ws.receive_text()
    except WebSocketDisconnect:
        await manager.disconnect(ws)
    except Exception:  # noqa: BLE001
        await manager.disconnect(ws)


