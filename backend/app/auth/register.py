import secrets
import hashlib
import logging

from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, HTTPException
from pymongo.errors import DuplicateKeyError

from app.database.mongodb import users_collection
from app.auth.schemas import UserRegister
from app.auth.security import hash_password
from app.auth.email_verification import (
    hash_token,
    send_verification_email
)

router = APIRouter(
    prefix="/api/auth",
    tags=["Authentication"]
)

logger = logging.getLogger(__name__)


@router.post("/register")
async def register_user(user: UserRegister):

    email = user.email.strip().lower()

    existing_user = await users_collection.find_one({
        "email": email
    })

    if existing_user:
        raise HTTPException(
            status_code=409,
            detail="Email already registered"
        )

    # Generate secure verification token
    token = secrets.token_urlsafe(32)
    token_hash = hash_token(token)

    now = datetime.now(timezone.utc)
    expiry = now + timedelta(minutes=30)

    user_data = {
        "name": user.name.strip(),
        "email": email,
        "password": hash_password(user.password),
        "profile_image": None,
        "role": "user",
        "status": "active",
        "is_verified": False,
        "verification_token": token_hash,
        "verification_token_expiry": expiry,
        "created_at": now,
        "last_login": None,
        "total_conversations": 0
    }

    try:
        result = await users_collection.insert_one(user_data)

    except DuplicateKeyError:
        raise HTTPException(
            status_code=409,
            detail="Email already registered"
        )

    # Send verification email
    try:
        await send_verification_email(email, token)

    except Exception:
        logger.exception("Verification email delivery failed")

        # Remove account if verification email could not be sent
        await users_collection.delete_one({
            "_id": result.inserted_id,
            "is_verified": False
        })

        raise HTTPException(
            status_code=503,
            detail="Unable to send verification email. Please try again."
        )

    return {
        "status": "success",
        "message": "Account created! Please check your email to verify your account.",
        "user_id": str(result.inserted_id)
    }