from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import StreamingResponse
from ..models import ResearchRequest
from ..streaming.events import broker

router=APIRouter(prefix="/api/v1/research",tags=["research"])
@router.post("/runs",status_code=202)
async def create_run(payload: ResearchRequest,request: Request):
    run_id=await request.app.state.research_service.start(payload); return {"run_id":run_id,"status":"pending"}
@router.get("/runs/{run_id}")
async def get_run(run_id: str,request: Request):
    result=await request.app.state.research_service.get(run_id)
    if not result: raise HTTPException(404,"Research run not found")
    return result
@router.get("/runs/{run_id}/events")
async def events(run_id: str,request: Request):
    if not await request.app.state.research_service.get(run_id): raise HTTPException(404,"Research run not found")
    async def generate():
        async for item in broker.stream(run_id):
            if item is None: yield ": keep-alive\n\n"
            else: yield f"id: {item.seq}\nevent: {item.event}\ndata: {item.model_dump_json()}\n\n"
    return StreamingResponse(generate(),media_type="text/event-stream",headers={"Cache-Control":"no-cache","X-Accel-Buffering":"no"})
@router.get("/runs/{run_id}/result")
async def get_result(run_id: str,request: Request):
    result=await request.app.state.research_service.get(run_id)
    if not result: raise HTTPException(404,"Research run not found")
    if result.get("status") not in {"completed","partial"}: raise HTTPException(409,"Research run has not completed")
    return result
