import asyncio, random
from abc import ABC, abstractmethod
from typing import Any
import httpx
from ..models import RawSignal

class SourceAdapter(ABC):
    name: str; source_type: str
    def __init__(self, timeout: float = 15, retries: int = 3): self.timeout, self.retries = timeout, retries
    async def request_json(self, method: str, url: str, **kwargs: Any) -> dict[str, Any]:
        for attempt in range(self.retries):
            try:
                async with httpx.AsyncClient(timeout=self.timeout) as client:
                    response = await client.request(method, url, **kwargs)
                if response.status_code not in {408, 429, 500, 502, 503, 504}: response.raise_for_status()
                elif attempt == self.retries - 1: response.raise_for_status()
                else: raise httpx.TransportError("retryable response")
                return response.json()
            except (httpx.TimeoutException, httpx.TransportError):
                if attempt == self.retries - 1: raise
                await asyncio.sleep((.5 * 2**attempt) + random.random() * .15)
        raise RuntimeError("request failed")
    @abstractmethod
    async def search(self, queries: list[str], *, market: str | None, max_results: int) -> list[RawSignal]: ...
