from typing import Any

import aiosqlite

from app.config import settings
from app.repositories import account_repo, user_repo


async def get_my_account(db: aiosqlite.Connection, *, user_id: str) -> dict[str, Any]:
    account = await account_repo.get_account_by_user_id(db, user_id)
    if not account:
        raise ValueError("Account not found")
    return account


async def get_account_by_number(
    db: aiosqlite.Connection, *, account_number: str
) -> dict[str, Any]:
    account = await account_repo.get_account_by_number(db, account_number)
    if not account:
        raise ValueError("Account not found")
    return account


async def lookup_account_by_number(
    db: aiosqlite.Connection, *, account_number: str
) -> dict[str, Any]:
    account = await account_repo.get_account_by_number(db, account_number)
    if not account:
        raise ValueError("Account not found")
    user = await user_repo.get_user_by_id(db, account["user_id"])
    if not user:
        raise ValueError("User not found")
    return {
        "account_number": account["account_number"],
        "full_name": user["full_name"],
        "username": user["username"],
    }


async def get_system_balance(db: aiosqlite.Connection) -> float:
    return await account_repo.get_system_balance(db, settings.SYSTEM_ACCOUNT_ID)

