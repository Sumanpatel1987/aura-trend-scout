from typing import Literal
from pydantic import BaseModel

class ResearchQuery(BaseModel):
    query: str
    source_type: Literal["search_trends", "social", "marketplace"]
    rationale: str

class ResearchPlan(BaseModel):
    original_request: str
    queries: list[ResearchQuery]
