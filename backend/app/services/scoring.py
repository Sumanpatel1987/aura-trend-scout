import math
from datetime import datetime, timezone
from ..config import SOURCE_RELIABILITY
from ..models import RawSignal, ScoreBreakdown, TrendCandidate
from .corroboration import source_balance

def clamp(v, lo=0.0, hi=10.0): return max(lo,min(hi,float(v)))
def weighted(values: list[tuple[float|None,float]]) -> float:
    present=[(v,w) for v,w in values if v is not None]
    return sum(v*w for v,w in present)/sum(w for _,w in present) if present else 0.0
def percentile(value: float, population: list[float]) -> float:
    return 10*sum(x <= value for x in population)/len(population) if population else 0.0

def score_trend(trend: TrendCandidate, raw: list[RawSignal], all_trends: list[TrendCandidate]) -> ScoreBreakdown:
    signals=[x for x in raw if x.id in trend.signal_ids]; now=datetime.now(timezone.utc)
    frequency=clamp(10*math.log1p(len(signals))/math.log(16))
    social=[]; search=[]; marketplace=[]; recencies=[]
    for s in signals:
        m=s.raw_metrics
        if s.source_type=="social": social.append(math.log1p(float(m.get("viewCount",0))))
        if s.source_type=="search_trends": search.append(float(m.get("extracted_value",m.get("value",0)) or 0))
        if s.source_type=="marketplace": marketplace.append(1.0)
        dt=s.published_at or s.fetched_at; days=max(0,(now-dt).days); recencies.append(10*math.exp(-days/365))
    engagement=weighted([(sum(search)/len(search) if search else None,.4),(clamp(sum(social)/len(social)) if social else None,.35),(clamp(len(marketplace)*2) if marketplace else None,.25)])
    recency=sum(recencies)/len(recencies) if recencies else None
    strength=weighted([(frequency,.35),(engagement,.4),(recency,.25)])
    diversity=10*min(3,len(set(s.source_type for s in signals)))/3
    balance=10*source_balance([s.source_type for s in signals]); cross=.7*diversity+.3*balance
    commercial=weighted([(clamp(sum(search)/len(search)) if search else None,.4),(clamp(sum(social)/len(social)) if social else None,.25),(clamp(len(marketplace)*2) if marketplace else None,.35)])
    saturation=min(1,len(marketplace)/max(1,len(signals))); distinctiveness=trend.cluster_coherence
    originality=10*(.6*(1-saturation)+.4*distinctiveness)
    overall=.35*strength+.25*cross+.25*commercial+.15*originality
    coverage=min(1,len(set(s.source_type for s in signals))/3); volume=min(1,len(signals)/12)
    recency_cov=sum(1 for s in signals if s.published_at)/max(1,len(signals)); reliability=sum(SOURCE_RELIABILITY.get(s.source_name,.6) for s in signals)/max(1,len(signals))
    confidence=.25*coverage+.2*volume+.2*trend.cluster_coherence+.15*(balance/10)+.1*recency_cov+.1*reliability
    return ScoreBreakdown(trend_strength=clamp(strength),cross_source_support=clamp(cross),commercial_potential=clamp(commercial),originality_potential=clamp(originality),overall_opportunity=clamp(overall),confidence=max(0,min(1,confidence)))
