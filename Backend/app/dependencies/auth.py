
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials

from bson import ObjectId
import jwt

from app.core.security import decode_access_token
from app.db.mongodb import database


bearer_scheme = HTTPBearer(auto_error=False)


# GET CURRENT LOGGED-IN USER
async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme)
):

    # STEP 1: Check whether token exists
    if credentials is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required",
            headers={"WWW-Authenticate": "Bearer"}
        )

    token = credentials.credentials

    # STEP 2: Decode and verify token
    try:
        payload = decode_access_token(token)

        user_id = payload.get("sub")
        token_id = payload.get("jti")

        if not user_id or not token_id:
            raise HTTPException(
                status_code=401,
                detail="Invalid authentication token"
            )

        if not ObjectId.is_valid(user_id):
            raise HTTPException(
                status_code=401,
                detail="Invalid authentication token"
            )

    except jwt.InvalidTokenError:
        raise HTTPException(
            status_code=401,
            detail="Invalid or expired token",
            headers={"WWW-Authenticate": "Bearer"}
        )

    # STEP 3: Check whether token has been revoked
    revoked_token = await database["RevokedToken"].find_one(
        {"_id": token_id}
    )

    if revoked_token is not None:
        raise HTTPException(
            status_code=401,
            detail="Token has been revoked"
        )

    # STEP 4: Find user in MongoDB
    user = await database["User"].find_one(
        {"_id": ObjectId(user_id)}
    )

    if payload.get("ver") != user.get("token_version", 0):
        raise HTTPException(
        status_code=401,
        detail="Token is no longer valid. Please log in again."
    )

    if user is None:
        raise HTTPException(
            status_code=401,
            detail="User no longer exists"
        )

    # STEP 5: Check account status
    if not user.get("is_active", True):
        raise HTTPException(
            status_code=403,
            detail="Your account is inactive"
        )

    return user
