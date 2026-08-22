from pydantic import BaseModel, Field
from .signal import SignalAttributes

class TrendCandidate(BaseModel):
    id: str
    name: str
    signal_ids: list[str]
    recurring_attributes: SignalAttributes
    source_types: list[str]
    signal_count: int
    source_count: int
    cluster_coherence: float = Field(ge=0, le=1)
    corroborated: bool = False
