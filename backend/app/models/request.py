from enum import Enum
from pydantic import BaseModel, Field

class ResearchDepth(str, Enum):
    quick = "quick"
    standard = "standard"
    deep = "deep"

class ResearchRequest(BaseModel):
    exploration: str = Field(min_length=3, max_length=500)
    category: str | None = None
    target_market: str | None = None
    opportunity_count: int = Field(default=3, ge=1, le=10)
    research_depth: ResearchDepth = ResearchDepth.standard
