from typing import Any

import aiosqlite

from app.config import settings
from app.repositories import account_repo, transaction_repo


async def _execute_transaction(
    db: aiosqlite.Connection,
    *,
    tx_type: str,
    from_account_id: str,
    to_account_id: str,
    amount: float,
    description: str = "",
) -> dict[str, Any]:
    if amount <= 0:
        raise ValueError("Amount must be positive")

    async with db.execute("BEGIN") as _:
        from_account = await account_repo.get_account_by_id(db, from_account_id)
        to_account = await account_repo.get_account_by_id(db, to_account_id)
        if not from_account or not to_account:
            raise ValueError("Account not found")

        if float(from_account["balance"]) < amount:
            raise ValueError("Insufficient balance")

        new_from_balance = float(from_account["balance"]) - amount
        new_to_balance = float(to_account["balance"]) + amount

        await account_repo.update_balance(
            db, account_id=from_account_id, new_balance=new_from_balance
        )
        await account_repo.update_balance(
            db, account_id=to_account_id, new_balance=new_to_balance
        )

        tx = await transaction_repo.create_transaction(
            db,
            tx_type=tx_type,
            from_account_id=from_account_id,
            to_account_id=to_account_id,
            amount=amount,
            description=description or "",
            status="success",
        )

    await db.commit()
    return tx


async def deposit(
    db: aiosqlite.Connection, *, user_account_id: str, amount: float, description: str = ""
) -> dict[str, Any]:
    return await _execute_transaction(
        db,
        tx_type="deposit",
        from_account_id=settings.SYSTEM_ACCOUNT_ID,
        to_account_id=user_account_id,
        amount=amount,
        description=description,
    )


async def withdraw(
    db: aiosqlite.Connection, *, user_account_id: str, amount: float, description: str = ""
) -> dict[str, Any]:
    return await _execute_transaction(
        db,
        tx_type="withdrawal",
        from_account_id=user_account_id,
        to_account_id=settings.SYSTEM_ACCOUNT_ID,
        amount=amount,
        description=description,
    )


async def transfer(
    db: aiosqlite.Connection,
    *,
    from_account_id: str,
    to_account_id: str,
    amount: float,
    description: str = "",
) -> dict[str, Any]:
    return await _execute_transaction(
        db,
        tx_type="transfer",
        from_account_id=from_account_id,
        to_account_id=to_account_id,
        amount=amount,
        description=description,
    )


async def history_for_user(
    db: aiosqlite.Connection, *, account_id: str, limit: int = 20
) -> list[dict[str, Any]]:
    return await transaction_repo.list_history_for_user(
        db, account_id=account_id, limit=limit
    )

