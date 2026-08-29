



"""Worker pool: concurrent async routines that process tasks.

Each worker:
  * emits heartbeats so the UI can show liveness,
  * respects chaos "kill" flags (simulated crash -> lease expires -> reaped),
  * simulates work with a configurable random delay,
  * injects failures according to the chaos error-rate,
  * ACKs success or triggers retry/DLQ on failure.
"""
from __future__ import annotations

import asyncio
import random
import traceback

from .config import settings
from .events import publish_event
from .models import Task
from .queue_engine import engine


class Worker:
    def __init__(self, name: str) -> None:
        self.name = name
        self._running = False

    async def _simulate_execution(self, task: Task) -> None:
        """Simulate work, honouring per-task chaos and injected error rate."""
        delay_ms = random.randint(settings.exec_delay_min_ms, settings.exec_delay_max_ms)

        # Heartbeat-friendly sleep: renew the lease partway through long tasks.
        elapsed = 0
        step = 250
        while elapsed < delay_ms:
            await asyncio.sleep(min(step, delay_ms - elapsed) / 1000)
            elapsed += step
            # If this worker was killed mid-flight, abandon the task so the
            # reaper can recover it (at-least-once delivery).
            if await engine.is_worker_killed(self.name):
                raise WorkerKilled(f"{self.name} crashed mid-task")
            if elapsed < delay_ms:
                await engine.renew_lease(task)

        # Chaos: injected random failure.
        error_rate = await engine.get_error_rate()
        # Payload can force a failure for deterministic demos.
        force_fail = bool(task.payload.get("force_fail"))
        if force_fail or (error_rate > 0 and random.random() < error_rate):
            raise SimulatedTaskError(
                f"Injected failure processing '{task.type.value}' task (rate={error_rate})"
            )

    async def run(self) -> None:
        self._running = True
        while self._running:
            try:
                # Simulated crash: killed workers stop pulling work entirely.
                if await engine.is_worker_killed(self.name):
                    await asyncio.sleep(settings.heartbeat_interval_ms / 1000)
                    continue

                await engine.heartbeat(self.name)

                task = await engine.claim(self.name)
                if task is None:
                    await asyncio.sleep(0.05)
                    continue

                try:
                    await self._simulate_execution(task)
                    await engine.complete(task)
                except WorkerKilled:
                    # Do not ACK; let the lease expire and the reaper requeue it.
                    await publish_event(
                        "worker.crashed", {"worker": self.name, "task": task.id}
                    )
                except Exception as exc:  # noqa: BLE001 - simulated task failure
                    await engine.fail(task, str(exc), traceback.format_exc())
            except asyncio.CancelledError:
                raise
            except Exception:  # noqa: BLE001 - keep the loop alive on Redis blips
                await asyncio.sleep(0.5)

    def stop(self) -> None:
        self._running = False


class SimulatedTaskError(Exception):
    """Raised to represent an injected/random task processing failure."""


class WorkerKilled(Exception):
    """Raised when a worker is killed by chaos while processing a task."""


class WorkerPool:
    """Owns the worker asyncio tasks plus the scheduler/reaper background loops."""

    def __init__(self) -> None:
        self.workers: list[Worker] = [Worker(n) for n in settings.worker_names]
        self._tasks: list[asyncio.Task] = []

    async def _scheduler_loop(self) -> None:
        while True:
            try:
                await engine.promote_delayed()
            except Exception:  # noqa: BLE001
                pass
            await asyncio.sleep(settings.scheduler_interval_ms / 1000)

    async def _reaper_loop(self) -> None:
        while True:
            try:
                await engine.reap_expired()
            except Exception:  # noqa: BLE001
                pass
            await asyncio.sleep(settings.reaper_interval_ms / 1000)

    async def _heartbeat_loop(self) -> None:
        while True:
            for worker in self.workers:
                if not await engine.is_worker_killed(worker.name):
                    await engine.heartbeat(worker.name)
            await asyncio.sleep(settings.heartbeat_interval_ms / 1000)

    def start(self) -> None:
        loop = asyncio.get_event_loop()
        for worker in self.workers:
            self._tasks.append(loop.create_task(worker.run()))
        self._tasks.append(loop.create_task(self._scheduler_loop()))
        self._tasks.append(loop.create_task(self._reaper_loop()))
        self._tasks.append(loop.create_task(self._heartbeat_loop()))

    async def stop(self) -> None:
        for worker in self.workers:
            worker.stop()
        for task in self._tasks:
            task.cancel()
        for task in self._tasks:
            try:
                await task
            except (asyncio.CancelledError, Exception):  # noqa: BLE001
                pass
        self._tasks.clear()


worker_pool = WorkerPool()
