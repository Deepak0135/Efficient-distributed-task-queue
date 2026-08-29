
"""Task enqueue, burst, and state endpoints."""
from __future__ import annotations

import random

from fastapi import APIRouter, HTTPException

from ..models import (
    BurstRequest,
    EnqueueRequest,
    Task,
    TaskType,
    now_ms,
)
from ..config import settings
from ..queue_engine import engine

router = APIRouter(prefix="/api", tags=["tasks"])


def _build_task(req: EnqueueRequest) -> Task:
    now = now_ms()
    scheduled = now + int(req.delay_sec * 1000)
    return Task(
        type=req.type,
        priority=req.priority,
        payload=req.payload,
        max_retries=req.max_retries if req.max_retries is not None else settings.default_max_retries,
        created_at=now,
        scheduled_at=scheduled,
    )


@router.post("/tasks")
async def create_task(req: EnqueueRequest):
    task = await engine.enqueue(_build_task(req))
    return {"ok": True, "task": task.model_dump()}


@router.post("/tasks/burst")
async def burst_tasks(req: BurstRequest):
    if req.min_priority > req.max_priority:
        raise HTTPException(status_code=400, detail="min_priority > max_priority")

    types = list(TaskType)
    created: list[str] = []
    for _ in range(req.count):
        delay = random.uniform(0, req.max_delay_sec) if req.max_delay_sec > 0 else 0.0
        task = _build_task(
            EnqueueRequest(
                type=random.choice(types),
                priority=random.randint(req.min_priority, req.max_priority),
                payload={"n": random.randint(1, 9999)},
                delay_sec=delay,
            )
        )
        await engine.enqueue(task)
        created.append(task.id)
    return {"ok": True, "count": len(created), "ids": created}


@router.get("/tasks/state")
async def tasks_state(limit: int = 60):
    limit = max(1, min(200, limit))
    return await engine.snapshot(limit=limit)


@router.get("/tasks/{task_id}")
async def get_task(task_id: str):
    task = await engine.get_task(task_id)
    if task is None:
        raise HTTPException(status_code=404, detail="task not found")
    return task.model_dump()
