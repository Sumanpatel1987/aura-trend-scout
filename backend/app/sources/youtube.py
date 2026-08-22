from datetime import datetime, timezone
from uuid import uuid4
from .base import SourceAdapter
from ..models import RawSignal

class YouTubeAdapter(SourceAdapter):
    name, source_type = "youtube", "social"
    def __init__(self, api_key: str, **kwargs): super().__init__(**kwargs); self.api_key = api_key
    async def search(self, queries, *, market, max_results):
        if not self.api_key: raise RuntimeError("YOUTUBE_API_KEY is not configured")
        region=(market or "US").upper() if len(market or "US")==2 else "US"
        out=[]
        for query in queries:
            found = await self.request_json("GET", "https://www.googleapis.com/youtube/v3/search", params={"part":"snippet","type":"video","q":query,"maxResults":min(max_results,50),"regionCode":region,"key":self.api_key})
            ids=[x["id"]["videoId"] for x in found.get("items",[]) if x.get("id",{}).get("videoId")]
            if not ids: continue
            details=await self.request_json("GET", "https://www.googleapis.com/youtube/v3/videos", params={"part":"snippet,statistics","id":",".join(ids),"key":self.api_key})
            for item in details.get("items",[]):
                s, m = item.get("snippet",{}), item.get("statistics",{})
                out.append(RawSignal(id=f"sig_{uuid4().hex}", source_type=self.source_type, source_name=self.name, source_item_id=item["id"], query=query, title=s.get("title"), description=s.get("description"), url=f"https://www.youtube.com/watch?v={item['id']}", thumbnail_url=s.get("thumbnails",{}).get("medium",{}).get("url"), published_at=s.get("publishedAt"), fetched_at=datetime.now(timezone.utc), raw_metrics={k:int(v) for k,v in m.items() if k in {"viewCount","likeCount","commentCount"}}, raw_payload=None))
        return out
