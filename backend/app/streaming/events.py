import asyncio
from collections import defaultdict
from datetime import datetime, timezone
from ..models import ResearchEvent

class EventBroker:
    def __init__(self): self.events=defaultdict(list); self.waiters=defaultdict(asyncio.Event)
    def emit(self, run_id: str, event: str, message: str, data: dict | None=None):
        item=ResearchEvent(seq=len(self.events[run_id])+1,run_id=run_id,event=event,message=message,data=data or {},timestamp=datetime.now(timezone.utc))
        self.events[run_id].append(item); self.waiters[run_id].set(); self.waiters[run_id]=asyncio.Event()
    async def stream(self, run_id: str, after: int=0):
        cursor=after
        while True:
            batch=[x for x in self.events[run_id] if x.seq>cursor]
            for item in batch:
                cursor=item.seq; yield item
                if item.event in {"research_completed","research_failed"}: return
            try: await asyncio.wait_for(self.waiters[run_id].wait(),15)
            except asyncio.TimeoutError: yield None

broker=EventBroker()
