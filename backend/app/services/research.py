import asyncio
from uuid import uuid4
from ..models import ResearchRequest

class ResearchService:
    def __init__(self,repository,graph): self.repository,self.graph=repository,graph
    async def start(self,payload: ResearchRequest) -> str:
        run_id=f"run_{uuid4().hex}"; await self.repository.create(run_id,payload); asyncio.create_task(self.graph.run(run_id,payload)); return run_id
    async def get(self,run_id: str): return await self.repository.get(run_id)
