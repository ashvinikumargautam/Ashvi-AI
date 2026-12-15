import os
import hashlib
import logging

from datetime import datetime, timedelta, timezone
from email.message import EmailMessage

import aiosmtplib

from fastapi import APIRouter, HTTPException
from app.database.mongodb import users_collection

router = APIRouter(
    prefix="/api/auth",
    tags=["Email Verification"]
)

logger = logging.getLogger(__name__)


def hash_token(token: str):
    return hashlib.sha256(token.encode()).hexdigest()


async def send_verification_email(email: str, token: str):

    frontend_url = os.getenv(
        "FRONTEND_URL",
        "http://localhost:5173"
    ).rstrip("/")

    verification_link = (
        f"{frontend_url}/?verify_token={token}"
    )

    message = EmailMessage()

    message["From"] = os.getenv("SMTP_FROM")
    message["To"] = email
    message["Subject"] = "Verify your Ashvi AI account"

    message.set_content(
        f"""
Hello,

Thank you for registering with Ashvi AI.

Please click the link below to verify your email address:

{verification_link}

This link expires in 30 minutes.

If you did not create this account, please ignore this email.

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


@router.get("/verify-email")
async def verify_email(token: str):

    token_hash = hash_token(token)

    now = datetime.now(timezone.utc)

    # Find account with valid verification token
    user = await users_collection.find_one({
        "verification_token": token_hash,
        "verification_token_expiry": {"$gt": now}
    })

    if not user:

        raise HTTPException(
            status_code=400,
            detail="Invalid or expired verification link."
        )

    # Atomically verify the account and consume the token
    result = await users_collection.update_one(
        {
            "_id": user["_id"],
            "verification_token": token_hash,
            "verification_token_expiry": {"$gt": now},
            "is_verified": False
        },
        {
            "$set": {
                "is_verified": True,
                "verified_at": now
            },
            "$unset": {
                "verification_token": "",
                "verification_token_expiry": ""
            }
        }
    )

    if result.modified_count != 1:

        raise HTTPException(
            status_code=400,
            detail="Invalid or expired verification link."
        )

    return {
        "status": "success",
        "message": "Email verified successfully. You can now log in."
    }