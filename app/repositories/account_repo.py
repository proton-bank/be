import uuid
from typing import Any

import aiosqlite


async def create_account(
    db: aiosqlite.Connection,
    *,
    user_id: str,
    account_number: str,
    initial_balance: float = 0.0,
    currency: str = "VND",
) -> dict[str, Any]:
    account_id = str(uuid.uuid4())
    await db.execute(
        """
        INSERT INTO accounts (id, user_id, account_number, balance, currency)
        VALUES (?, ?, ?, ?, ?)
        """,
        (account_id, user_id, account_number, initial_balance, currency),
    )
    return {
        "id": account_id,
        "user_id": user_id,
        "account_number": account_number,
        "balance": initial_balance,
        "currency": currency,
    }


async def get_account_by_id(
    db: aiosqlite.Connection, account_id: str
) -> dict[str, Any] | None:
    cursor = await db.execute("SELECT * FROM accounts WHERE id = ?", (account_id,))
    row = await cursor.fetchone()
    await cursor.close()
    return dict(row) if row else None


async def get_account_by_user_id(
    db: aiosqlite.Connection, user_id: str
) -> dict[str, Any] | None:
    cursor = await db.execute(
        "SELECT * FROM accounts WHERE user_id = ? ORDER BY created_at ASC LIMIT 1",
        (user_id,),
    )
    row = await cursor.fetchone()
    await cursor.close()
    return dict(row) if row else None


async def get_account_by_number(
    db: aiosqlite.Connection, account_number: str
) -> dict[str, Any] | None:
    cursor = await db.execute(
        "SELECT * FROM accounts WHERE account_number = ?", (account_number,)
    )
    row = await cursor.fetchone()
    await cursor.close()
    return dict(row) if row else None


async def update_balance(
    db: aiosqlite.Connection, *, account_id: str, new_balance: float
) -> None:
    await db.execute(
        "UPDATE accounts SET balance = ? WHERE id = ?", (new_balance, account_id)
    )


async def get_system_balance(db: aiosqlite.Connection, system_account_id: str) -> float:
    cursor = await db.execute(
        "SELECT balance FROM accounts WHERE id = ?", (system_account_id,)
    )
    row = await cursor.fetchone()
    await cursor.close()
    return float(row["balance"]) if row else 0.0

