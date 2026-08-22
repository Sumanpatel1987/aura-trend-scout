import re
from ..models import NormalizedSignal, SignalAttributes

FIELDS = ("subjects","themes","styles","colors","composition","contexts","concepts")

def clean_value(value: str) -> str:
    return re.sub(r"\s+", " ", value.strip().lower())

def normalize_attributes(attrs: SignalAttributes) -> SignalAttributes:
    return SignalAttributes(**{field: sorted({clean_value(v) for v in getattr(attrs, field) if clean_value(v)}) for field in FIELDS})

def canonical_text(attrs: SignalAttributes) -> str:
    return " | ".join(f"{f}: {', '.join(getattr(attrs,f))}" for f in FIELDS if getattr(attrs,f))

def normalize_signal(signal: NormalizedSignal) -> NormalizedSignal:
    attrs=normalize_attributes(signal.attributes)
    return signal.model_copy(update={"attributes":attrs,"canonical_text":canonical_text(attrs),"evidence_summary":signal.evidence_summary.strip()})
