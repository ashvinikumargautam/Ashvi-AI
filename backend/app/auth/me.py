from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from app.auth.dependencies import get_current_user
from app.database.mongodb import users_collection


router = APIRouter(
    prefix="/api/auth",
    tags=["User Profile"]
)


# PROFILE UPDATE SCHEMA
class ProfileUpdate(BaseModel):

    name: str = Field(
        min_length=2,
        max_length=100
    )


# GET USER PROFILE
@router.get("/me")
async def get_user_profile(
    current_user: dict = Depends(get_current_user)
):

    return {
        "status": "success",
        "user": {
            "id": str(current_user["_id"]),
            "name": current_user.get("name"),
            "email": current_user.get("email"),
            "role": current_user.get("role", "user"),
            "status": current_user.get("status"),
            "profile_image": current_user.get("profile_image"),
            "is_verified": current_user.get("is_verified", False),
            "created_at": current_user.get("created_at"),
            "last_login": current_user.get("last_login"),
            "total_conversations": current_user.get(
                "total_conversations", 0
            )
        }
    }


# UPDATE USER PROFILE
@router.put("/me")
async def update_user_profile(
    profile: ProfileUpdate,
    current_user: dict = Depends(get_current_user)
):

    name = profile.name.strip()

    if len(name) < 2:
        raise HTTPException(
            status_code=400,
            detail="Name must contain at least 2 characters."
        )

    await users_collection.update_one(
        {"_id": current_user["_id"]},
        {
            "$set": {
                "name": name
            }
        }
    )

    updated_user = await users_collection.find_one(
        {"_id": current_user["_id"]},
        {"password": 0}
    )

    return {
        "status": "success",
        "message": "Profile updated successfully!",
        "user": {
            "id": str(updated_user["_id"]),
            "name": updated_user.get("name"),
            "email": updated_user.get("email"),
            "role": updated_user.get("role"),
            "status": updated_user.get("status"),
            "profile_image": updated_user.get("profile_image"),
            "is_verified": updated_user.get("is_verified", False),
            "created_at": updated_user.get("created_at"),
            "last_login": updated_user.get("last_login")
        }
    }