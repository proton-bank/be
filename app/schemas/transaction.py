from pydantic import BaseModel, Field


class TransferRequest(BaseModel):
    to_account_number: str = Field(min_length=1)
    amount: float = Field(gt=0)
    description: str | None = None


class DepositRequest(BaseModel):
    amount: float = Field(gt=0)
    description: str | None = None


class WithdrawRequest(BaseModel):
    amount: float = Field(gt=0)
    description: str | None = None


class TransactionResponse(BaseModel):
    id: str
    type: str
    from_account_id: str
    to_account_id: str
    amount: float
    description: str
    status: str
    created_at: str

