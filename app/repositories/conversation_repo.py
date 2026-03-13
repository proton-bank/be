import time
import uuid
from typing import Any, Dict, List

import aiosqlite


def _now_iso() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


async def create_conversation(
    db: aiosqlite.Connection,
    *,
    user_id: str,
    title: str | None = None,
) -> Dict[str, Any]:
    conv_id = str(uuid.uuid4())
    now = _now_iso()
    await db.execute(
        """
        INSERT INTO conversations (id, user_id, title, created_at, updated_at)
        VALUES (?, ?, ?, ?, ?)
        """,
        (conv_id, user_id, title, now, now),
    )
    await db.commit()
    return {"id": conv_id, "user_id": user_id, "title": title, "created_at": now, "updated_at": now}


async def get_conversation(
    db: aiosqlite.Connection, conversation_id: str
) -> Dict[str, Any] | None:
    cursor = await db.execute(
        "SELECT * FROM conversations WHERE id = ?", (conversation_id,)
    )
    row = await cursor.fetchone()
    await cursor.close()
    return dict(row) if row else None


async def update_conversation_title(
    db: aiosqlite.Connection, *, conversation_id: str, title: str
) -> None:
    now = _now_iso()
    await db.execute(
        """
        UPDATE conversations
        SET title = ?, updated_at = ?
        WHERE id = ?
        """,
        (title, now, conversation_id),
    )
    await db.commit()


async def touch_conversation(db: aiosqlite.Connection, *, conversation_id: str) -> None:
    now = _now_iso()
    await db.execute(
        "UPDATE conversations SET updated_at = ? WHERE id = ?", (now, conversation_id)
    )
    await db.commit()


async def list_conversations(
    db: aiosqlite.Connection, *, user_id: str
) -> List[Dict[str, Any]]:
    cursor = await db.execute(
        """
        SELECT id, user_id, title, created_at, updated_at
        FROM conversations
        WHERE user_id = ?
        ORDER BY updated_at DESC
        """,
        (user_id,),
    )
    rows = await cursor.fetchall()
    await cursor.close()
    return [dict(r) for r in rows]


async def get_next_seq(
    db: aiosqlite.Connection, *, conversation_id: str
) -> int:
    cursor = await db.execute(
        "SELECT COALESCE(MAX(seq), 0) + 1 AS next_seq FROM messages WHERE conversation_id = ?",
        (conversation_id,),
    )
    row = await cursor.fetchone()
    await cursor.close()
    return int(row["next_seq"])


async def create_message(
    db: aiosqlite.Connection,
    *,
    conversation_id: str,
    seq: int,
    role: str,
    type: str,
    content: str | None = None,
    metadata: str | None = None,
    reasoning_summary: str | None = None,
    call_id: str | None = None,
    function_name: str | None = None,
    function_arguments: str | None = None,
    function_output: str | None = None,
    web_search_action: str | None = None,
    status: str | None = None,
) -> Dict[str, Any]:
    msg_id = str(uuid.uuid4())
    now = _now_iso()
    await db.execute(
        """
        INSERT INTO messages (
            id, conversation_id, seq,
            role, type,
            content, metadata, reasoning_summary,
            call_id, function_name, function_arguments, function_output,
            web_search_action,
            status,
            created_at, updated_at
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            msg_id,
            conversation_id,
            seq,
            role,
            type,
            content,
            metadata,
            reasoning_summary,
            call_id,
            function_name,
            function_arguments,
            function_output,
            web_search_action,
            status,
            now,
            now,
        ),
    )
    await db.commit()
    return {
        "id": msg_id,
        "conversation_id": conversation_id,
        "seq": seq,
        "role": role,
        "type": type,
        "content": content,
        "metadata": metadata,
        "reasoning_summary": reasoning_summary,
        "call_id": call_id,
        "function_name": function_name,
        "function_arguments": function_arguments,
        "function_output": function_output,
        "web_search_action": web_search_action,
        "status": status,
        "created_at": now,
        "updated_at": now,
    }


async def get_messages(
    db: aiosqlite.Connection, *, conversation_id: str
) -> List[Dict[str, Any]]:
    cursor = await db.execute(
        """
        SELECT *
        FROM messages
        WHERE conversation_id = ?
        ORDER BY seq ASC
        """,
        (conversation_id,),
    )
    rows = await cursor.fetchall()
    await cursor.close()
    return [dict(r) for r in rows]


async def create_openai_response(
    db: aiosqlite.Connection,
    *,
    conversation_id: str,
    model: str,
    response_id: str | None,
    usage: Dict[str, Any] | None,
    latency_ms: int | None,
    status: str,
    error: str | None = None,
) -> Dict[str, Any]:
    """
    Track a single OpenAI API call in the openai_responses table.
    """
    row_id = str(uuid.uuid4())

    usage = usage or {}
    input_tokens = int(usage.get("input_tokens") or 0)
    cached_tokens = int(usage.get("cached_tokens") or 0)
    output_tokens = int(usage.get("output_tokens") or 0)
    reasoning_tokens = int(usage.get("reasoning_tokens") or 0)
    total_tokens = int(usage.get("total_tokens") or 0)

    await db.execute(
        """
        INSERT INTO openai_responses (
            id,
            conversation_id,
            response_id,
            model,
            input_tokens,
            cached_tokens,
            output_tokens,
            reasoning_tokens,
            total_tokens,
            input_cost,
            output_cost,
            total_cost,
            latency_ms,
            status,
            error,
            created_at
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 0, 0, 0, ?, ?, ?, ?)
        """,
        (
            row_id,
            conversation_id,
            response_id,
            model,
            input_tokens,
            cached_tokens,
            output_tokens,
            reasoning_tokens,
            total_tokens,
            latency_ms,
            status,
            error,
            _now_iso(),
        ),
    )
    await db.commit()
    return {
        "id": row_id,
        "conversation_id": conversation_id,
        "response_id": response_id,
        "model": model,
        "input_tokens": input_tokens,
        "cached_tokens": cached_tokens,
        "output_tokens": output_tokens,
        "reasoning_tokens": reasoning_tokens,
        "total_tokens": total_tokens,
        "latency_ms": latency_ms,
        "status": status,
        "error": error,
    }

