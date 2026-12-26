from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1.router import api_router
from app.config import get_settings
from app.db.session import SessionLocal, init_db
from app.schemas.health import HealthResponse
from app.services.seed import ensure_seed_data

settings = get_settings()


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
    """Initialize database schema and seed prototype data on startup."""
    init_db()
    with SessionLocal() as db:
        ensure_seed_data(db)
    yield


app = FastAPI(
    title="Voice AI Intelligence Platform",
    version="0.1.0",
    description="API for Voice AI industry monitoring, extraction, verification, and reporting.",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health", response_model=HealthResponse, tags=["system"])
def health_check() -> HealthResponse:
    """Return service health status."""
    return HealthResponse(
        status="ok",
        environment=settings.app_env,
        version=app.version,
    )


app.include_router(api_router, prefix="/api/v1")
