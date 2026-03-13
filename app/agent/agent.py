from __future__ import annotations

import json
import time
from dataclasses import dataclass
from typing import Any, AsyncGenerator, Dict, List

import aiosqlite

from app.agent.context import build_context
from app.agent.llm_call import llm
from app.agent.tool_executor import execute_tool_call
from app.agent.tools import AGENT_TOOLS
from app.config import settings
from app.repositories import conversation_repo


@dataclass
class AgentEvent:
    event: str
    data: Dict[str, Any]


def _extract_output_items(response: Dict[str, Any]) -> List[Dict[str, Any]]:
    """
    Extract output items from a Responses API response dict.
    """
    return list(response.get("output") or [])


def _extract_text_from_response(response: Dict[str, Any]) -> str:
    """
    Extract plain text from a Responses API response dict.
    """
    output_items = _extract_output_items(response)
    texts: List[str] = []
    for item in output_items:
        if item.get("type") != "message":
            continue
        for part in item.get("content") or []:
            value = ""
            # `part` can be a plain string or an object with a nested text field,
            # depending on how the SDK structures responses.
            if isinstance(part, str):
                value = part.strip()
            else:
                text_obj = part.get("text")
                if isinstance(text_obj, str):
                    value = text_obj.strip()
                elif isinstance(text_obj, dict):
                    raw = text_obj.get("value") or ""
                    if isinstance(raw, str):
                        value = raw.strip()
            if value:
                texts.append(value)
    return "\n".join(texts).strip()


def _extract_function_calls(response: Dict[str, Any]) -> List[Dict[str, Any]]:
    """
    Extract all function_call output items from a Responses API response dict.
    """
    calls: List[Dict[str, Any]] = []
    output_items = _extract_output_items(response)
    for item in output_items:
        if item.get("type") != "function_call":
            continue
        call_id = item.get("id") or item.get("call_id")
        name = item.get("name")
        arguments = ""
        # OpenAI Responses API encodes function call arguments either in
        # `arguments` (string / JSON) or in `content[0].input_text` /
        # `content[0].text.value` depending on SDK version.
        content_list = item.get("arguments") or item.get("content") or []
        if isinstance(content_list, str):
            arguments = content_list
        elif content_list:
            part = content_list[0]
            value = ""
            if isinstance(part, str):
                value = part
            else:
                input_text = part.get("input_text")
                if isinstance(input_text, str):
                    value = input_text
                else:
                    text_obj = part.get("text")
                    if isinstance(text_obj, str):
                        value = text_obj
                    elif isinstance(text_obj, dict):
                        raw = text_obj.get("value") or ""
                        if isinstance(raw, str):
                            value = raw
            arguments = value or ""
        calls.append(
            {
                "call_id": call_id,
                "name": name,
                "arguments": arguments,
            }
        )
    return calls


async def _record_openai_response(
    db: aiosqlite.Connection,
    *,
    conversation_id: str,
    response: Dict[str, Any],
    latency_ms: int,
) -> None:
    response_id = response.get("id")
    usage = response.get("usage") or {}
    await conversation_repo.create_openai_response(
        db,
        conversation_id=conversation_id,
        model=response.get("model") or settings.OPENAI_MODEL,
        response_id=response_id,
        usage=usage,
        latency_ms=latency_ms,
        status="completed",
        error=None,
    )


async def run_agent(
    db: aiosqlite.Connection,
    *,
    user_id: str,
    conversation_id: str,
    user_message: str,
    max_iterations: int = 6,
) -> AsyncGenerator[AgentEvent, None]:
    """
    ReAct-style agent loop.

    Yields AgentEvent objects that can be streamed to the client via SSE.
    Also persists tool calls, tool results, and final assistant message into
    the messages table.
    """
    context = await build_context(
        db,
        user_id=user_id,
        conversation_id=conversation_id,
        user_message=user_message,
    )

    for _ in range(max_iterations):
        yield AgentEvent(event="status", data={"status": "thinking"})

        start_ts = time.monotonic()
        response = await llm.create(
            model=settings.OPENAI_MODEL,
            input=context,
            tools=AGENT_TOOLS,
            tool_choice="auto",
        )
        latency_ms = int((time.monotonic() - start_ts) * 1000)
        await _record_openai_response(
            db,
            conversation_id=conversation_id,
            response=response,
            latency_ms=latency_ms,
        )

        function_calls = _extract_function_calls(response)

        if not function_calls:
            # Final answer
            final_text = _extract_text_from_response(response)
            if not final_text:
                final_text = "Xin lỗi, hiện tại tôi không thể xử lý yêu cầu này."

            # Persist assistant message
            seq = await conversation_repo.get_next_seq(
                db, conversation_id=conversation_id
            )
            await conversation_repo.create_message(
                db,
                conversation_id=conversation_id,
                seq=seq,
                role="assistant",
                type="message",
                content=final_text,
            )
            await conversation_repo.touch_conversation(
                db, conversation_id=conversation_id
            )

            yield AgentEvent(event="message", data={"content": final_text})
            yield AgentEvent(
                event="done",
                data={
                    "conversation_id": conversation_id,
                },
            )
            return

        # Execute tools sequentially
        for call in function_calls:
            call_id = call.get("call_id") or ""
            name = call.get("name") or ""
            raw_args = call.get("arguments") or ""

            try:
                parsed_args: Dict[str, Any] = (
                    json.loads(raw_args) if raw_args else {}
                )
            except json.JSONDecodeError:
                parsed_args = {}

            # Persist function_call message
            seq_call = await conversation_repo.get_next_seq(
                db, conversation_id=conversation_id
            )
            await conversation_repo.create_message(
                db,
                conversation_id=conversation_id,
                seq=seq_call,
                role="assistant",
                type="function_call",
                call_id=call_id,
                function_name=name,
                function_arguments=raw_args,
            )

            yield AgentEvent(
                event="tool_call",
                data={
                    "name": name,
                    "call_id": call_id,
                    "arguments": parsed_args,
                },
            )

            # Execute tool
            tool_output = await execute_tool_call(
                db,
                user_id=user_id,
                tool_name=name,
                arguments=parsed_args,
            )

            # Persist function_call_output message
            seq_out = await conversation_repo.get_next_seq(
                db, conversation_id=conversation_id
            )
            await conversation_repo.create_message(
                db,
                conversation_id=conversation_id,
                seq=seq_out,
                role="tool",
                type="function_call_output",
                call_id=call_id,
                function_name=name,
                function_output=tool_output,
            )

            yield AgentEvent(
                event="tool_result",
                data={
                    "name": name,
                    "call_id": call_id,
                    "output": json.loads(tool_output),
                },
            )

            # Extend context for the next LLM call in this loop
            context.append(
                {
                    "type": "function_call",
                    "call_id": call_id,
                    "name": name,
                    "arguments": raw_args,
                }
            )
            context.append(
                {
                    "type": "function_call_output",
                    "call_id": call_id,
                    "output": tool_output,
                }
            )

    # Max iterations reached
    yield AgentEvent(
        event="error",
        data={"message": "Max iterations reached without final answer."},
    )

