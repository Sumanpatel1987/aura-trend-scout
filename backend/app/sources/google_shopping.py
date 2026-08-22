from datetime import datetime, timezone
from uuid import uuid4

from ..models import RawSignal
from .base import SourceAdapter


class GoogleShoppingAdapter(SourceAdapter):
    name = "google_shopping"
    source_type = "marketplace"

    def __init__(self, api_key: str, **kwargs):
        super().__init__(**kwargs)
        self.api_key = api_key

    async def search(self, queries, *, market, max_results):
        if not self.api_key:
            raise RuntimeError("SERPAPI_API_KEY is not configured")

        country = market.lower() if market and len(market) == 2 else "us"
        signals = []

        for query in queries:
            data = await self.request_json(
                "GET",
                "https://serpapi.com/search.json",
                params={
                    "engine": "google_shopping",
                    "q": query,
                    "gl": country,
                    "hl": "en",
                    "api_key": self.api_key,
                },
            )

            for item in data.get("shopping_results", [])[:max_results]:
                url = item.get("product_link")
                if not url:
                    continue

                signals.append(
                    RawSignal(
                        id=f"sig_{uuid4().hex}",
                        source_type=self.source_type,
                        source_name=self.name,
                        source_item_id=item.get("product_id"),
                        query=query,
                        title=item.get("title"),
                        description=item.get("snippet") or item.get("source"),
                        url=url,
                        thumbnail_url=item.get("thumbnail"),
                        fetched_at=datetime.now(timezone.utc),
                        raw_metrics={
                            "price": item.get("extracted_price"),
                            "rating": item.get("rating"),
                            "reviews": item.get("reviews"),
                            "position": item.get("position"),
                            "seller": item.get("source"),
                        },
                        raw_payload=None,
                    )
                )

        return signals
