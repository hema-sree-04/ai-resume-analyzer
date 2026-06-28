"""
main.py

FastAPI application entrypoint. Wires together configuration, database
initialization, CORS, and all routers. Run with:

    uvicorn main:app --reload --host 0.0.0.0 --port 8000
"""

from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from config import settings
from database import init_db
from routers import auth_router, history_router, resume_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Run startup/shutdown logic. Creates DB tables on startup."""
    init_db()
    yield
    # No explicit shutdown cleanup required currently.


app = FastAPI(
    title=settings.APP_NAME,
    description=(
        "AI-powered resume analysis API: ATS scoring, skill gap detection, "
        "and AI-generated improvement suggestions using Google Gemini."
    ),
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_router.router)
app.include_router(resume_router.router)
app.include_router(history_router.router)


@app.get("/", tags=["Health"])
def health_check() -> dict:
    """Simple health-check / liveness endpoint."""
    return {
        "status": "ok",
        "app": settings.APP_NAME,
        "environment": settings.ENVIRONMENT,
    }
