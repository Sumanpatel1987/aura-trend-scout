from collections import Counter
from uuid import uuid4
import numpy as np
from sklearn.cluster import AgglomerativeClustering
from sklearn.metrics.pairwise import cosine_similarity
from ..models import NormalizedSignal, RawSignal, SignalAttributes, TrendCandidate
from .normalization import FIELDS
from .corroboration import is_corroborated

def _recurring(items: list[NormalizedSignal]) -> SignalAttributes:
    values={}
    for field in FIELDS:
        counts=Counter(v for item in items for v in getattr(item.attributes,field))
        values[field]=[v for v,n in counts.most_common(6) if n >= min(2,len(items))]
    return SignalAttributes(**values)

def cluster_signals(normalized: list[NormalizedSignal], raw: list[RawSignal], embeddings: np.ndarray, threshold: float=.35, min_signals: int=3, min_sources: int=2) -> list[TrendCandidate]:
    if not normalized: return []
    labels=np.zeros(len(normalized),dtype=int) if len(normalized)==1 else AgglomerativeClustering(n_clusters=None,metric="cosine",linkage="average",distance_threshold=threshold).fit_predict(embeddings)
    raw_by_id={s.id:s for s in raw}; out=[]
    for label in sorted(set(labels)):
        idx=[i for i,x in enumerate(labels) if x==label]; items=[normalized[i] for i in idx]
        vectors=embeddings[idx]; centroid=vectors.mean(axis=0,keepdims=True)
        coherence=float(np.mean(cosine_similarity(vectors,centroid)))
        sources=[raw_by_id[x.signal_id].source_type for x in items if x.signal_id in raw_by_id]
        attrs=_recurring(items); name=next((v.title() for f in FIELDS for v in getattr(attrs,f)), f"Pattern {label+1}")
        out.append(TrendCandidate(id=f"trend_{uuid4().hex}",name=name,signal_ids=[x.signal_id for x in items],recurring_attributes=attrs,source_types=sorted(set(sources)),signal_count=len(items),source_count=len(set(sources)),cluster_coherence=max(0,min(1,coherence)),corroborated=is_corroborated(len(items),sources,min_signals,min_sources)))
    return out
