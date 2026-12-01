
import bcrypt
import jwt
import secrets

from datetime import datetime, timedelta, timezone

from app.core.config import settings


# 1. HASH PASSWORD
def hash_password(password: str) -> str:

    password_bytes = password.encode("utf-8")

    if len(password_bytes) > 72:
        raise ValueError("Password cannot exceed 72 UTF-8 bytes")

    hashed = bcrypt.hashpw(
        password_bytes,
        bcrypt.gensalt()
    )

    return hashed.decode("utf-8")


# 2. VERIFY PASSWORD
def verify_password(
    plain_password: str,
    hashed_password: str
) -> bool:

    password_bytes = plain_password.encode("utf-8")

    if len(password_bytes) > 72:
        return False

    try:
        return bcrypt.checkpw(
            password_bytes,
            hashed_password.encode("utf-8")
        )
    except (ValueError, TypeError):
        return False


# 3. GENERATE JWT ACCESS TOKEN
def create_access_token(user_id: str, token_version: int = 0):

    expires_at = datetime.now(timezone.utc) + timedelta(
        minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES
    )

    token_id = secrets.token_urlsafe(16)

    payload = {
        "sub": user_id,
        "jti": token_id,
        "ver": token_version,
        "exp": expires_at,
        "iat": datetime.now(timezone.utc)
    }

    token = jwt.encode(
        payload,
        settings.SECRET_KEY,
        algorithm=settings.ALGORITHM
    )

    return {
        "access_token": token,
        "token_type": "bearer",
        "expires_at": expires_at,
        "token_id": token_id
    }

# 4. VERIFY JWT ACCESS TOKEN
def decode_access_token(token: str):

    payload = jwt.decode(
        token,
        settings.SECRET_KEY,
        algorithms=[settings.ALGORITHM]
    )

    return payload
