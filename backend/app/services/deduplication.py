from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

from ..models import RawSignal

TRACKING_QUERY_KEYS = {
    "fbclid",
    "gclid",
    "mc_cid",
    "mc_eid",
    "ref",
    "ref_",
}

def normalized_url(url: str) -> str:
    parsed = urlsplit(str(url))
    query = urlencode(
        sorted(
            (key, value)
            for key, value in parse_qsl(parsed.query, keep_blank_values=True)
            if not key.lower().startswith("utm_") and key.lower() not in TRACKING_QUERY_KEYS
        ),
        doseq=True,
    )
    return urlunsplit(
        (
            parsed.scheme.lower(),
            parsed.netloc.lower(),
            parsed.path.rstrip("/"),
            query,
            "",
        )
    )

def deduplicate(signals: list[RawSignal]) -> list[RawSignal]:
    seen, out=set(), []
    for s in signals:
        item_key=(s.source_name,s.source_item_id) if s.source_item_id else None
        url_key=("url",normalized_url(str(s.url)))
        title_key=(s.source_name,(s.title or "").strip().lower())
        if (item_key and item_key in seen) or url_key in seen or (s.title and title_key in seen): continue
        seen.add(url_key)
        if item_key: seen.add(item_key)
        if s.title: seen.add(title_key)
        out.append(s)
    return out
