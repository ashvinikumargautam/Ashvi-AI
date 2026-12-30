import os
from pathlib import Path

from dotenv import load_dotenv
from pymongo import AsyncMongoClient

BASE_DIR = Path(__file__).resolve().parents[2]
load_dotenv(dotenv_path=BASE_DIR / ".env", override=False)

MONGODB_URI = os.getenv("MONGODB_URI")
DATABASE_NAME = os.getenv("DATABASE_NAME", "ashvi_ai")

if not MONGODB_URI:
    raise ValueError("MONGODB_URI missing from .env")

client = AsyncMongoClient(MONGODB_URI)

db = client[DATABASE_NAME]


# ==========================================
# COLLECTIONS
# ==========================================

users_collection = db["users"]
conversations_collection = db["conversations"]
activity_collection = db["user_activity"]

projects_collection = db["projects"]
project_files_collection = db["project_files"]
project_code_summaries_collection = db["project_code_summaries"]
project_tasks_collection = db["project_tasks"]
project_activity_collection = db["project_activity"]

# New: OpenAI token usage
token_usage_collection = db["token_usage"]


# ==========================================
# DATABASE CONNECTION
# ==========================================

async def connect_db():

    await client.admin.command("ping")

    # User indexes
    await users_collection.create_index(
        "email",
        unique=True
    )

    # Project indexes
    await projects_collection.create_index(
        [("user_id", 1), ("root_path", 1)],
        unique=True
    )

    await project_files_collection.create_index(
        [("project_id", 1), ("path", 1)],
        unique=True
    )

    await project_code_summaries_collection.create_index(
        [("project_id", 1), ("path", 1)],
        unique=True
    )

    await project_tasks_collection.create_index(
        [("project_id", 1), ("user_id", 1), ("status", 1)]
    )

    await project_activity_collection.create_index(
        [("project_id", 1), ("created_at", -1)]
    )

    # ==========================================
    # TOKEN USAGE INDEXES
    # ==========================================

    # User-wise usage history
    await token_usage_collection.create_index(
        [("user_id", 1), ("created_at", -1)]
    )

    # Conversation-wise usage history
    await token_usage_collection.create_index(
        [("conversation_id", 1), ("created_at", -1)]
    )

    print("MongoDB connected successfully!")


# ==========================================
# CLOSE DATABASE
# ==========================================

async def ping_db() -> bool:

    await client.admin.command("ping")
    return True


async def close_db():

    await client.close()

    print("MongoDB connection closed!")