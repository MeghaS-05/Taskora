
from datetime import datetime, timezone

from fastapi import APIRouter, HTTPException, Depends, status
from bson import ObjectId
from pymongo.errors import DuplicateKeyError
import jwt

from app.db.mongodb import database
from app.schemas.user import (
    UserCreate,
    UserLogin,
    UserProfileUpdate,
    PasswordChange
)
from app.core.security import (
    hash_password,
    verify_password,
    create_access_token,
    decode_access_token
)
from app.dependencies.auth import get_current_user

from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials

bearer_scheme = HTTPBearer(auto_error=False)

router = APIRouter(
    prefix="/auth",
    tags=["Authentication"]
)


# HELPER: Convert MongoDB user into a safe response
def serialize_user(user):

    return {
        "id": str(user["_id"]),
        "name": user["name"],
        "email": user["email"]
    }


# 1. REGISTER USER - POST
@router.post(
    "/register",
    status_code=status.HTTP_201_CREATED
)
async def register_user(user: UserCreate):

    email = str(user.email).lower().strip()

    # Check whether email already exists
    existing_user = await database["User"].find_one(
        {"email": email}
    )

    if existing_user:
        raise HTTPException(
            status_code=409,
            detail="Email is already registered"
        )

    # Hash password
    hashed_password = hash_password(user.password)

    user_data = {
        "name": user.name.strip(),
        "email": email,
        "hashed_password": hashed_password,
        "is_active": True,
        "created_at": datetime.now(timezone.utc),
        "token_version":0
    }

    try:
        result = await database["User"].insert_one(user_data)
    except DuplicateKeyError:
        raise HTTPException(
            status_code=409,
            detail="Email is already registered"
        )

    # Fetch newly created user
    new_user = await database["User"].find_one(
        {"_id": result.inserted_id}
    )

    return {
        "message": "User registered successfully!",
        "user": serialize_user(new_user)
    }


# 2. LOGIN USER - POST
@router.post("/login")
async def login_user(user: UserLogin):

    email = str(user.email).lower().strip()

    # Find user by email
    existing_user = await database["User"].find_one(
        {"email": email}
    )

    if existing_user is None:
        raise HTTPException(
            status_code=401,
            detail="Invalid email or password"
        )

    # Check account status
    if not existing_user.get("is_active", True):
        raise HTTPException(
            status_code=403,
            detail="Your account is inactive"
        )

    # Verify password
    password_is_valid = verify_password(
        user.password,
        existing_user["hashed_password"]
    )

    if not password_is_valid:
        raise HTTPException(
            status_code=401,
            detail="Invalid email or password"
        )

    # Generate JWT
    token_data = create_access_token(
        str(existing_user["_id"]),
        existing_user.get("token_version",0)
    )

    return {
        "message": "Login successful!",
        "access_token": token_data["access_token"],
        "token_type": token_data["token_type"],
        "expires_at": token_data["expires_at"]
    }


# 3. GET CURRENT USER - GET
@router.get("/me")
async def get_my_profile(
    current_user: dict = Depends(get_current_user)
):

    return {
        "user": serialize_user(current_user)
    }


# 4. UPDATE USER PROFILE - PATCH
@router.patch("/me")
async def update_my_profile(
    profile: UserProfileUpdate,
    current_user: dict = Depends(get_current_user)
):

    await database["User"].update_one(
        {"_id": current_user["_id"]},
        {
            "$set": {
                "name": profile.name.strip()
            }
        }
    )

    updated_user = await database["User"].find_one(
        {"_id": current_user["_id"]}
    )

    return {
        "message": "Profile updated successfully!",
        "user": serialize_user(updated_user)
    }


# 5. CHANGE PASSWORD - PATCH
@router.patch("/change-password")
async def change_password(
    password_data: PasswordChange,
    current_user: dict = Depends(get_current_user)
):

    # Verify current password
    if not verify_password(
        password_data.current_password,
        current_user["hashed_password"]
    ):
        raise HTTPException(
            status_code=400,
            detail="Current password is incorrect"
        )

    # Prevent using the same password again
    if verify_password(
        password_data.new_password,
        current_user["hashed_password"]
    ):
        raise HTTPException(
            status_code=400,
            detail="New password must be different"
        )

    # Hash new password
    new_hashed_password = hash_password(
        password_data.new_password
    )

    await database["User"].update_one(
        {"_id": current_user["_id"]},
        {
            "$set": {
                "hashed_password": new_hashed_password,
                "password_changed_at": datetime.now(timezone.utc)
            },
            "$inc":{
                "token_version":1
            }
        }
    )

    # Revoke all existing tokens for this user
    # This prevents previously issued tokens being reused.
    expires_at = datetime.now(timezone.utc)

    await database["RevokedToken"].update_many(
        {"user_id": str(current_user["_id"])},
        {"$set": {"expires_at": expires_at}}
    )

    return {
        "message": "Password changed successfully. Please log in again."
    }




# 6. LOGOUT USER - POST
@router.post("/logout")
async def logout_user(
    credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme)
):

    if credentials is None:
        raise HTTPException(
            status_code=401,
            detail="Authentication required"
        )

    try:
        payload = decode_access_token(credentials.credentials)
    except jwt.InvalidTokenError:
        raise HTTPException(
            status_code=401,
            detail="Invalid or expired token"
        )

    token_id = payload.get("jti")
    user_id = payload.get("sub")
    expires_at = payload.get("exp")

    if not token_id or not user_id or not expires_at:
        raise HTTPException(
            status_code=401,
            detail="Invalid authentication token"
        )

    await database["RevokedToken"].update_one(
        {"_id": token_id},
        {
            "$setOnInsert": {
                "user_id": user_id,
                "expires_at": datetime.fromtimestamp(
                    expires_at,
                    tz=timezone.utc
                )
            }
        },
        upsert=True
    )

    return {
        "message": "Logout successful!"
    }
