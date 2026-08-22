import os,pytest
pytestmark=pytest.mark.skipif(os.getenv("RUN_LIVE_TESTS")!="true",reason="live APIs are opt-in")
@pytest.mark.asyncio
async def test_live_research_credentials_present(): assert os.getenv("LLM_API_KEY") and os.getenv("YOUTUBE_API_KEY")
