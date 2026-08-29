
"""Headless worker entrypoint for running the pool as a separate process.

Usage:
    python -m backend.worker_main
or (from the backend/ dir):
    python worker_main.py

This runs only the worker pool + scheduler + reaper loops (no HTTP server),
which is what Render's background worker service uses.
"""
from __future__ import annotations

import asyncio
import signal

from app.redis_manager import redis_manager
from app.worker import worker_pool


async def main() -> None:
    await redis_manager.connect()
    worker_pool.start()

    stop = asyncio.Event()

    def _handle(*_: object) -> None:
        stop.set()

    loop = asyncio.get_event_loop()
    for sig in (signal.SIGINT, signal.SIGTERM):
        try:
            loop.add_signal_handler(sig, _handle)
        except NotImplementedError:
            # Signal handlers are unavailable on Windows event loops.
            pass

    print("[worker] pool started; waiting for tasks...", flush=True)
    await stop.wait()

    print("[worker] shutting down...", flush=True)
    await worker_pool.stop()
    await redis_manager.close()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        pass

