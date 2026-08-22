import json
import numpy as np
import pytest
from datetime import datetime,timezone
from app.config import Settings
from app.graph.research_graph import DirectionBatch,Explanation,ExtractionBatch,ResearchGraph,TrendInterpretation
from app.models import CreativeDirection,NormalizedSignal,RawSignal,ResearchPlan,ResearchQuery,ResearchRequest,SignalAttributes
class FakeRepo:
    async def update(self,*a,**k): pass
    async def finalize(self,state,result): self.result=result
    async def trend_history(self): return []
class FakeAdapter:
    def __init__(self,name,source_type): self.name,self.source_type=name,source_type
    async def search(self,queries,**kwargs): return [RawSignal(id=f"{self.name}{i}",source_type=self.source_type,source_name=self.name,query="cat",title="vintage cat lifestyle poster",url=f"https://x.test/{self.name}/{i}",fetched_at=datetime.now(timezone.utc),raw_metrics={"value":70}) for i in range(3)]
class FakeEmbeddings:
    def embed(self,texts): return np.tile(np.array([[1.,0.]]),(len(texts),1))
class FakeLLM:
    async def structured(self,system,user,kind):
        if kind is ResearchPlan:return ResearchPlan(original_request="cat",queries=[ResearchQuery(query="cat",source_type=x,rationale="test") for x in ("search_trends","social","marketplace")]),{}
        if kind is ExtractionBatch:
            return ExtractionBatch(items=[NormalizedSignal(signal_id=x["signal_id"],attributes=SignalAttributes(subjects=["cat"],styles=["vintage"],themes=["lifestyle"]),canonical_text="cat vintage lifestyle",evidence_summary="supported",extraction_confidence=1) for x in json.loads(user)]),{}
        if kind is TrendInterpretation:return TrendInterpretation(name="Vintage Lifestyle Cats",recurring_attributes=SignalAttributes(subjects=["cat"],styles=["vintage"],themes=["lifestyle"]),pattern_description="A recurring vintage cat lifestyle pattern."),{}
        if kind is Explanation:return Explanation(what_is_happening="Pattern recurs.",why_interesting="It crosses sources.",commercial_reasoning="Marketplace presence is visible.",what_to_explore_next="Test new contexts."),{}
        return DirectionBatch(directions=[CreativeDirection(title=f"Direction {i}",concept="A distinct narrative treatment.",differentiation="Changes setting and composition.") for i in range(3)]),{}
@pytest.mark.asyncio
async def test_graph_end_to_end():
    repo=FakeRepo(); graph=ResearchGraph(Settings(),repo,llm=FakeLLM(),adapters=[FakeAdapter("google_trends","search_trends"),FakeAdapter("youtube","social"),FakeAdapter("google_shopping","marketplace")],embeddings=FakeEmbeddings())
    await graph.run("run_test",ResearchRequest(exploration="cat artwork")); assert len(repo.result.opportunities)==1 and len(repo.result.opportunities[0].creative_directions)==3 and repo.result.opportunities[0].evidence
