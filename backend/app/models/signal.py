from datetime import datetime
from typing import Any, Literal
from pydantic import BaseModel, Field, HttpUrl

class SignalAttributes(BaseModel):
    subjects: list[str] = Field(default_factory=list)
    themes: list[str] = Field(default_factory=list)
    styles: list[str] = Field(default_factory=list)
    colors: list[str] = Field(default_factory=list)
    composition: list[str] = Field(default_factory=list)
    contexts: list[str] = Field(default_factory=list)
    concepts: list[str] = Field(default_factory=list)

class RawSignal(BaseModel):
    id: str
    source_type: Literal["search_trends", "social", "marketplace", "public_web"]
    source_name: str
    source_item_id: str | None = None
    query: str
    title: str | None = None
    description: str | None = None
    url: HttpUrl
    thumbnail_url: HttpUrl | None = None
    published_at: datetime | None = None
    fetched_at: datetime
    raw_metrics: dict[str, Any] = Field(default_factory=dict)
    raw_payload: dict[str, Any] | None = None

class NormalizedSignal(BaseModel):
    signal_id: str
    attributes: SignalAttributes
    canonical_text: str
    evidence_summary: str
    extraction_confidence: float | None = Field(default=None, ge=0, le=1)
