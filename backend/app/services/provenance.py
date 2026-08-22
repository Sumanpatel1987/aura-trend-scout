from ..models import EvidenceReference, NormalizedSignal, RawSignal, TrendCandidate

def evidence_for(trend: TrendCandidate, raw: list[RawSignal], normalized: list[NormalizedSignal]) -> list[EvidenceReference]:
    norm={x.signal_id:x for x in normalized}; out=[]
    for s in raw:
        if s.id not in trend.signal_ids: continue
        n=norm.get(s.id); attrs=n.attributes if n else None
        recurring=[v for field in ("subjects","themes","styles","contexts","concepts") for v in getattr(trend.recurring_attributes,field)]
        contribution=f"Supports the recurring pattern: {', '.join(recurring[:4])}." if recurring else "Contributes independent evidence to this cluster."
        out.append(EvidenceReference(signal_id=s.id,source_name=s.source_name,source_type=s.source_type,url=s.url,title=s.title,contribution=contribution,fetched_at=s.fetched_at.isoformat(),metrics=s.raw_metrics,attributes=attrs))
    return out

def validate_ids(trend: TrendCandidate, evidence: list[EvidenceReference]) -> bool:
    allowed=set(trend.signal_ids); return bool(evidence) and all(x.signal_id in allowed for x in evidence)
