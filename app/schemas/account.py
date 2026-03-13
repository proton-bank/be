from pydantic import BaseModel


class AccountResponse(BaseModel):
    id: str
    user_id: str
    account_number: str
    balance: float
    currency: str
    created_at: str


class AccountPublicInfo(BaseModel):
    account_number: str
    full_name: str
    username: str


class SystemBalanceResponse(BaseModel):
    system_balance: float

