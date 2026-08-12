"""
Manual JWT implementation using PyJWT (djangorestframework-simplejwt is NOT used).

All token creation and verification logic lives here so it is never
duplicated across views/authentication classes.
"""
import hashlib
from datetime import datetime, timezone as dt_timezone

import jwt
from django.conf import settings
from rest_framework.exceptions import AuthenticationFailed


class TokenType:
    ACCESS = "access"
    REFRESH = "refresh"


def _now():
    return datetime.now(dt_timezone.utc)


def generate_access_token(user) -> str:
    """Create a short-lived access token. Never embed the password or PII."""
    now = _now()
    payload = {
        "user_id": user.id,
        "email": user.email,
        "role": user.role,
        "token_type": TokenType.ACCESS,
        "iat": now,
        "exp": now + settings.JWT_ACCESS_TOKEN_LIFETIME,
    }
    return jwt.encode(payload, settings.JWT_SECRET_KEY, algorithm=settings.JWT_ALGORITHM)


def generate_refresh_token(user) -> str:
    """Create a longer-lived refresh token. Minimal payload only."""
    now = _now()
    payload = {
        "user_id": user.id,
        "token_type": TokenType.REFRESH,
        "iat": now,
        "exp": now + settings.JWT_REFRESH_TOKEN_LIFETIME,
    }
    return jwt.encode(payload, settings.JWT_SECRET_KEY, algorithm=settings.JWT_ALGORITHM)


def decode_token(token: str) -> dict:
    """
    Decode + verify signature/expiration. Raises AuthenticationFailed on any
    issue so callers (views/authentication classes) don't need to catch
    PyJWT-specific exceptions themselves.
    """
    try:
        payload = jwt.decode(token, settings.JWT_SECRET_KEY, algorithms=[settings.JWT_ALGORITHM])
    except jwt.ExpiredSignatureError:
        raise AuthenticationFailed("Token has expired.")
    except jwt.InvalidTokenError:
        raise AuthenticationFailed("Invalid token.")
    return payload


def validate_token(token: str, expected_type: str) -> dict:
    """Decode a token and enforce that it is of the expected type (access/refresh)."""
    payload = decode_token(token)
    if payload.get("token_type") != expected_type:
        raise AuthenticationFailed(f"Invalid token type. Expected '{expected_type}' token.")
    return payload


def hash_token(token: str) -> str:
    """SHA-256 hash used for storing/looking-up revoked tokens without keeping the raw JWT."""
    return hashlib.sha256(token.encode("utf-8")).hexdigest()
