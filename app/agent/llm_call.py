from typing import Any, Dict, List, Optional

from httpx import Timeout
from openai import AsyncOpenAI

from app.config import settings


DEFAULT_TIMEOUT = Timeout(
    connect=10.0,
    read=180.0,
    write=30.0,
    pool=10.0,
)


class LLMCall:
    """
    Thin wrapper around OpenAI Responses API (non-streaming only).

    We only expose a single `create` method suitable for:
    - title agent (no tools)
    - ReAct agent (with tools and tool_choice)
    """

    def __init__(self, api_key: str, timeout: Timeout = DEFAULT_TIMEOUT) -> None:
        if not api_key:
            raise ValueError("OPENAI_API_KEY is required")
        self._client = AsyncOpenAI(api_key=api_key, timeout=timeout)

    async def create(
        self,
        *,
        model: str,
        input: List[Dict[str, Any]],
        tools: Optional[List[Dict[str, Any]]] = None,
        tool_choice: Optional[str | Dict[str, Any]] = None,
        parallel_tool_calls: Optional[bool] = True,
        **kwargs: Any,
    ) -> Dict[str, Any]:
        """
        Call the Responses API and return the full response as a plain dict.
        """
        params: Dict[str, Any] = {"model": model, "input": input, **kwargs}

        if tools is not None:
            params["tools"] = tools
        if tool_choice is not None:
            params["tool_choice"] = tool_choice
        if parallel_tool_calls is not None:
            params["parallel_tool_calls"] = parallel_tool_calls

        response = await self._client.responses.create(**params)
        return response.model_dump(mode="json")


llm = LLMCall(api_key=settings.OPENAI_API_KEY, timeout=DEFAULT_TIMEOUT)

