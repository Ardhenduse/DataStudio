"""FastAPI application entrypoint for DataStudio API."""

import logging
import uuid
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import text

from app.api.routes import auth, chat, dashboard, database, health, query
from app.core.config import get_settings
from app.core.logging import request_id_ctx, setup_logging
from app.database.connection import app_engine, close_db_connections, init_readonly_pool
from app.database.models import Base
from app.database.schema_inspector import get_compact_schema_prompt

settings = get_settings()
setup_logging(settings.DEBUG)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Starting %s backend...", settings.APP_NAME)
    # Ensure application schema and tables exist
    async with app_engine.begin() as conn:
        await conn.execute(text(f"CREATE SCHEMA IF NOT EXISTS {settings.APP_DB_SCHEMA}"))
        await conn.run_sync(Base.metadata.create_all)
    try:
        await init_readonly_pool()
        await get_compact_schema_prompt()
        logger.info("Cached database schema prompt at startup.")
    except Exception as exc:
        logger.warning("Read-only pool / schema warmup deferred or failed: %s", exc)
    yield
    await close_db_connections()
    logger.info("Shutdown complete.")


app = FastAPI(
    title=f"{settings.APP_NAME} API",
    description="Locally hosted AI-powered PostgreSQL database analyst powered by Google ADK and Ollama (Gemma 4).",
    version="1.0.0",
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def request_context_middleware(request: Request, call_next):
    req_id = request.headers.get("X-Request-ID") or str(uuid.uuid4())[:8]
    token = request_id_ctx.set(req_id)
    try:
        response = await call_next(request)
        response.headers["X-Request-ID"] = req_id
        return response
    finally:
        request_id_ctx.reset(token)


@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception):
    logger.exception("Unhandled error on %s %s", request.method, request.url.path)
    return JSONResponse(
        status_code=500,
        content={"detail": "An internal server error occurred. Please try again."},
    )


app.include_router(health.router, prefix=settings.API_PREFIX)
app.include_router(auth.router, prefix=settings.API_PREFIX)
app.include_router(database.router, prefix=settings.API_PREFIX)
app.include_router(chat.router, prefix=settings.API_PREFIX)
app.include_router(query.router, prefix=settings.API_PREFIX)
app.include_router(dashboard.router, prefix=settings.API_PREFIX)


@app.get("/", tags=["Root"])
async def root():
    return {"name": settings.APP_NAME, "docs": "/docs", "health": f"{settings.API_PREFIX}/health"}
