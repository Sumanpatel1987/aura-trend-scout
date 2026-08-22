import pytest

from app.sources import GoogleShoppingAdapter


@pytest.mark.asyncio
async def test_google_shopping_maps_serpapi_results_to_marketplace_signals():
    adapter = GoogleShoppingAdapter("test-key")

    async def fake_request(method, url, **kwargs):
        assert method == "GET"
        assert url == "https://serpapi.com/search.json"
        assert kwargs["params"] == {
            "engine": "google_shopping",
            "q": "cat artwork",
            "gl": "in",
            "hl": "en",
            "api_key": "test-key",
        }
        return {
            "shopping_results": [
                {
                    "position": 1,
                    "title": "Vintage Cat Art Print",
                    "product_id": "product-1",
                    "product_link": "https://www.google.com/shopping/product/1",
                    "source": "Example Shop",
                    "extracted_price": 24.99,
                    "rating": 4.8,
                    "reviews": 32,
                    "thumbnail": "https://example.com/cat.jpg",
                }
            ]
        }

    adapter.request_json = fake_request
    signals = await adapter.search(["cat artwork"], market="IN", max_results=5)

    assert len(signals) == 1
    signal = signals[0]
    assert signal.source_type == "marketplace"
    assert signal.source_name == "google_shopping"
    assert signal.source_item_id == "product-1"
    assert str(signal.url) == "https://www.google.com/shopping/product/1"
    assert signal.raw_metrics == {
        "price": 24.99,
        "rating": 4.8,
        "reviews": 32,
        "position": 1,
        "seller": "Example Shop",
    }


@pytest.mark.asyncio
async def test_google_shopping_requires_serpapi_key():
    adapter = GoogleShoppingAdapter("")

    with pytest.raises(RuntimeError, match="SERPAPI_API_KEY"):
        await adapter.search(["cat artwork"], market="US", max_results=5)
