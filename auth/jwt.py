# Loads environment configuration and requires SHOPNEST_JWT_SECRET at import. Uses HS256
# and a 60-minute lifetime.

import os

import jwt
from datetime import datetime, timedelta, timezone
from dotenv import load_dotenv


load_dotenv()

SECRET_KEY = os.getenv("SHOPNEST_JWT_SECRET")

if not SECRET_KEY:
    raise RuntimeError("SHOPNEST_JWT_SECRET is not configured")

ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60


# Calculate expiry using UTC now plus 60 minutes. Build claims sub (string user ID),
# role_id, role_name and exp, then sign using PyJWT and the configured secret. Return the
# encoded token to user_service. JWT is signed, not encrypted.
def create_access_token(user_id, role_id, role_name):
    expire = datetime.now(timezone.utc) + timedelta(
        minutes=ACCESS_TOKEN_EXPIRE_MINUTES
    )

    payload = {
        "sub": str(user_id),
        "role_id": role_id,
        "role_name": role_name,
        "exp": expire
    }

    return jwt.encode(
        payload,
        SECRET_KEY,
        algorithm=ALGORITHM
    )


# Verify signature and expiry using PyJWT with HS256 explicitly allowed. Return
# succeed/data on success; distinguish expired tokens from other invalid tokens with
# succeed/message. Used by request context and customer session validation.
def decode_access_token(token: str):
    try:
        payload = jwt.decode(
            token,
            SECRET_KEY,
            algorithms=[ALGORITHM]
        )

        return {
            "succeed": True,
            "data": payload
        }

    except jwt.ExpiredSignatureError:
        return {
            "succeed": False,
            "message": "Token has expired"
        }

    except jwt.InvalidTokenError:
        return {
            "succeed": False,
            "message": "Invalid token"
        }