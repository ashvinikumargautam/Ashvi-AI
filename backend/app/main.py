from fastapi import FastAPI
from contextlib import asynccontextmanager
from fastapi.middleware.cors import CORSMiddleware

# ==========================================
# AUTH ROUTERS
# ==========================================

from app.auth.register import router as register_router
from app.auth.login import router as login_router
from app.auth.me import router as me_router
from app.auth.password_reset import router as password_reset_router
from app.auth.email_verification import router as email_verification_router

# ==========================================
# DATABASE CONNECTIONS
# ==========================================

from app.database.mongodb import connect_db, close_db
from app.database.neo4j import (
    connect_neo4j,
    close_neo4j,
    get_neo4j_driver,
    get_neo4j_database
)
from app.database.neo4j_schema import create_neo4j_schema
# ==========================================
# APPLICATION ROUTERS
# ==========================================

from app.chat import router as chat_router
from app.project_memory.router import router as project_router
from app.usage.router import router as usage_router


# ==========================================
# APPLICATION LIFESPAN
# ==========================================

@asynccontextmanager
async def lifespan(app: FastAPI):

    # Connect MongoDB
    await connect_db()

    try:
        # Connect Neo4j
        await connect_neo4j()

        # Create Neo4j graph schema
        await create_neo4j_schema()

        print("Neo4j graph schema initialized successfully!")

    except Exception:
        await close_neo4j()
        await close_db()
        raise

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
    lifespan=lifespan
)


# ==========================================
# CORS CONFIGURATION
# ==========================================

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173"
    ],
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

app.include_router(chat_router)
app.include_router(project_router)
app.include_router(usage_router)


# ==========================================
# ROOT ENDPOINT
# ==========================================

@app.get("/")
async def root():

    return {
        "message": "Ashvi AI Backend is running"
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
            "test_query": record["status"]
        }

    except Exception as e:
        return {
            "status": "error",
            "message": "Neo4j connection check failed.",
            "error": str(e)
        }

# ==========================================
# DATABASE HEALTH CHECK
# ==========================================

@app.get("/ping-db")
async def ping_db():

    return {
        "status": "success",
        "message": "MongoDB is connected"
    }