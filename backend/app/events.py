
"""Event publishing helpers backed by Redis Pub/Sub.

Workers (which may live in a separate process) publish domain events here; the
API process subscribes to the same channel and fans them out to WebSocket
clients. This keeps the design correct whether we run everything in one
container or split web/worker on Render.
"""
from __future__ import annotations

import json
from typing import Any

from .keys import EVENTS_CHANNEL
from .models import now_ms
from .redis_manager import redis_manager


async def publish_event(event_type: str, data: dict[str, Any] | None = None) -> None:
    payload = {"event": event_type, "ts": now_ms(), "data": data or {}}
    try:
        client = await redis_manager.connect()
        await client.publish(EVENTS_CHANNEL, json.dumps(payload, default=str))
    except Exception:
        # Never let telemetry break task processing.
        pass

