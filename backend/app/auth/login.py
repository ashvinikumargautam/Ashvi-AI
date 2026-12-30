import os
import jwt

from pathlib import Path
from datetime import datetime, timedelta, timezone
from dotenv import load_dotenv

from fastapi import APIRouter, HTTPException

from app.database.mongodb import users_collection
from app.auth.schemas import UserLogin
from app.auth.security import verify_password


# Locate backend/.env
BASE_DIR = Path(__file__).resolve().parents[2]
ENV_PATH = BASE_DIR / ".env"

load_dotenv(dotenv_path=ENV_PATH, override=False)


# JWT Configuration
JWT_SECRET_KEY = os.getenv("JWT_SECRET_KEY")
JWT_ALGORITHM = os.getenv("JWT_ALGORITHM", "HS256")

ACCESS_TOKEN_EXPIRE_MINUTES = int(
    os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "30")
)

if not JWT_SECRET_KEY:
    raise RuntimeError(
        f"JWT_SECRET_KEY not found. Check your .env file: {ENV_PATH}"
    )


router = APIRouter(
    prefix="/api/auth",
    tags=["Authentication"]
)


# Generate JWT Token
def create_access_token(data: dict):

    to_encode = data.copy()

    expire = datetime.now(timezone.utc) + timedelta(
        minutes=ACCESS_TOKEN_EXPIRE_MINUTES
    )

    to_encode.update({"exp": expire})

    return jwt.encode(
        to_encode,
        JWT_SECRET_KEY,
        algorithm=JWT_ALGORITHM
    )


# Login API
@router.post("/login")
async def login_user(user: UserLogin):

    email = user.email.strip().lower()

    db_user = await users_collection.find_one({
        "email": email
    })

    if not db_user:
        raise HTTPException(
            status_code=401,
            detail="Invalid email or password"
        )

    # Verify password
    if not verify_password(
        user.password,
        db_user["password"]
    ):
        raise HTTPException(
            status_code=401,
            detail="Invalid email or password"
        )

    # Check account status
    if db_user.get("status") != "active":
        raise HTTPException(
            status_code=403,
            detail="Your account is inactive"
        )

    # Check email verification
    if db_user.get("is_verified") is not True:
        raise HTTPException(
            status_code=403,
            detail="Please verify your email before logging in."
        )

    # Update last login
    now = datetime.now(timezone.utc)

    await users_collection.update_one(
        {"_id": db_user["_id"]},
        {"$set": {"last_login": now}}
    )

    # Generate JWT
    access_token = create_access_token({
        "sub": str(db_user["_id"]),
        "email": db_user["email"],
        "role": db_user.get("role", "user")
    })

    return {
        "status": "success",
        "message": "Login successful",
        "access_token": access_token,
        "token_type": "bearer",
        "user": {
            "name": db_user["name"],
            "email": db_user["email"],
            "role": db_user.get("role", "user")
        }
    }