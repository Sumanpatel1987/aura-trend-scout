from datetime import datetime, timezone
from uuid import uuid4
from .base import SourceAdapter
from ..models import RawSignal

class MarketplaceWebFallback(SourceAdapter):
    """Optional real-web fallback; never presented as an independent marketplace API."""
    name, source_type = "public_web", "marketplace"
    def __init__(self, api_key: str, **kwargs): super().__init__(**kwargs); self.api_key=api_key
    async def search(self, queries, *, market, max_results):
        if not self.api_key: raise RuntimeError("SERPAPI_API_KEY is not configured")
        out=[]
        for query in queries:
            data=await self.request_json("GET","https://serpapi.com/search.json",params={"engine":"google","q":f"{query} buy price", "api_key":self.api_key})
            for item in data.get("organic_results",[])[:max_results]:
                if not item.get("link"): continue
                out.append(RawSignal(id=f"sig_{uuid4().hex}",source_type="marketplace",source_name=self.name,query=query,title=item.get("title"),description=item.get("snippet"),url=item["link"],fetched_at=datetime.now(timezone.utc),raw_metrics={"position":item.get("position")},raw_payload=None))
        return out
