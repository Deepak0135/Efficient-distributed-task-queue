


"""Async Redis connection manager."""
from __future__ import annotations

from typing import Optional

import redis.asyncio as redis

from .config import settings


class RedisManager:
    """Owns a single shared async Redis client / connection pool."""

    def __init__(self) -> None:
        self._client: Optional[redis.Redis] = None

    async def connect(self) -> redis.Redis:
        if self._client is None:
            self._client = redis.from_url(
                settings.redis_url,
                encoding="utf-8",
                decode_responses=True,
                health_check_interval=30,
                socket_keepalive=True,
                retry_on_timeout=True,
            )
            # Fail fast if the connection string is wrong.
            await self._client.ping()
        return self._client

    @property
    def client(self) -> redis.Redis:
        if self._client is None:
            raise RuntimeError("Redis client not initialised. Call connect() first.")
        return self._client

    async def pubsub(self) -> redis.client.PubSub:
        client = await self.connect()
        return client.pubsub()

    async def close(self) -> None:
        if self._client is not None:
            await self._client.aclose()
            self._client = None


redis_manager = RedisManager()


