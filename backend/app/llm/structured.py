from pydantic import BaseModel
from ..models import CreativeDirection, NormalizedSignal, SignalAttributes

class SignalExtractionBatch(BaseModel): items: list[NormalizedSignal]
class TrendInterpretationOutput(BaseModel): name: str; recurring_attributes: SignalAttributes; pattern_description: str
class OpportunityExplanationOutput(BaseModel): what_is_happening: str; why_interesting: str; commercial_reasoning: str; what_to_explore_next: str
class CreativeDirectionBatch(BaseModel): directions: list[CreativeDirection]
