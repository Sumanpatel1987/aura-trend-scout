from datetime import datetime,timezone
from app.models import RawSignal
from app.services.deduplication import deduplicate, normalized_url
def signal(i,url,item=None): return RawSignal(id=i,source_type="social",source_name="youtube",source_item_id=item,query="cat",url=url,fetched_at=datetime.now(timezone.utc),raw_metrics={})
def test_dedupes_item_and_tracking_variant(): assert len(deduplicate([signal("1","https://x.test/a?utm_source=test","v1"),signal("2","https://x.test/b","v1"),signal("3","https://x.test/a")]))==1
def test_preserves_identifier_query_parameters(): assert len(deduplicate([signal("1","https://youtube.com/watch?v=one","v1"),signal("2","https://youtube.com/watch?v=two","v2")]))==2
def test_normalized_url_removes_tracking_but_keeps_identity():
    assert normalized_url("https://EXAMPLE.com/product/?id=2&utm_source=x#details") == "https://example.com/product?id=2"
