"""Health check and model verification for local Ollama instance."""

import logging
import httpx

from app.core.config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()


async def check_ollama_health() -> dict:
    """Check if local Ollama is reachable and if the configured model is pulled."""
    url = f"{settings.OLLAMA_BASE_URL.rstrip('/')}/api/tags"
    try:
        async with httpx.AsyncClient(timeout=3.0) as client:
            resp = await client.get(url)
            resp.raise_for_status()
            data = resp.json()
        models = [m.get("name", "") for m in data.get("models", [])]
        target = settings.OLLAMA_MODEL
        model_available = any(
            m == target or m.startswith(f"{target}:") for m in models
        )
        return {
            "status": "connected" if model_available else "model_missing",
            "base_url": settings.OLLAMA_BASE_URL,
            "configured_model": target,
            "model_available": model_available,
            "available_models": models,
        }
    except Exception as exc:
        logger.warning("Ollama health check failed: %s", exc)
        return {
            "status": "unavailable",
            "base_url": settings.OLLAMA_BASE_URL,
            "configured_model": settings.OLLAMA_MODEL,
            "model_available": False,
            "available_models": [],
        }
