
"""Application configuration loaded from environment variables."""
from __future__ import annotations

import os
from functools import lru_cache


class Settings:
    """Runtime settings for the task queue engine.

    Values are read from environment variables so the same image can run as
    the API, a worker, or both (Render free tier friendly).
    """

    def __init__(self) -> None:
        # Redis connection (Upstash: rediss://default:...@...upstash.io:6379)
        self.redis_url: str = os.getenv("REDIS_URL", "redis://localhost:6379")

        # RUN_MODE controls which subsystems boot inside this process.
        #   all    -> API + worker pool + schedulers (single container)
        #   api    -> HTTP/WS API + broadcaster only
        #   worker -> worker pool + schedulers only (no HTTP server)
        self.run_mode: str = os.getenv("RUN_MODE", "all").lower()

        # Worker pool configuration.
        self.worker_names: list[str] = [
            name.strip()
            for name in os.getenv("WORKER_NAMES", "Worker-A,Worker-B,Worker-C").split(",")
            if name.strip()
        ]

        # Simulated execution delay bounds (milliseconds).
        self.exec_delay_min_ms: int = int(os.getenv("EXEC_DELAY_MIN_MS", "500"))
        self.exec_delay_max_ms: int = int(os.getenv("EXEC_DELAY_MAX_MS", "2000"))

        # Retry / DLQ policy.
        self.default_max_retries: int = int(os.getenv("DEFAULT_MAX_RETRIES", "3"))
        self.backoff_base_ms: int = int(os.getenv("BACKOFF_BASE_MS", "500"))
        self.backoff_max_ms: int = int(os.getenv("BACKOFF_MAX_MS", "30000"))

        # At-least-once delivery: how long a task may stay in-flight before the
        # reaper assumes the worker died and re-queues it (milliseconds).
        self.lease_ttl_ms: int = int(os.getenv("LEASE_TTL_MS", "15000"))

        # Heartbeat + reaper cadence.
        self.heartbeat_interval_ms: int = int(os.getenv("HEARTBEAT_INTERVAL_MS", "2000"))
        self.reaper_interval_ms: int = int(os.getenv("REAPER_INTERVAL_MS", "1000"))
        self.scheduler_interval_ms: int = int(os.getenv("SCHEDULER_INTERVAL_MS", "250"))

        # Live snapshot broadcast cadence (spec: 200ms - 500ms).
        self.broadcast_interval_ms: int = int(os.getenv("BROADCAST_INTERVAL_MS", "300"))

        # Number of items to retain in the completed feed.
        self.completed_cap: int = int(os.getenv("COMPLETED_CAP", "200"))

        # CORS origins for the frontend (comma separated, "*" allowed).
        self.cors_origins: list[str] = [
            origin.strip()
            for origin in os.getenv("CORS_ORIGINS", "*").split(",")
            if origin.strip()
        ]

    @property
    def worker_heartbeat_ttl_ms(self) -> int:
        """A worker is considered alive if its heartbeat is newer than this."""
        return self.heartbeat_interval_ms * 3


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()


