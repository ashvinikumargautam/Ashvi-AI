import logging
import os
from contextlib import asynccontextmanager
from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

BASE_DIR = Path(__file__).resolve().parents[1]
load_dotenv(dotenv_path=BASE_DIR / ".env", override=False)

logger = logging.getLogger(__name__)

# ==========================================
# AUTH ROUTERS
# ==========================================

from app.auth.register import router as register_router
from app.auth.login import router as login_router
from app.auth.me import router as me_router
from app.auth.password_reset import router as password_reset_router
from app.auth.email_verification import router as email_verification_router
from app.auth.demo import router as demo_router, is_demo_login_enabled
from app.agent.llm_client import get_active_provider

# ==========================================
# DATABASE CONNECTIONS
# ==========================================

from app.database.mongodb import connect_db, close_db, ping_db as mongo_ping
from app.database.neo4j import (
    connect_neo4j,
    close_neo4j,
    get_neo4j_driver,
    get_neo4j_database,
    is_neo4j_connected,
)
from app.database.neo4j_schema import create_neo4j_schema

# ==========================================
# APPLICATION ROUTERS
# ==========================================

from app.chat import router as chat_router
from app.project_memory.router import router as project_router
from app.usage.router import router as usage_router


DEFAULT_VERCEL_ORIGIN_REGEX = r"^https://ashvi(-[a-z0-9-]+)?\.vercel\.app$"


def _normalize_origin(raw: str) -> str:
    cleaned = raw.strip().strip('"').strip("'").strip().rstrip("/")
    if not cleaned or cleaned == "*":
        return ""
    if "://" not in cleaned:
        cleaned = f"https://{cleaned}"
    return cleaned


def get_allowed_origins() -> list[str]:
    origins = {
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    }

    frontend_url = _normalize_origin(os.getenv("FRONTEND_URL", ""))
    if frontend_url:
        origins.add(frontend_url)

    extra_origins = os.getenv("ALLOWED_ORIGINS", "")
    for origin in extra_origins.split(","):
        cleaned = _normalize_origin(origin)
        if cleaned:
            origins.add(cleaned)

    return sorted(origins)


def get_cors_origin_regex() -> str | None:
    raw = os.getenv("CORS_ORIGIN_REGEX")
    if raw is None:
        return DEFAULT_VERCEL_ORIGIN_REGEX
    cleaned = raw.strip().strip('"').strip("'")
    return cleaned or None


# ==========================================
# APPLICATION LIFESPAN
# ==========================================

@asynccontextmanager
async def lifespan(app: FastAPI):

    # Connect MongoDB (required for auth, chat, and usage tracking)
    await connect_db()

    # Connect Neo4j non-fatally so login, chat, and usage dashboard
    # remain online even if a free-tier Neo4j Aura instance is paused.
    try:
        await connect_neo4j()
        await create_neo4j_schema()
        logger.info("Neo4j graph schema initialized successfully!")
    except Exception as error:
        await close_neo4j()
        logger.warning(
            "Neo4j unavailable at startup (continuing without graph features): %s",
            error,
        )

    try:
        yield
    finally:
        try:
            await close_neo4j()
        finally:
            await close_db()


# ==========================================
# FASTAPI APPLICATION
# ==========================================

app = FastAPI(
    title="Ashvi AI",
    description="AI Voice Assistant Backend",
    version="1.0.0",
    lifespan=lifespan,
)


# ==========================================
# CORS CONFIGURATION
# ==========================================

ALLOWED_ORIGINS = get_allowed_origins()
CORS_ORIGIN_REGEX = get_cors_origin_regex()

app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_origin_regex=CORS_ORIGIN_REGEX,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ==========================================
# REGISTER ROUTERS
# ==========================================

app.include_router(register_router)
app.include_router(login_router)
app.include_router(me_router)
app.include_router(password_reset_router)
app.include_router(email_verification_router)
app.include_router(demo_router)

app.include_router(chat_router)
app.include_router(project_router)
app.include_router(usage_router)


# ==========================================
# ROOT & HEALTH ENDPOINTS
# ==========================================

@app.get("/")
async def root():
    return {
        "message": "Ashvi AI Backend is running",
    }


@app.get("/health")
async def health():
    return {
        "status": "ok",
        "demo_login_enabled": is_demo_login_enabled(),
        "neo4j_connected": is_neo4j_connected(),
        "llm_provider": get_active_provider(),
    }


@app.get("/ping-neo4j")
async def ping_neo4j():
    try:
        driver = get_neo4j_driver()
        database = get_neo4j_database()

        async with driver.session(database=database) as session:
            result = await session.run("RETURN 1 AS status")
            record = await result.single()

        return {
            "status": "success",
            "message": "Neo4j connected successfully!",
            "database": database,
            "test_query": record["status"],
        }

    except Exception as e:
        return JSONResponse(
            status_code=503,
            content={
                "status": "error",
                "message": "Neo4j connection check failed (instance may be paused).",
                "error": str(e),
            },
        )


# ==========================================
# DATABASE HEALTH CHECK
# ==========================================

@app.get("/ping-db")
async def ping_db():
    try:
        await mongo_ping()
        return {
            "status": "success",
            "message": "MongoDB is connected",
        }
    except Exception as e:
        return JSONResponse(
            status_code=503,
            content={
                "status": "error",
                "message": "MongoDB connection check failed.",
                "error": str(e),
            },
        )