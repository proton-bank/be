from pydantic import BaseModel


class ChatRequest(BaseModel):
    conversation_id: str | None = None
    message: str


class ConversationOut(BaseModel):
    id: str
    title: str | None
    created_at: str
    updated_at: str


class MessageOut(BaseModel):
    id: str
    role: str
    type: str
    content: str | None = None
    function_name: str | None = None
    function_arguments: str | None = None
    function_output: str | None = None
    created_at: str

