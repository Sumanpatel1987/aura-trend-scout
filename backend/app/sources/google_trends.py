from datetime import datetime, timezone
from uuid import uuid4
from .base import SourceAdapter
from ..models import RawSignal

class GoogleTrendsAdapter(SourceAdapter):
    name, source_type = "google_trends", "search_trends"
    def __init__(self, api_key: str, **kwargs): super().__init__(**kwargs); self.api_key = api_key
    async def search(self, queries, *, market, max_results):
        if not self.api_key: raise RuntimeError("SERPAPI_API_KEY is not configured")
        geo=(market or "US").upper() if len(market or "US")==2 else "US"
        out = []
        for query in queries:
            data = await self.request_json(
                "GET",
                "https://serpapi.com/search.json",
                params={
                    "engine": "google_trends",
                    "q": query,
                    "geo": geo,
                    "hl": "en",
                    "data_type": "RELATED_QUERIES",
                    "api_key": self.api_key,
                },
            )
            for item in data.get("related_queries", {}).get("rising", [])[:max_results]:
                title = item.get("query") or query
                if item.get("link"):
                    out.append(RawSignal(id=f"sig_{uuid4().hex}", source_type=self.source_type, source_name=self.name, query=query, title=title, description="Related rising Google Trends query", url=item["link"], fetched_at=datetime.now(timezone.utc), raw_metrics={k:item[k] for k in ("value","extracted_value") if k in item}, raw_payload=item))
        return out
