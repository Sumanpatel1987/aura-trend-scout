from datetime import datetime
from enum import Enum
from typing import Any
from pydantic import BaseModel, Field
from .opportunity import Opportunity
from .query import ResearchPlan

class RunStatus(str, Enum):
    pending = "pending"
    running = "running"
    completed = "completed"
    partial = "partial"
    failed = "failed"

class ResearchEvent(BaseModel):
    seq: int
    run_id: str
    event: str
    message: str
    data: dict[str, Any] = Field(default_factory=dict)
    timestamp: datetime

class ResearchRunResult(BaseModel):
    run_id: str
    status: RunStatus
    stage: str
    plan: ResearchPlan | None = None
    opportunities: list[Opportunity] = Field(default_factory=list)
    source_errors: list[dict[str, Any]] = Field(default_factory=list)
    usage: dict[str, Any] = Field(default_factory=dict)
    summary: dict[str, Any] = Field(default_factory=dict)
