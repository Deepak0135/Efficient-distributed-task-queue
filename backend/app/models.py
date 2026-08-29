
"""Pydantic models and task domain types."""
from __future__ import annotations

import time
import uuid
from enum import Enum
from typing import Any, Optional

from pydantic import BaseModel, Field


def now_ms() -> int:
    return int(time.time() * 1000)


def new_id() -> str:
    return uuid.uuid4().hex


class TaskStatus(str, Enum):
    QUEUED = "queued"
    DELAYED = "delayed"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"
    DLQ = "dlq"


class TaskType(str, Enum):
    EMAIL = "email"
    IMAGE_RESIZE = "image_resize"
    REPORT = "report"
    WEBHOOK = "webhook"
    ETL = "etl"
    PAYMENT = "payment"


# ----------------------------- API request bodies ---------------------------


class EnqueueRequest(BaseModel):
    type: TaskType = TaskType.EMAIL
    priority: int = Field(default=3, ge=1, le=5, description="1=Critical .. 5=Low")
    payload: dict[str, Any] = Field(default_factory=dict)
    delay_sec: float = Field(default=0.0, ge=0, description="Delay before eligible")
    max_retries: Optional[int] = Field(default=None, ge=0, le=10)


class BurstRequest(BaseModel):
    count: int = Field(default=10, ge=1, le=1000)
    min_priority: int = Field(default=1, ge=1, le=5)
    max_priority: int = Field(default=5, ge=1, le=5)
    max_delay_sec: float = Field(default=0.0, ge=0)


# ------------------------------- Retry log ----------------------------------


class RetryLogEntry(BaseModel):
    attempt: int
    worker: str
    error: str
    trace: str
    at: int  # epoch ms


# ------------------------------- Task record --------------------------------


class Task(BaseModel):
    id: str = Field(default_factory=new_id)
    type: TaskType = TaskType.EMAIL
    priority: int = 3
    payload: dict[str, Any] = Field(default_factory=dict)
    status: TaskStatus = TaskStatus.QUEUED

    max_retries: int = 3
    attempts: int = 0

    created_at: int = Field(default_factory=now_ms)
    enqueued_at: int = Field(default_factory=now_ms)
    scheduled_at: int = Field(default_factory=now_ms)
    started_at: Optional[int] = None
    finished_at: Optional[int] = None

    worker: Optional[str] = None
    lease_expires_at: Optional[int] = None

    latency_ms: Optional[int] = None
    error: Optional[str] = None
    trace: Optional[str] = None
    retry_log: list[RetryLogEntry] = Field(default_factory=list)

    def priority_score(self) -> float:
        """Lower score is served first: primary by priority, then FIFO."""
        return float(self.priority) * 1e13 + float(self.enqueued_at)


