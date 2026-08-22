from datetime import datetime,timezone
from app.models import RawSignal,SignalAttributes,TrendCandidate
from app.services.scoring import score_trend
def raw(i,t,name,metrics={}): return RawSignal(id=i,source_type=t,source_name=name,query="cat",url=f"https://x.test/{i}",fetched_at=datetime.now(timezone.utc),raw_metrics=metrics)
def trend(ids,sources): return TrendCandidate(id="t",name="retro cats",signal_ids=ids,recurring_attributes=SignalAttributes(),source_types=list(set(sources)),signal_count=len(ids),source_count=len(set(sources)),cluster_coherence=.8,corroborated=True)
def test_scores_bounded_and_diversity_helps():
    one=[raw("1","social","youtube",{"viewCount":100})]; three=one+[raw("2","marketplace","google_shopping"),raw("3","search_trends","google_trends",{"value":80})]
    a=score_trend(trend(["1"],["social"]),one,[]); b=score_trend(trend(["1","2","3"],["social","marketplace","search_trends"]),three,[])
    assert 0<=a.overall_opportunity<=10 and 0<=b.confidence<=1 and b.cross_source_support>a.cross_source_support
def test_missing_metrics_not_zeroed_into_available_weights():
    items=[raw("1","search_trends","google_trends",{"value":80}),raw("2","marketplace","google_shopping")]
    assert score_trend(trend(["1","2"],["search_trends","marketplace"]),items,[]).commercial_potential>0
