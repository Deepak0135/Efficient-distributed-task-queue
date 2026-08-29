

"""Central definitions of Redis keys and pub/sub channels."""
from __future__ import annotations

# Sorted set: score = priority * 1e13 + enqueue_epoch_ms (lower = served first).
QUEUE_PRIORITY = "dtq:queue:priority"

# Sorted set: score = scheduled execution epoch (ms). Scheduler promotes due jobs.
QUEUE_DELAYED = "dtq:queue:delayed"

# Sorted set: score = lease expiry epoch (ms). Used for at-least-once recovery.
QUEUE_PROCESSING = "dtq:queue:processing"

# List (LPUSH newest first) of recently completed task ids, capped.
QUEUE_COMPLETED = "dtq:queue:completed"

# List (LPUSH newest first) of dead-lettered task ids.
QUEUE_DLQ = "dtq:queue:dlq"

# Hash per task: dtq:task:{id}
TASK_PREFIX = "dtq:task:"

# Hash of worker_name -> last heartbeat epoch ms.
WORKER_HEARTBEATS = "dtq:workers:heartbeats"

# Set of worker names that have been "killed" via chaos.
WORKER_KILLED = "dtq:workers:killed"

# Hash of global runtime config (e.g. chaos error rate).
RUNTIME_CONFIG = "dtq:config"

# Hash of monotonically increasing counters (processed, failed, retried...).
METRICS = "dtq:metrics"

# Sorted set: score = epoch ms, member = "epoch:seq" — used for tasks/sec rate.
THROUGHPUT_LOG = "dtq:metrics:throughput"

# Pub/Sub channel carrying JSON events for the live stream.
EVENTS_CHANNEL = "dtq:events"


def task_key(task_id: str) -> str:
    return f"{TASK_PREFIX}{task_id}"


