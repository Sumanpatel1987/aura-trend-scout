from typing import Any, TypedDict
from ..models import NormalizedSignal, Opportunity, RawSignal, ResearchPlan, ResearchRequest, ScoreBreakdown, TrendCandidate

class ResearchState(TypedDict, total=False):
    run_id: str
    request: ResearchRequest
    research_plan: ResearchPlan | None
    raw_signals: list[RawSignal]
    normalized_signals: list[NormalizedSignal]
    trend_candidates: list[TrendCandidate]
    opportunities: list[Opportunity]
    source_errors: list[dict[str, Any]]
    usage: dict[str, Any]
    status: str
    _scores: dict[str, ScoreBreakdown]
