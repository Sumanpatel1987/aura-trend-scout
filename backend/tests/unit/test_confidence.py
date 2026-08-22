from datetime import datetime,timezone
from app.models import RawSignal,SignalAttributes,TrendCandidate
from app.services.scoring import score_trend
def test_confidence_is_separate_and_bounded():
    signals=[RawSignal(id=str(i),source_type=t,source_name=n,query="x",url=f"https://x.test/{i}",fetched_at=datetime.now(timezone.utc),raw_metrics={}) for i,(t,n) in enumerate([("social","youtube"),("marketplace","google_shopping"),("search_trends","google_trends")])]
    trend=TrendCandidate(id="t",name="x",signal_ids=[x.id for x in signals],recurring_attributes=SignalAttributes(),source_types=[x.source_type for x in signals],signal_count=3,source_count=3,cluster_coherence=.9,corroborated=True)
    score=score_trend(trend,signals,[trend]); assert 0<=score.confidence<=1 and score.confidence!=score.overall_opportunity
