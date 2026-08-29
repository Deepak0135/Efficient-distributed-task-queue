

# DTQ // Distributed Task Queue Visualizer

A full-stack, real-time distributed task queue engine with a cyberpunk
observability dashboard. Tasks flow through a Redis-backed pipeline
(`queued → processing → completed`) with priority scheduling, delayed
execution, at-least-once delivery, retries with exponential backoff, a
dead-letter queue, and chaos-engineering hooks — all streamed live to the UI
over WebSockets.

```
┌────────────┐     REST / WS      ┌──────────────────────────┐
│  React UI  │  <──────────────>  │  FastAPI (API + Broadcast)│
└────────────┘                    └──────────┬───────────────┘
                                             │ Redis (Upstash)
                                  ┌──────────┴───────────────┐
                                  │  Worker Pool (A / B / C)  │
                                  │  Scheduler + Reaper loops │
                                  └──────────────────────────┘
```

## Stack

- **Backend:** Python · FastAPI · AsyncIO · `redis.asyncio`
- **Frontend:** React (Vite) · Tailwind CSS · Lucide Icons · Framer Motion
- **Realtime:** WebSocket live-stream (event relay + full snapshots every ~300ms)
- **Broker/State:** Redis — sorted sets (priority + delayed + processing leases),
  lists (completed + DLQ), hashes (task metadata + metrics), Pub/Sub (events)

## Redis data model

| Key | Type | Purpose |
| --- | --- | --- |
| `dtq:queue:priority` | ZSet | Ready tasks, score `priority*1e13 + fifo` |
| `dtq:queue:delayed` | ZSet | Scheduled / backing-off tasks, score = eligible epoch |
| `dtq:queue:processing` | ZSet | In-flight tasks, score = lease expiry (at-least-once) |
| `dtq:queue:completed` | List | Capped feed of completed task ids |
| `dtq:queue:dlq` | List | Dead-lettered task ids |
| `dtq:task:{id}` | Hash | Full task metadata (JSON) |
| `dtq:metrics` | Hash | Monotonic counters |
| `dtq:events` | Pub/Sub | Live event stream |

## Core mechanics

1. **Priority + delay** — priority 1 (Critical) → 5 (Low); `delay_sec` parks a
   task in the delayed ZSet until a scheduler promotes it.
2. **Concurrency + heartbeats** — 3 named workers pull concurrently, emit
   heartbeats, and simulate 500–2000ms of work.
3. **At-least-once + ACK** — tasks are leased into `processing`; if a worker
   dies (or is killed) the lease expires and a **reaper** requeues the task.
4. **Retry + DLQ** — failures retry up to `max_retries` (default 3) with
   exponential backoff + jitter, then land in the DLQ with the error trace.
5. **Chaos hooks** — inject a failure rate, kill/revive workers, replay the DLQ.

## API

| Method | Path | Description |
| --- | --- | --- |
| `POST` | `/api/tasks` | Enqueue one task `{ type, priority, payload, delay_sec }` |
| `POST` | `/api/tasks/burst` | Enqueue N randomized tasks for load testing |
| `GET`  | `/api/tasks/state` | Snapshot of queues + metrics |
| `GET`  | `/api/tasks/{id}` | Fetch a single task |
| `POST` | `/api/chaos/toggle-error-rate?rate=0.3` | Force random failures |
| `POST` | `/api/chaos/kill-worker?id=Worker-A` | Simulate worker crash |
| `POST` | `/api/chaos/revive-worker?id=Worker-A` | Bring a worker back |
| `POST` | `/api/dlq/replay` | Re-queue all dead-lettered tasks |
| `WS`   | `/ws/live-stream` | Real-time event + snapshot feed |

## Run locally

### Option A — Docker Compose (bundled Redis, one command)

```bash
docker compose up --build
# open http://localhost:8000
```

### Option B — run backend + frontend separately

```bash
# 1) Redis (or use your Upstash URL)
#    export REDIS_URL=rediss://default:...@...upstash.io:6379

# 2) Backend
cd backend
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
export REDIS_URL=redis://localhost:6379   # PowerShell: $env:REDIS_URL="redis://localhost:6379"
uvicorn app.main:app --reload --port 8000

# 3) Frontend (new terminal)
cd frontend
npm install
npm run dev            # http://localhost:5173 (proxies /api + /ws to :8000)
```

Split the workers into their own process with `python worker_main.py`
(set `RUN_MODE=api` on the web process).

## Deploy to Render (free tier)

1. Create an **Upstash Redis** database and copy its `rediss://` URL.
2. Push this repo to GitHub and create a **Blueprint** from `render.yaml`.
3. Set the `REDIS_URL` env var on the `dtq-app` service.
4. Deploy — the single Docker service serves the UI, REST + WebSocket API, and
   runs the worker pool in-process (`RUN_MODE=all`).

To scale workers independently, uncomment the `worker` block in `render.yaml`
and switch the web service to `RUN_MODE=api`.

## Environment variables

See [.env.example](.env.example) for the full list (worker names, execution
delays, retry policy, lease TTL, broadcast cadence, CORS).


