from datetime import datetime, timedelta, timezone
from typing import Any

import aiosqlite
import jwt
from passlib.context import CryptContext

from app.config import settings
from app.repositories import user_repo, account_repo

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def _hash_pin(pin: str) -> str:
    return pwd_context.hash(pin)


def _verify_pin(plain_pin: str, hashed_pin: str) -> bool:
    return pwd_context.verify(plain_pin, hashed_pin)


def _create_access_token(*, user_id: str, username: str, role: str) -> str:
    now = datetime.now(timezone.utc)
    exp_ts = int((now + timedelta(days=30)).timestamp())
    payload = {
        "sub": user_id,
        "username": username,
        "role": role,
        "iat": int(now.timestamp()),
        "exp": exp_ts,
    }
    return jwt.encode(payload, settings.JWT_SECRET, algorithm=settings.JWT_ALGORITHM)


async def signup(
    db: aiosqlite.Connection,
    *,
    username: str,
    full_name: str,
    pin: str,
    role: str,
) -> dict[str, Any]:
    existing = await user_repo.get_user_by_username(db, username)
    if existing:
        raise ValueError("Username already exists")

    pin_hash = _hash_pin(pin)
    user = await user_repo.create_user(
        db,
        username=username,
        full_name=full_name,
        pin_hash=pin_hash,
        role=role,
    )

    # simple 10-digit account number
    account_number = str(int(datetime.now(timezone.utc).timestamp() * 1000))[-10:]
    await account_repo.create_account(
        db,
        user_id=user["id"],
        account_number=account_number,
        initial_balance=0.0,
    )
    await db.commit()

    return user


async def login(
    db: aiosqlite.Connection,
    *,
    username: str,
    pin: str,
) -> str:
    user = await user_repo.get_user_by_username(db, username)
    if not user or not _verify_pin(pin, user["pin_hash"]):
        raise ValueError("Invalid credentials")

    return _create_access_token(
        user_id=user["id"], username=user["username"], role=user["role"]
    )


def decode_token(token: str) -> dict[str, Any]:
    try:
        payload = jwt.decode(
            token, settings.JWT_SECRET, algorithms=[settings.JWT_ALGORITHM]
        )
    except jwt.PyJWTError as exc:
        raise ValueError("Invalid token") from exc
    return payload

