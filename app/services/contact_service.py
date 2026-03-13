from typing import Any

import aiosqlite

from app.repositories import contact_repo, user_repo


async def add_contact(
    db: aiosqlite.Connection,
    *,
    user_id: str,
    contact_username: str,
    nickname: str = "",
) -> dict[str, Any]:
    contact_user = await user_repo.get_user_by_username(db, contact_username)
    if not contact_user:
        raise ValueError("User not found")
    return await contact_repo.add_contact(
        db,
        user_id=user_id,
        contact_user_id=contact_user["id"],
        nickname=nickname or "",
    )


async def remove_contact(
    db: aiosqlite.Connection, *, user_id: str, contact_id: str
) -> None:
    await contact_repo.delete_contact(db, user_id=user_id, contact_id=contact_id)


async def list_contacts(
    db: aiosqlite.Connection, *, user_id: str
) -> list[dict[str, Any]]:
    return await contact_repo.list_contacts(db, user_id=user_id)


async def list_all_users(
    db: aiosqlite.Connection, *, current_user_id: str, system_user_id: str
) -> list[dict[str, Any]]:
    users = await user_repo.list_users(db)
    return [
        u
        for u in users
        if u["id"] not in {current_user_id, system_user_id} and u["is_active"] == 1
    ]

