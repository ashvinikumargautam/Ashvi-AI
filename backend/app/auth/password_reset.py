import os
import secrets
import hashlib
import logging

from datetime import datetime, timedelta, timezone
from email.message import EmailMessage

import aiosmtplib

from fastapi import APIRouter, HTTPException
from app.database.mongodb import users_collection
from app.auth.schemas import (
    ForgotPasswordRequest,
    ResetPasswordRequest
)
from app.auth.security import hash_password

router = APIRouter(prefix="/api/auth", tags=["Authentication"])

logger = logging.getLogger(__name__)


def hash_token(token: str):
    return hashlib.sha256(token.encode()).hexdigest()


async def send_reset_email(email: str, token: str):

    frontend_url = os.getenv(
        "FRONTEND_URL",
        "http://localhost:5173"
    ).rstrip("/")

    reset_link = f"{frontend_url}/?reset_token={token}"

    message = EmailMessage()

    message["From"] = os.getenv("SMTP_FROM")
    message["To"] = email
    message["Subject"] = "Reset your Ashvi AI password"

    message.set_content(
        f"""
Hello,

We received a request to reset your Ashvi AI password.

Click the link below to reset your password:

{reset_link}

This link expires in 30 minutes.

If you did not request this, please ignore this email.

Ashvi AI Team
"""
    )

    await aiosmtplib.send(
        message,
        hostname=os.getenv("SMTP_HOST"),
        port=int(os.getenv("SMTP_PORT", "587")),
        username=os.getenv("SMTP_USERNAME"),
        password=os.getenv("SMTP_PASSWORD"),
        start_tls=True
    )


@router.post("/forgot-password")
async def forgot_password(data: ForgotPasswordRequest):

    email = data.email.strip().lower()

    user = await users_collection.find_one({
        "email": email
    })

    # Generic response prevents revealing whether an account exists.
    response = {
        "status": "success",
        "message": (
            "If an account exists with this email, "
            "a password reset link will be sent."
        )
    }

    if not user:
        return response

    token = secrets.token_urlsafe(32)

    token_hash = hash_token(token)

    expiry = datetime.now(timezone.utc) + timedelta(minutes=30)

    await users_collection.update_one(
        {"_id": user["_id"]},
        {
            "$set": {
                "reset_token": token_hash,
                "reset_token_expiry": expiry
            }
        }
    )

    try:
        await send_reset_email(email, token)

    except Exception:
        logger.exception("Password reset email delivery failed")

        # Invalidate the token if delivery failed.
        await users_collection.update_one(
            {"_id": user["_id"]},
            {
                "$unset": {
                    "reset_token": "",
                    "reset_token_expiry": ""
                }
            }
        )

        raise HTTPException(
            status_code=503,
            detail="Unable to send reset email. Please try again later."
        )

    return response


@router.post("/reset-password")
async def reset_password(data: ResetPasswordRequest):

    token_hash = hash_token(data.token)

    now = datetime.now(timezone.utc)

    user = await users_collection.find_one({
        "reset_token": token_hash,
        "reset_token_expiry": {"$gt": now}
    })

    if not user:
        raise HTTPException(
            status_code=400,
            detail="Invalid or expired reset link."
        )

    await users_collection.update_one(
        {
            "_id": user["_id"],
            "reset_token": token_hash
        },
        {
            "$set": {
                "password": hash_password(data.new_password)
            },
            "$unset": {
                "reset_token": "",
                "reset_token_expiry": ""
            }
        }
    )

    return {
        "status": "success",
        "message": "Password reset successfully. Please log in."
    }