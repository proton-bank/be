import json
from typing import AsyncGenerator, Dict, Iterable, List

import aiosqlite

from app.agent.agent import AgentEvent, run_agent
from app.agent.context import build_title_input
from app.agent.llm_call import llm
from app.config import settings
from app.repositories import conversation_repo


async def _ensure_conversation_with_title(
    db: aiosqlite.Connection,
    *,
    user_id: str,
    conversation_id: str | None,
    first_message: str,
) -> tuple[str, str | None, Iterable[Dict[str, str]]]:
    """
    Ensure there is a conversation row and a (possibly new) title.
    Returns (conversation_id, title, initial_sse_events).
    """
    events: List[Dict[str, str]] = []

    if conversation_id:
        conv = await conversation_repo.get_conversation(db, conversation_id)
        if conv is None:
            conv = await conversation_repo.create_conversation(
                db, user_id=user_id, title=None
            )
            events.append(
                {
                    "event": "conversation_created",
                    "data": json.dumps({"conversation_id": conv["id"]}),
                }
            )
        return conv["id"], conv.get("title"), events

    # New conversation
    conv = await conversation_repo.create_conversation(
        db,
        user_id=user_id,
        title=None,
    )
    conv_id = conv["id"]
    events.append(
        {
            "event": "conversation_created",
            "data": json.dumps({"conversation_id": conv_id}),
        }
    )

    # Generate title via LLM (no tools)
    title_input = build_title_input(first_message)
    response = await llm.create(
        model=settings.OPENAI_MODEL,
        input=title_input,
        tools=None,
        tool_choice=None,
        parallel_tool_calls=None,
    )
    # Best-effort extraction: use the same helper as agent or a simple scan
    output_items = response.get("output") or []
    title_text = ""
    for item in output_items:
        if item.get("type") != "message":
            continue
        for part in item.get("content") or []:
            text_val = ""
            # part can be a plain string or an object with a nested text field,
            # depending on how the SDK structures responses.
            if isinstance(part, str):
                text_val = part.strip()
            else:
                text_obj = part.get("text")
                if isinstance(text_obj, str):
                    text_val = text_obj.strip()
                elif isinstance(text_obj, dict):
                    raw = text_obj.get("value") or ""
                    if isinstance(raw, str):
                        text_val = raw.strip()
            if text_val:
                title_text = text_val
                break
        if title_text:
            break

    if title_text:
        await conversation_repo.update_conversation_title(
            db, conversation_id=conv_id, title=title_text
        )
        events.append(
            {
                "event": "title_generated",
                "data": json.dumps(
                    {
                        "conversation_id": conv_id,
                        "title": title_text,
                    }
                ),
            }
        )

    return conv_id, title_text or None, events


async def chat_stream(
    *,
    user_id: str,
    conversation_id: str | None,
    message: str,
) -> AsyncGenerator[str, None]:
    """
    Main entry for the chat SSE endpoint.

    Yields SSE-formatted strings: "event: <event>\\ndata: <json>\\n\\n".
    """
    # Open a fresh DB connection for the whole streaming lifecycle.
    async with aiosqlite.connect(settings.DATABASE_PATH) as db:
        db.row_factory = aiosqlite.Row
        await db.execute("PRAGMA journal_mode = WAL")
        await db.execute("PRAGMA foreign_keys = ON")

        conv_id, _, initial_events = await _ensure_conversation_with_title(
            db,
            user_id=user_id,
            conversation_id=conversation_id,
            first_message=message,
        )

        # Persist user message
        seq = await conversation_repo.get_next_seq(db, conversation_id=conv_id)
        await conversation_repo.create_message(
            db,
            conversation_id=conv_id,
            seq=seq,
            role="user",
            type="message",
            content=message,
        )

        # Emit initial events (conversation_created, title_generated)
        for ev in initial_events:
            yield f"event: {ev['event']}\ndata: {ev['data']}\n\n"

        # Run agent loop
        async for agent_event in run_agent(
            db,
            user_id=user_id,
            conversation_id=conv_id,
            user_message=message,
        ):
            yield _format_sse(agent_event)


def _format_sse(agent_event: AgentEvent) -> str:
    return f"event: {agent_event.event}\ndata: {json.dumps(agent_event.data)}\n\n"
