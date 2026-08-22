from typing import Any
from pydantic import BaseModel, Field, HttpUrl
from .signal import SignalAttributes

class ScoreBreakdown(BaseModel):
    trend_strength: float = Field(ge=0, le=10)
    cross_source_support: float = Field(ge=0, le=10)
    commercial_potential: float = Field(ge=0, le=10)
    originality_potential: float = Field(ge=0, le=10)
    overall_opportunity: float = Field(ge=0, le=10)
    confidence: float = Field(ge=0, le=1)

class EvidenceReference(BaseModel):
    signal_id: str
    source_name: str
    source_type: str
    url: HttpUrl
    title: str | None = None
    contribution: str
    fetched_at: str | None = None
    metrics: dict[str, Any] = Field(default_factory=dict)
    attributes: SignalAttributes | None = None

class CreativeDirection(BaseModel):
    title: str
    concept: str
    differentiation: str

class Opportunity(BaseModel):
    id: str
    trend_id: str
    title: str
    what_is_happening: str
    why_interesting: str
    commercial_reasoning: str
    what_to_explore_next: str
    recurring_attributes: SignalAttributes
    scores: ScoreBreakdown
    evidence: list[EvidenceReference]
    creative_directions: list[CreativeDirection]
