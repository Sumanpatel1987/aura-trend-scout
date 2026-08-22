import pytest

from app.sources import GoogleTrendsAdapter


@pytest.mark.asyncio
async def test_google_trends_requests_and_maps_related_queries():
    adapter = GoogleTrendsAdapter("test-key")

    async def fake_request(method, url, **kwargs):
        assert method == "GET"
        assert url == "https://serpapi.com/search.json"
        assert kwargs["params"] == {
            "engine": "google_trends",
            "q": "abstract art",
            "geo": "IN",
            "hl": "en",
            "data_type": "RELATED_QUERIES",
            "api_key": "test-key",
        }
        return {
            "related_queries": {
                "rising": [
                    {
                        "query": "textured abstract art",
                        "value": "+250%",
                        "extracted_value": 250,
                        "link": "https://trends.google.com/trends/explore?q=textured+abstract+art",
                    }
                ]
            }
        }

    adapter.request_json = fake_request
    signals = await adapter.search(["abstract art"], market="IN", max_results=5)

    assert len(signals) == 1
    assert signals[0].source_name == "google_trends"
    assert signals[0].raw_metrics["extracted_value"] == 250
