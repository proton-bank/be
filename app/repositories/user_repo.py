import uuid
from typing import Any

import aiosqlite


async def create_user(
    db: aiosqlite.Connection,
    *,
    username: str,
    full_name: str,
    pin_hash: str,
    role: str,
) -> dict[str, Any]:
    user_id = str(uuid.uuid4())
    await db.execute(
        """
        INSERT INTO users (id, username, full_name, pin_hash, role)
        VALUES (?, ?, ?, ?, ?)
        """,
        (user_id, username, full_name, pin_hash, role),
    )
    return {"id": user_id, "username": username, "full_name": full_name, "role": role}


async def get_user_by_id(db: aiosqlite.Connection, user_id: str) -> dict[str, Any] | None:
    cursor = await db.execute("SELECT * FROM users WHERE id = ?", (user_id,))
    row = await cursor.fetchone()
    await cursor.close()
    return dict(row) if row else None


async def get_user_by_username(
    db: aiosqlite.Connection, username: str
) -> dict[str, Any] | None:
    cursor = await db.execute("SELECT * FROM users WHERE username = ?", (username,))
    row = await cursor.fetchone()
    await cursor.close()
    return dict(row) if row else None


async def list_users(db: aiosqlite.Connection) -> list[dict[str, Any]]:
    cursor = await db.execute(
        """
        SELECT id, username, full_name, role, is_active, created_at
        FROM users
        ORDER BY created_at ASC
        """
    )
    rows = await cursor.fetchall()
    await cursor.close()
    return [dict(r) for r in rows]

