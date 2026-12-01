"""FastAPI application entry point."""

import time
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import analyze, bulk, health, jobs, resumes, sessions
from app.core.config import settings


def create_app() -> FastAPI:
    """Create and configure the FastAPI application instance."""
    # Ensure database tables exist on startup
    from app.db.database import Base, engine
    Base.metadata.create_all(bind=engine)

    application = FastAPI(
        title=settings.app_name,
        version="0.1.0",
        description="Modular REST API for AI Resume Analyzer & HR Bulk Screening.",
    )

    application.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @application.middleware("http")
    async def add_process_time_header(request: Request, call_next):
        """Measure request duration and attach X-Process-Time-Ms to every response."""
        start_time = time.perf_counter()
        response = await call_next(request)
        elapsed_ms = (time.perf_counter() - start_time) * 1000
        response.headers["X-Process-Time-Ms"] = f"{elapsed_ms:.2f}"
        return response

    application.include_router(health.router, prefix=settings.api_v1_prefix)
    application.include_router(resumes.router, prefix=settings.api_v1_prefix)
    application.include_router(jobs.router, prefix=settings.api_v1_prefix)
    application.include_router(analyze.router, prefix=settings.api_v1_prefix)
    application.include_router(bulk.router, prefix=settings.api_v1_prefix)
    application.include_router(sessions.router, prefix=settings.api_v1_prefix)

    return application


app = create_app()
