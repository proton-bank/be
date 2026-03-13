import uuid
from typing import Any

import aiosqlite


async def add_contact(
    db: aiosqlite.Connection,
    *,
    user_id: str,
    contact_user_id: str,
    nickname: str = "",
) -> dict[str, Any]:
    contact_id = str(uuid.uuid4())
    await db.execute(
        """
        INSERT OR IGNORE INTO contacts (id, user_id, contact_user_id, nickname)
        VALUES (?, ?, ?, ?)
        """,
        (contact_id, user_id, contact_user_id, nickname),
    )
    await db.commit()
    return {
        "id": contact_id,
        "user_id": user_id,
        "contact_user_id": contact_user_id,
        "nickname": nickname,
    }


async def delete_contact(db: aiosqlite.Connection, *, user_id: str, contact_id: str) -> None:
    await db.execute(
        "DELETE FROM contacts WHERE id = ? AND user_id = ?", (contact_id, user_id)
    )
    await db.commit()


async def list_contacts(db: aiosqlite.Connection, *, user_id: str) -> list[dict[str, Any]]:
    cursor = await db.execute(
        """
        SELECT
            c.id,
            c.user_id,
            c.contact_user_id,
            c.nickname,
            c.created_at,
            u.username   AS contact_username,
            u.full_name  AS contact_full_name,
            a.account_number AS contact_account_number
        FROM contacts c
        JOIN users u ON u.id = c.contact_user_id
        LEFT JOIN accounts a ON a.user_id = u.id
        WHERE c.user_id = ?
        ORDER BY c.created_at ASC
        """,
        (user_id,),
    )
    rows = await cursor.fetchall()
    await cursor.close()
    return [dict(r) for r in rows]

