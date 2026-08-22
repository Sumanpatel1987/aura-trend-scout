import json
from datetime import datetime, timezone
from uuid import uuid4
from .database import session_factory
from .entities import CreativeDirectionEntity, NormalizedSignalEntity, OpportunityEntity, RawSignalEntity, ResearchRunEntity, TrendEntity, TrendSignalLink

class ResearchRepository:
    async def create(self, run_id, request):
        async with session_factory() as s:
            s.add(ResearchRunEntity(id=run_id,request_json=request.model_dump_json(),status="pending",stage="pending",created_at=datetime.now(timezone.utc))); await s.commit()
    async def update(self, run_id, *, status=None, stage=None, error=None):
        async with session_factory() as s:
            row=await s.get(ResearchRunEntity,run_id)
            if status: row.status=status
            if stage: row.stage=stage
            if error: row.error=error
            if status=="running" and not row.started_at: row.started_at=datetime.now(timezone.utc)
            if status in {"completed","partial","failed"}: row.completed_at=datetime.now(timezone.utc)
            await s.commit()
    async def finalize(self, state, result):
        async with session_factory() as s:
            row=await s.get(ResearchRunEntity,state["run_id"]); row.status=state["status"]; row.stage="complete"; row.completed_at=datetime.now(timezone.utc); row.usage_json=json.dumps(state.get("usage",{})); row.result_json=result.model_dump_json()
            for x in state.get("raw_signals",[]): s.add(RawSignalEntity(id=x.id,run_id=state["run_id"],payload_json=x.model_dump_json()))
            for x in state.get("normalized_signals",[]): s.add(NormalizedSignalEntity(signal_id=x.signal_id,run_id=state["run_id"],payload_json=x.model_dump_json()))
            for x in state.get("trend_candidates",[]):
                s.add(TrendEntity(id=x.id,run_id=state["run_id"],payload_json=x.model_dump_json()))
                for sid in x.signal_ids: s.add(TrendSignalLink(trend_id=x.id,signal_id=sid))
            for x in state.get("opportunities",[]):
                s.add(OpportunityEntity(id=x.id,run_id=state["run_id"],trend_id=x.trend_id,payload_json=x.model_dump_json()))
                for d in x.creative_directions: s.add(CreativeDirectionEntity(id=f"dir_{uuid4().hex}",opportunity_id=x.id,payload_json=d.model_dump_json()))
            await s.commit()
    async def get(self, run_id):
        async with session_factory() as s:
            row=await s.get(ResearchRunEntity,run_id)
            if not row: return None
            if row.result_json: return json.loads(row.result_json)
            return {"run_id":row.id,"status":row.status,"stage":row.stage,"error":row.error}
