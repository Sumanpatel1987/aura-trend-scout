from app.models import NormalizedSignal,SignalAttributes
from app.services.normalization import normalize_signal
def test_normalization():
    x=NormalizedSignal(signal_id="1",attributes=SignalAttributes(subjects=[" Cat ","cat"],styles=["Retro  Art"]),canonical_text="",evidence_summary="  proof ",extraction_confidence=.8)
    y=normalize_signal(x); assert y.attributes.subjects==["cat"] and "retro art" in y.canonical_text and y.evidence_summary=="proof"
