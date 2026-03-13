from pydantic import BaseModel


class ContactAdd(BaseModel):
    contact_username: str
    nickname: str | None = None


class ContactResponse(BaseModel):
    id: str
    user_id: str
    contact_user_id: str
    nickname: str
    created_at: str
    contact_username: str
    contact_full_name: str
    contact_account_number: str

