from typing import AsyncGenerator, List

from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse

from app.dependencies import DbConn, get_current_user
from app.repositories import conversation_repo
from app.schemas.chat import ChatRequest, ConversationOut, MessageOut
from app.services.chat_service import chat_stream


router = APIRouter()


@router.post("/chat", response_class=StreamingResponse)
async def chat_endpoint(
    payload: ChatRequest,
    current_user=Depends(get_current_user),
) -> StreamingResponse:
    async def event_generator() -> AsyncGenerator[str, None]:
        async for chunk in chat_stream(
            user_id=current_user["id"],
            conversation_id=payload.conversation_id,
            message=payload.message,
        ):
            yield chunk

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
    )


@router.get("/chat/conversations", response_model=List[ConversationOut])
async def list_conversations(
    db: DbConn,
    current_user=Depends(get_current_user),
) -> List[ConversationOut]:
    conversations = await conversation_repo.list_conversations(
        db, user_id=current_user["id"]
    )
    return [
        ConversationOut(
            id=c["id"],
            title=c.get("title"),
            created_at=c.get("created_at"),
            updated_at=c.get("updated_at"),
        )
        for c in conversations
    ]


@router.get("/chat/conversations/{conversation_id}/messages", response_model=List[MessageOut])
async def list_messages(
    conversation_id: str,
    db: DbConn,
    current_user=Depends(get_current_user),
) -> List[MessageOut]:
    conv = await conversation_repo.get_conversation(db, conversation_id)
    if not conv or conv["user_id"] != current_user["id"]:
        return []

    messages = await conversation_repo.get_messages(
        db, conversation_id=conversation_id
    )
    return [
        MessageOut(
            id=m["id"],
            role=m["role"],
            type=m["type"],
            content=m.get("content"),
            function_name=m.get("function_name"),
            function_arguments=m.get("function_arguments"),
            function_output=m.get("function_output"),
            created_at=m.get("created_at"),
        )
        for m in messages
    ]

