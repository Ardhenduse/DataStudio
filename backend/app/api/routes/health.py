"""Health and readiness endpoints."""

from fastapi import APIRouter

from app.core.config import get_settings
from app.database.connection import check_postgres_health
from app.services.ollama_health import check_ollama_health

router = APIRouter(tags=["Health"])
settings = get_settings()


@router.get("/health")
async def health_check() -> dict:
    pg_status = await check_postgres_health()
    ollama_status = await check_ollama_health()
    overall = (
        "healthy"
        if pg_status.get("status") == "connected"
        and ollama_status.get("status") == "connected"
        else "degraded"
    )
    return {
        "status": overall,
        "app": settings.APP_NAME,
        "environment": settings.APP_ENV,
        "database": pg_status,
        "ollama": ollama_status,
        "agent_framework": "google-adk",
    }
