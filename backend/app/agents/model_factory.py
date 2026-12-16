"""Google ADK Model Factory for local Ollama (Gemma 4)."""

import os
from google.adk.models.lite_llm import LiteLlm

from app.core.config import get_settings

settings = get_settings()


def get_ollama_model() -> LiteLlm:
    """
    Create a Google ADK LiteLlm instance configured strictly for the local Ollama server.
    Never falls back to external cloud LLMs.
    """
    os.environ["OLLAMA_API_BASE"] = settings.OLLAMA_BASE_URL.rstrip("/")
    model_name = f"ollama_chat/{settings.OLLAMA_MODEL}"
    return LiteLlm(model=model_name)
