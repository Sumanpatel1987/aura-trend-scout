import numpy as np
from datetime import datetime,timezone
from app.models import NormalizedSignal,RawSignal,SignalAttributes
from app.services.clustering import cluster_signals
def test_semantic_groups():
    names=["vintage cat poster","retro feline artwork","old-school cat illustration","minimal botanical print","modern botanical wall art","simple flower poster"]
    vectors=np.array([[1,.02],[.98,.03],[.96,0],[0,1],[.02,.98],[0,.96]])
    raw=[RawSignal(id=str(i),source_type="social" if i%2 else "marketplace",source_name="youtube" if i%2 else "google_shopping",query="x",title=n,url=f"https://x.test/{i}",fetched_at=datetime.now(timezone.utc),raw_metrics={}) for i,n in enumerate(names)]
    norm=[NormalizedSignal(signal_id=str(i),attributes=SignalAttributes(subjects=["cat" if i<3 else "botanical"]),canonical_text=n,evidence_summary=n,extraction_confidence=1) for i,n in enumerate(names)]
    assert len(cluster_signals(norm,raw,vectors,.35,3,2))==2
