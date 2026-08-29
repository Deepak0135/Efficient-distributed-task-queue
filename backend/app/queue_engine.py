
"""Redis-backed distributed task queue engine.

Redis data structures
---------------------
* Sorted set  ``queue:priority``   -> ready tasks, score = priority*1e13 + fifo
* Sorted set  ``queue:delayed``    -> scheduled tasks, score = eligible epoch ms
* Sorted set  ``queue:processing`` -> in-flight tasks, score = lease expiry ms
* List        ``queue:completed``  -> capped feed of completed task ids
* List        ``queue:dlq``        -> dead-lettered task ids
* Hash        ``task:{id}``        -> full task metadata (JSON blob)
* Hash        ``metrics``          -> monotonic counters
* Sorted set  ``metrics:throughput`` -> completion timestamps for tasks/sec
"""
from __future__ import annotations

import json
import random
from typing import Any, Optional

from . import keys
from .config import settings
from .events import publish_event
from .models import RetryLogEntry, Task, TaskStatus, new_id, now_ms
from .redis_manager import redis_manager


class QueueEngine:
    """Stateless helper around Redis implementing the queue semantics."""

    # --------------------------- serialization ---------------------------

    @staticmethod
    def _dump(task: Task) -> str:
        return task.model_dump_json()

    @staticmethod
    def _load(blob: str) -> Task:
        return Task.model_validate_json(blob)

    async def _save(self, task: Task) -> None:
        client = redis_manager.client
        await client.hset(
            keys.task_key(task.id),
            mapping={
                "json": self._dump(task),
                "status": task.status.value,
                "priority": str(task.priority),
                "worker": task.worker or "",
            },
        )

    async def get_task(self, task_id: str) -> Optional[Task]:
        client = redis_manager.client
        blob = await client.hget(keys.task_key(task_id), "json")
        if not blob:
            return None
        return self._load(blob)

    async def get_tasks(self, task_ids: list[str]) -> list[Task]:
        if not task_ids:
            return []
        client = redis_manager.client
        pipe = client.pipeline()
        for tid in task_ids:
            pipe.hget(keys.task_key(tid), "json")
        blobs = await pipe.execute()
        return [self._load(b) for b in blobs if b]

    # ------------------------------ enqueue ------------------------------

    async def enqueue(self, task: Task) -> Task:
        client = redis_manager.client
        task.enqueued_at = now_ms()

        if task.scheduled_at > task.enqueued_at:
            # Delayed job -> parked in the delayed sorted set.
            task.status = TaskStatus.DELAYED
            await self._save(task)
            await client.zadd(keys.QUEUE_DELAYED, {task.id: float(task.scheduled_at)})
            await client.hincrby(keys.METRICS, "enqueued", 1)
            await publish_event("task.enqueued", {"id": task.id, "status": task.status.value})
            return task

        task.status = TaskStatus.QUEUED
        await self._save(task)
        await client.zadd(keys.QUEUE_PRIORITY, {task.id: task.priority_score()})
        await client.hincrby(keys.METRICS, "enqueued", 1)
        await publish_event("task.enqueued", {"id": task.id, "status": task.status.value})
        return task

    # --------------------------- scheduler -------------------------------

    async def promote_delayed(self) -> int:
        """Move any due delayed jobs into the priority queue. Returns count."""
        client = redis_manager.client
        now = now_ms()
        due = await client.zrangebyscore(keys.QUEUE_DELAYED, 0, now)
        promoted = 0
        for task_id in due:
            # ZREM acts as a lock: only the process that removes it owns it.
            if await client.zrem(keys.QUEUE_DELAYED, task_id) != 1:
                continue
            task = await self.get_task(task_id)
            if task is None:
                continue
            task.status = TaskStatus.QUEUED
            task.enqueued_at = now_ms()
            await self._save(task)
            await client.zadd(keys.QUEUE_PRIORITY, {task.id: task.priority_score()})
            await publish_event("task.promoted", {"id": task.id})
            promoted += 1
        return promoted

    # ----------------------------- claiming ------------------------------

    async def claim(self, worker: str) -> Optional[Task]:
        """Atomically pop the highest-priority ready task and lease it."""
        client = redis_manager.client
        popped = await client.zpopmin(keys.QUEUE_PRIORITY, 1)
        if not popped:
            return None
        task_id, _score = popped[0]
        task = await self.get_task(task_id)
        if task is None:
            return None

        now = now_ms()
        task.status = TaskStatus.PROCESSING
        task.worker = worker
        task.started_at = now
        task.lease_expires_at = now + settings.lease_ttl_ms
        await self._save(task)
        await client.zadd(
            keys.QUEUE_PROCESSING, {task.id: float(task.lease_expires_at)}
        )
        await publish_event(
            "task.processing", {"id": task.id, "worker": worker, "priority": task.priority}
        )
        return task

    async def renew_lease(self, task: Task) -> None:
        """Heartbeat: extend the lease so a healthy long task is not reaped."""
        client = redis_manager.client
        task.lease_expires_at = now_ms() + settings.lease_ttl_ms
        await client.zadd(
            keys.QUEUE_PROCESSING, {task.id: float(task.lease_expires_at)}
        )

    # ------------------------------- ack ---------------------------------

    async def complete(self, task: Task) -> None:
        client = redis_manager.client
        now = now_ms()
        task.status = TaskStatus.COMPLETED
        task.finished_at = now
        if task.started_at:
            task.latency_ms = now - task.started_at
        task.lease_expires_at = None
        await self._save(task)

        pipe = client.pipeline()
        pipe.zrem(keys.QUEUE_PROCESSING, task.id)
        pipe.lpush(keys.QUEUE_COMPLETED, task.id)
        pipe.ltrim(keys.QUEUE_COMPLETED, 0, settings.completed_cap - 1)
        pipe.hincrby(keys.METRICS, "completed", 1)
        pipe.zadd(keys.THROUGHPUT_LOG, {f"{now}:{new_id()}": float(now)})
        await pipe.execute()
        await publish_event(
            "task.completed",
            {"id": task.id, "worker": task.worker, "latency_ms": task.latency_ms},
        )

    # ------------------------------ failure ------------------------------

    async def fail(self, task: Task, error: str, trace: str) -> None:
        """Handle a failed attempt: retry with backoff or dead-letter it."""
        client = redis_manager.client
        now = now_ms()
        task.attempts += 1
        task.error = error
        task.trace = trace
        task.retry_log.append(
            RetryLogEntry(
                attempt=task.attempts,
                worker=task.worker or "unknown",
                error=error,
                trace=trace,
                at=now,
            )
        )

        await client.zrem(keys.QUEUE_PROCESSING, task.id)
        await client.hincrby(keys.METRICS, "failed", 1)

        if task.attempts <= task.max_retries:
            # Exponential backoff with jitter.
            backoff = min(
                settings.backoff_base_ms * (2 ** (task.attempts - 1)),
                settings.backoff_max_ms,
            )
            jitter = random.uniform(0, backoff * 0.25)
            task.scheduled_at = now + int(backoff + jitter)
            task.status = TaskStatus.DELAYED
            task.worker = None
            task.lease_expires_at = None
            await self._save(task)
            await client.zadd(keys.QUEUE_DELAYED, {task.id: float(task.scheduled_at)})
            await client.hincrby(keys.METRICS, "retried", 1)
            await publish_event(
                "task.retry",
                {"id": task.id, "attempt": task.attempts, "backoff_ms": int(backoff), "error": error},
            )
        else:
            task.status = TaskStatus.DLQ
            task.finished_at = now
            task.worker = None
            task.lease_expires_at = None
            await self._save(task)
            await client.lpush(keys.QUEUE_DLQ, task.id)
            await client.hincrby(keys.METRICS, "dead_lettered", 1)
            await publish_event(
                "task.dlq", {"id": task.id, "error": error, "attempts": task.attempts}
            )

    # ------------------------------ reaper -------------------------------

    async def reap_expired(self) -> int:
        """Requeue tasks whose lease expired (worker died / never ACKed)."""
        client = redis_manager.client
        now = now_ms()
        expired = await client.zrangebyscore(keys.QUEUE_PROCESSING, 0, now)
        recovered = 0
        for task_id in expired:
            if await client.zrem(keys.QUEUE_PROCESSING, task_id) != 1:
                continue  # another process already reaped it
            task = await self.get_task(task_id)
            if task is None:
                continue
            task.status = TaskStatus.QUEUED
            task.enqueued_at = now_ms()
            prev_worker = task.worker
            task.worker = None
            task.lease_expires_at = None
            await self._save(task)
            await client.zadd(keys.QUEUE_PRIORITY, {task.id: task.priority_score()})
            await client.hincrby(keys.METRICS, "recovered", 1)
            await publish_event(
                "task.recovered", {"id": task.id, "lost_worker": prev_worker}
            )
            recovered += 1
        return recovered

    # ------------------------------- DLQ ---------------------------------

    async def replay_dlq(self) -> int:
        """Re-queue every dead-lettered task with a fresh retry budget."""
        client = redis_manager.client
        count = 0
        while True:
            task_id = await client.rpop(keys.QUEUE_DLQ)
            if not task_id:
                break
            task = await self.get_task(task_id)
            if task is None:
                continue
            task.status = TaskStatus.QUEUED
            task.attempts = 0
            task.error = None
            task.trace = None
            task.worker = None
            task.finished_at = None
            task.lease_expires_at = None
            task.enqueued_at = now_ms()
            await self._save(task)
            await client.zadd(keys.QUEUE_PRIORITY, {task.id: task.priority_score()})
            count += 1
        if count:
            await publish_event("dlq.replayed", {"count": count})
        return count

    # ------------------------------ chaos --------------------------------

    async def set_error_rate(self, rate: float) -> float:
        rate = max(0.0, min(1.0, rate))
        client = redis_manager.client
        await client.hset(keys.RUNTIME_CONFIG, "error_rate", str(rate))
        await publish_event("chaos.error_rate", {"rate": rate})
        return rate

    async def get_error_rate(self) -> float:
        client = redis_manager.client
        raw = await client.hget(keys.RUNTIME_CONFIG, "error_rate")
        try:
            return float(raw) if raw is not None else 0.0
        except ValueError:
            return 0.0

    async def kill_worker(self, worker_id: str) -> None:
        client = redis_manager.client
        await client.sadd(keys.WORKER_KILLED, worker_id)
        await publish_event("chaos.worker_killed", {"worker": worker_id})

    async def revive_worker(self, worker_id: str) -> None:
        client = redis_manager.client
        await client.srem(keys.WORKER_KILLED, worker_id)
        await publish_event("chaos.worker_revived", {"worker": worker_id})

    async def is_worker_killed(self, worker_id: str) -> bool:
        client = redis_manager.client
        return bool(await client.sismember(keys.WORKER_KILLED, worker_id))

    async def killed_workers(self) -> list[str]:
        client = redis_manager.client
        return sorted(await client.smembers(keys.WORKER_KILLED))

    # --------------------------- heartbeats ------------------------------

    async def heartbeat(self, worker_id: str) -> None:
        client = redis_manager.client
        await client.hset(keys.WORKER_HEARTBEATS, worker_id, str(now_ms()))

    async def worker_status(self) -> list[dict[str, Any]]:
        client = redis_manager.client
        beats, killed = await client.hgetall(keys.WORKER_HEARTBEATS), await self.killed_workers()
        now = now_ms()
        result = []
        names = set(settings.worker_names) | set(beats.keys()) | set(killed)
        for name in sorted(names):
            last = int(beats.get(name, 0))
            alive = (now - last) <= settings.worker_heartbeat_ttl_ms if last else False
            is_killed = name in killed
            result.append(
                {
                    "name": name,
                    "alive": alive and not is_killed,
                    "killed": is_killed,
                    "last_heartbeat": last,
                }
            )
        return result

    # ---------------------------- throughput -----------------------------

    async def tasks_per_sec(self) -> float:
        client = redis_manager.client
        now = now_ms()
        await client.zremrangebyscore(keys.THROUGHPUT_LOG, 0, now - 5000)
        count = await client.zcount(keys.THROUGHPUT_LOG, now - 1000, now)
        return float(count)

    # ---------------------------- snapshot -------------------------------

    async def snapshot(self, limit: int = 60) -> dict[str, Any]:
        client = redis_manager.client

        queued_ids = await client.zrange(keys.QUEUE_PRIORITY, 0, limit - 1)
        delayed_ids = await client.zrange(keys.QUEUE_DELAYED, 0, limit - 1)
        processing_ids = await client.zrange(keys.QUEUE_PROCESSING, 0, limit - 1)
        completed_ids = await client.lrange(keys.QUEUE_COMPLETED, 0, limit - 1)
        dlq_ids = await client.lrange(keys.QUEUE_DLQ, 0, limit - 1)

        (
            queued,
            delayed,
            processing,
            completed,
            dlq,
        ) = (
            await self.get_tasks(queued_ids),
            await self.get_tasks(delayed_ids),
            await self.get_tasks(processing_ids),
            await self.get_tasks(completed_ids),
            await self.get_tasks(dlq_ids),
        )

        counts = {
            "queued": await client.zcard(keys.QUEUE_PRIORITY),
            "delayed": await client.zcard(keys.QUEUE_DELAYED),
            "processing": await client.zcard(keys.QUEUE_PROCESSING),
            "completed": await client.llen(keys.QUEUE_COMPLETED),
            "dlq": await client.llen(keys.QUEUE_DLQ),
        }

        metrics_raw = await client.hgetall(keys.METRICS)
        metrics = {k: int(v) for k, v in metrics_raw.items()}
        total_processed = metrics.get("completed", 0)
        total_failed = metrics.get("failed", 0)
        error_pct = (
            round(100.0 * total_failed / (total_processed + total_failed), 1)
            if (total_processed + total_failed) > 0
            else 0.0
        )

        workers = await self.worker_status()
        active_workers = sum(1 for w in workers if w["alive"])

        return {
            "counts": counts,
            "columns": {
                "queued": [t.model_dump() for t in queued],
                "delayed": [t.model_dump() for t in delayed],
                "processing": [t.model_dump() for t in processing],
                "completed": [t.model_dump() for t in completed],
                "dlq": [t.model_dump() for t in dlq],
            },
            "metrics": {
                **metrics,
                "tasks_per_sec": await self.tasks_per_sec(),
                "error_rate_pct": error_pct,
                "error_rate_injected": await self.get_error_rate(),
                "active_workers": active_workers,
                "total_processed": total_processed,
            },
            "workers": workers,
            "ts": now_ms(),
        }


engine = QueueEngine()

