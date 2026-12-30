import os
import secrets
from datetime import datetime, timezone

from fastapi import APIRouter, HTTPException
from pymongo.errors import DuplicateKeyError

from app.auth.login import create_access_token
from app.auth.security import hash_password
from app.database.mongodb import users_collection

router = APIRouter(
    prefix="/api/auth",
    tags=["Demo Access"],
)


def is_demo_login_enabled() -> bool:
    raw = os.getenv("ENABLE_DEMO_LOGIN", "false")
    return raw.strip().lower() in {"1", "true", "yes", "on"}


@router.post("/demo")
async def demo_login():
    """
    Sign in to a dedicated demo account without email verification.
    Enabled only when ENABLE_DEMO_LOGIN=true (ideal for portfolio demos).
    """
    if not is_demo_login_enabled():
        raise HTTPException(
            status_code=404,
            detail="Demo login is disabled.",
        )

    demo_email = os.getenv("DEMO_USER_EMAIL", "demo@ashvi.ai").strip().lower()
    demo_name = os.getenv("DEMO_USER_NAME", "Ashvi Demo Visitor").strip()
    now = datetime.now(timezone.utc)

    demo_user = await users_collection.find_one({"email": demo_email})

    if not demo_user:
        user_data = {
            "name": demo_name,
            "email": demo_email,
            "password": hash_password(secrets.token_urlsafe(32)),
            "profile_image": None,
            "role": "demo",
            "status": "active",
            "is_verified": True,
            "is_demo": True,
            "created_at": now,
            "last_login": now,
            "total_conversations": 0,
        }
        try:
            result = await users_collection.insert_one(user_data)
            demo_user = await users_collection.find_one({"_id": result.inserted_id})
        except DuplicateKeyError:
            demo_user = await users_collection.find_one({"email": demo_email})
    else:
        await users_collection.update_one(
            {"_id": demo_user["_id"]},
            {"$set": {"last_login": now}},
        )

    if not demo_user or demo_user.get("status") != "active":
        raise HTTPException(
            status_code=403,
            detail="Demo account is currently unavailable.",
        )

    access_token = create_access_token({
        "sub": str(demo_user["_id"]),
        "email": demo_user["email"],
        "role": demo_user.get("role", "demo"),
    })

    return {
        "status": "success",
        "message": "Signed in to demo workspace",
        "access_token": access_token,
        "token_type": "bearer",
        "user": {
            "name": demo_user["name"],
            "email": demo_user["email"],
            "role": demo_user.get("role", "demo"),
        },
    }
