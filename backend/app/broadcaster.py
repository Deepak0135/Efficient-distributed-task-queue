
"""WebSocket connection management and the live broadcast pipeline.

The broadcaster does two things:
  1. Subscribes to the Redis pub/sub events channel and relays each event to
     every connected WebSocket client (works across processes).
  2. Emits a full state snapshot on a fixed cadence (200-500ms) so late joiners
     and passive clients always converge to the true cluster state.
"""
from __future__ import annotations

import asyncio
import json
from typing import Any

from fastapi import WebSocket

from .config import settings
from .keys import EVENTS_CHANNEL
from .queue_engine import engine
from .redis_manager import redis_manager


class ConnectionManager:
    def __init__(self) -> None:
        self.active: set[WebSocket] = set()
        self._lock = asyncio.Lock()

    async def connect(self, ws: WebSocket) -> None:
        await ws.accept()
        async with self._lock:
            self.active.add(ws)

    async def disconnect(self, ws: WebSocket) -> None:
        async with self._lock:
            self.active.discard(ws)

    async def broadcast(self, message: dict[str, Any]) -> None:
        if not self.active:
            return
        data = json.dumps(message, default=str)
        stale: list[WebSocket] = []
        for ws in list(self.active):
            try:
                await ws.send_text(data)
            except Exception:  # noqa: BLE001 - client vanished
                stale.append(ws)
        if stale:
            async with self._lock:
                for ws in stale:
                    self.active.discard(ws)

    @property
    def count(self) -> int:
        return len(self.active)


manager = ConnectionManager()


class Broadcaster:
    def __init__(self) -> None:
        self._tasks: list[asyncio.Task] = []

    async def _relay_events(self) -> None:
        """Forward Redis pub/sub events to all WebSocket clients."""
        while True:
            try:
                pubsub = await redis_manager.pubsub()
                await pubsub.subscribe(EVENTS_CHANNEL)
                async for message in pubsub.listen():
                    if message.get("type") != "message":
                        continue
                    try:
                        payload = json.loads(message["data"])
                    except (ValueError, TypeError):
                        continue
                    await manager.broadcast({"kind": "event", **payload})
            except asyncio.CancelledError:
                raise
            except Exception:  # noqa: BLE001 - reconnect on Redis hiccup
                await asyncio.sleep(1)

    async def _snapshot_loop(self) -> None:
        """Push a full state snapshot on a fixed cadence."""
        while True:
            try:
                if manager.count > 0:
                    snapshot = await engine.snapshot()
                    await manager.broadcast({"kind": "snapshot", "data": snapshot})
            except asyncio.CancelledError:
                raise
            except Exception:  # noqa: BLE001
                pass
            await asyncio.sleep(settings.broadcast_interval_ms / 1000)

    def start(self) -> None:
        loop = asyncio.get_event_loop()
        self._tasks.append(loop.create_task(self._relay_events()))
        self._tasks.append(loop.create_task(self._snapshot_loop()))

    async def stop(self) -> None:
        for task in self._tasks:
            task.cancel()
        for task in self._tasks:
            try:
                await task
            except (asyncio.CancelledError, Exception):  # noqa: BLE001
                pass
        self._tasks.clear()


broadcaster = Broadcaster()
