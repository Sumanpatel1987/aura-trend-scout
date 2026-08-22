from datetime import datetime,timezone
from app.models import NormalizedSignal,RawSignal,SignalAttributes,TrendCandidate
from app.services.provenance import evidence_for,validate_ids
def test_provenance_chain():
    r=RawSignal(id="s",source_type="social",source_name="youtube",query="cat",url="https://youtube.com/watch?v=x",fetched_at=datetime.now(timezone.utc),raw_metrics={})
    n=NormalizedSignal(signal_id="s",attributes=SignalAttributes(subjects=["cat"]),canonical_text="cat",evidence_summary="cat",extraction_confidence=.8)
    t=TrendCandidate(id="t",name="cats",signal_ids=["s"],recurring_attributes=n.attributes,source_types=["social"],signal_count=1,source_count=1,cluster_coherence=.8)
    e=evidence_for(t,[r],[n]); assert validate_ids(t,e) and str(e[0].url).startswith("https://youtube.com")
