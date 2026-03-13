import uuid
from datetime import datetime, timezone
from typing import Any

import aiosqlite


async def create_transaction(
    db: aiosqlite.Connection,
    *,
    tx_type: str,
    from_account_id: str,
    to_account_id: str,
    amount: float,
    description: str,
    status: str = "success",
) -> dict[str, Any]:
    tx_id = str(uuid.uuid4())
    await db.execute(
        """
        INSERT INTO transactions (
            id, type, from_account_id, to_account_id, amount, description, status
        )
        VALUES (?, ?, ?, ?, ?, ?, ?)
        """,
        (tx_id, tx_type, from_account_id, to_account_id, amount, description, status),
    )
    created_at = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    return {
        "id": tx_id,
        "type": tx_type,
        "from_account_id": from_account_id,
        "to_account_id": to_account_id,
        "amount": amount,
        "description": description,
        "status": status,
        "created_at": created_at,
    }


async def list_history_for_user(
    db: aiosqlite.Connection, *, account_id: str, limit: int = 20
) -> list[dict[str, Any]]:
    cursor = await db.execute(
        """
        SELECT *
        FROM transactions
        WHERE from_account_id = ? OR to_account_id = ?
        ORDER BY created_at DESC
        LIMIT ?
        """,
        (account_id, account_id, limit),
    )
    rows = await cursor.fetchall()
    await cursor.close()
    return [dict(r) for r in rows]

