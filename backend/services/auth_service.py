"""
Authentication service.

* Passwords are hashed with bcrypt. Plaintext is never stored or logged.
* Sessions are stateless JWTs signed with JWT_SECRET.
"""

from __future__ import annotations

import logging
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, Optional

import bcrypt
import jwt

from .. import config, database

logger = logging.getLogger(__name__)

_BCRYPT_ROUNDS = 12
_BCRYPT_MAX_BYTES = 72  # bcrypt truncates beyond this


class AuthError(Exception):
    """Raised for any authentication failure."""


class EmailAlreadyRegistered(AuthError):
    pass


# ----------------------------------------------------------
# Password hashing
# ----------------------------------------------------------


def hash_password(password: str) -> str:
    payload = password.encode("utf-8")[:_BCRYPT_MAX_BYTES]
    return bcrypt.hashpw(payload, bcrypt.gensalt(rounds=_BCRYPT_ROUNDS)).decode("utf-8")


def verify_password(password: str, password_hash: str) -> bool:
    try:
        payload = password.encode("utf-8")[:_BCRYPT_MAX_BYTES]
        return bcrypt.checkpw(payload, password_hash.encode("utf-8"))
    except (ValueError, TypeError):
        return False


# ----------------------------------------------------------
# JWT
# ----------------------------------------------------------


def create_access_token(user_id: int, email: str) -> tuple[str, int]:
    if not config.JWT_SECRET:
        raise AuthError(
            "JWT_SECRET is not configured. Set it in your .env file before starting the server."
        )

    expires_seconds = config.JWT_EXPIRE_MINUTES * 60
    now = datetime.now(timezone.utc)
    payload = {
        "sub": str(user_id),
        "email": email,
        "iat": int(now.timestamp()),
        "exp": int((now + timedelta(seconds=expires_seconds)).timestamp()),
    }
    token = jwt.encode(payload, config.JWT_SECRET, algorithm=config.JWT_ALGORITHM)
    return token, expires_seconds


def decode_access_token(token: str) -> Dict[str, Any]:
    if not config.JWT_SECRET:
        raise AuthError("JWT_SECRET is not configured.")
    try:
        return jwt.decode(token, config.JWT_SECRET, algorithms=[config.JWT_ALGORITHM])
    except jwt.ExpiredSignatureError as exc:
        raise AuthError("Your session has expired. Please sign in again.") from exc
    except jwt.InvalidTokenError as exc:
        raise AuthError("Invalid authentication token.") from exc


# ----------------------------------------------------------
# User operations
# ----------------------------------------------------------


def _public_user(row: Dict[str, Any]) -> Dict[str, Any]:
    return {
        "user_id": row["user_id"],
        "full_name": row["full_name"],
        "email": row["email"],
        "phone": row.get("phone"),
        "created_at": row.get("created_at"),
    }


def create_user(full_name: str, email: str, phone: Optional[str], password: str) -> Dict[str, Any]:
    email = email.strip().lower()

    existing = database.query_one(
        "SELECT user_id FROM users WHERE email = %s", (email,)
    )
    if existing:
        raise EmailAlreadyRegistered("An account with this email already exists.")

    user_id = database.execute(
        """
        INSERT INTO users (full_name, email, phone, password_hash)
        VALUES (%s, %s, %s, %s)
        """,
        (full_name.strip(), email, phone, hash_password(password)),
    )

    row = database.query_one(
        "SELECT user_id, full_name, email, phone, created_at FROM users WHERE user_id = %s",
        (user_id,),
    )
    return _public_user(row)


def authenticate(email: str, password: str) -> Dict[str, Any]:
    email = email.strip().lower()

    row = database.query_one(
        """
        SELECT user_id, full_name, email, phone, password_hash, account_status, created_at
        FROM users WHERE email = %s
        """,
        (email,),
    )

    # Same message for unknown email and wrong password: no account enumeration.
    if not row or not verify_password(password, row["password_hash"]):
        raise AuthError("Invalid email or password.")

    if row.get("account_status") != "active":
        raise AuthError("This account is not active. Please contact support.")

    return _public_user(row)


def get_user(user_id: int) -> Optional[Dict[str, Any]]:
    row = database.query_one(
        "SELECT user_id, full_name, email, phone, created_at, account_status FROM users WHERE user_id = %s",
        (user_id,),
    )
    if not row or row.get("account_status") != "active":
        return None
    return _public_user(row)
