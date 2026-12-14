from contextlib import asynccontextmanager
from datetime import datetime
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from .config import settings
from .database import init_db
from .schemas import HealthResponse
from .inference import inference_engine
from .routes import patients, recordings, analysis, reports

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Initializes SQLite schema and loads ML model if available."""
    init_db()
    inference_engine.reload()
    print(f"[{settings.PROJECT_NAME}] Database initialized at {settings.DATABASE_URL}")
    print(f"[{settings.PROJECT_NAME}] ML Engine active: {inference_engine.is_loaded} (Version: {inference_engine.model_version})")
    yield

# Initialize FastAPI application
app = FastAPI(
    title=settings.PROJECT_NAME,
    version=settings.VERSION,
    description=(
        "Smart Lung Mapping System - REST API for respiratory acoustic analysis, "
        "anatomical lung mapping, quality assessment, and screening report generation."
    ),
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan
)


@app.get("/api/health", response_model=HealthResponse, tags=["System Health"])
def health_check():
    """Returns application health status, version, and ML model availability."""
    return HealthResponse(
        status="healthy",
        project_name=settings.PROJECT_NAME,
        version=settings.VERSION,
        active_model_loaded=inference_engine.is_loaded,
        model_version=inference_engine.model_version if inference_engine.is_loaded else None,
        timestamp=datetime.utcnow()
    )


# Mount feature routers under API prefix
app.include_router(patients.router, prefix=settings.API_V1_PREFIX)
app.include_router(recordings.router, prefix=settings.API_V1_PREFIX)
app.include_router(analysis.router, prefix=settings.API_V1_PREFIX)
app.include_router(reports.router, prefix=settings.API_V1_PREFIX)


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    """Provides a consistent JSON error format for uncaught server exceptions."""
    print(f"[Unhandled Server Error] {request.method} {request.url}: {exc}")
    return JSONResponse(
        status_code=500,
        content={"detail": f"Internal server error: {str(exc)}"}
    )
