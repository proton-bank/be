import json
from typing import Any, Dict

import aiosqlite

from app.repositories import account_repo
from app.services import (
    account_service,
    contact_service,
    faq_service,
    transaction_service,
)
from app.repositories import user_repo


async def execute_tool_call(
    db: aiosqlite.Connection,
    *,
    user_id: str,
    tool_name: str,
    arguments: Dict[str, Any],
) -> str:
    """
    Dispatch a single tool call to the appropriate service function.

    Returns a JSON string that can be stored in the messages table and
    sent back to the LLM as `function_call_output`.
    """
    try:
        if tool_name == "transfer_money":
            to_account_number = str(arguments.get("to_account_number", "")).strip()
            amount = float(arguments.get("amount", 0))
            description = str(arguments.get("description") or "")

            from_account = await account_service.get_my_account(db, user_id=user_id)
            to_account = await account_repo.get_account_by_number(
                db, account_number=to_account_number
            )
            if not to_account:
                raise ValueError("Destination account not found")

            to_owner = await user_repo.get_user_by_id(db, to_account["user_id"])

            tx = await transaction_service.transfer(
                db,
                from_account_id=from_account["id"],
                to_account_id=to_account["id"],
                amount=amount,
                description=description,
            )
            result: Any = {
                "transaction_id": tx["id"],
                "from_account_number": from_account["account_number"],
                "to_account_number": to_account_number,
                "to_full_name": to_owner["full_name"] if to_owner else "N/A",
                "amount": float(tx["amount"]),
                "description": tx.get("description", ""),
                "status": tx.get("status", "success"),
                "created_at": tx.get("created_at"),
            }

        elif tool_name == "get_transaction_history":
            limit_raw = arguments.get("limit")
            try:
                limit = int(limit_raw) if limit_raw is not None else 10
            except (TypeError, ValueError):
                limit = 10

            account = await account_service.get_my_account(db, user_id=user_id)
            history = await transaction_service.history_for_user(
                db, account_id=account["id"], limit=limit
            )
            result = [
                {
                    "id": tx["id"],
                    "type": tx["type"],
                    "from_account_id": tx["from_account_id"],
                    "to_account_id": tx["to_account_id"],
                    "amount": float(tx["amount"]),
                    "description": tx.get("description", ""),
                    "status": tx.get("status", ""),
                    "created_at": tx.get("created_at"),
                }
                for tx in history
            ]

        elif tool_name == "search_faq":
            query = str(arguments.get("query", "")).strip()
            hits = await faq_service.search_faqs(
                db,
                query=query,
                category_id=None,
                is_published=True,
                limit=5,
            )
            result = [
                {
                    "id": item["faq"]["id"],
                    "question": item["faq"]["question"],
                    "answer": item["faq"]["answer"],
                    "score": float(item["score"]),
                }
                for item in hits
            ]

        elif tool_name == "list_contacts":
            contacts = await contact_service.list_contacts(db, user_id=user_id)
            result = [
                {
                    "id": c["id"],
                    "nickname": c.get("nickname", ""),
                    "contact_user_id": c["contact_user_id"],
                    "contact_username": c.get("contact_username", ""),
                    "contact_full_name": c.get("contact_full_name", ""),
                    "contact_account_number": c.get("contact_account_number", ""),
                    "created_at": c.get("created_at"),
                }
                for c in contacts
            ]

        else:
            raise ValueError(f"Unknown tool: {tool_name}")

        return json.dumps({"ok": True, "result": result})

    except Exception as exc:  # noqa: BLE001
        return json.dumps(
            {
                "ok": False,
                "error": str(exc),
                "tool_name": tool_name,
            }
        )

