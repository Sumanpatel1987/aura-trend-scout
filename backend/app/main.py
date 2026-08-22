from contextlib import asynccontextmanager
from pathlib import Path
from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from .api.research import router
from .config import get_settings
from .graph.research_graph import ResearchGraph
from .logging_config import configure_logging
from .persistence import ResearchRepository, init_database
from .services.research import ResearchService

settings=get_settings(); configure_logging(settings.log_level)
@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_database(); app.state.repository=ResearchRepository(); app.state.graph=ResearchGraph(settings,app.state.repository); app.state.research_service=ResearchService(app.state.repository,app.state.graph); yield
app=FastAPI(title="AURA Trend & Opportunity Scout",version="1.0.0",lifespan=lifespan)
app.add_middleware(CORSMiddleware,allow_origins=[x.strip() for x in settings.cors_origins.split(",")],allow_methods=["*"],allow_headers=["*"])
app.include_router(router)
@app.get("/health")
async def health(): return {"status":"ok"}
@app.exception_handler(RequestValidationError)
async def validation_error(_: Request,exc: RequestValidationError): return JSONResponse(status_code=422,content={"error":{"code":"VALIDATION_ERROR","message":"Invalid research request","details":exc.errors()}})
@app.exception_handler(Exception)
async def unexpected_error(_: Request,exc: Exception): return JSONResponse(status_code=500,content={"error":{"code":"INTERNAL_ERROR","message":"The research service encountered an unexpected error."}})

backend_dir=Path(__file__).resolve().parents[1]
frontend_dir=backend_dir.parent / "frontend"
if not frontend_dir.exists():
    frontend_dir=backend_dir / "frontend"
app.mount("/",StaticFiles(directory=frontend_dir,html=True),name="frontend")
