from fastapi import APIRouter, Depends, HTTPException, status

from app.dependencies import get_current_user
from app.database import get_db
from app.schemas.account import (
    AccountResponse,
    AccountPublicInfo,
    SystemBalanceResponse,
)
from app.services import account_service


router = APIRouter()


@router.get("/me", response_model=AccountResponse)
async def get_my_account(db=Depends(get_db), current_user=Depends(get_current_user)):
    account = await account_service.get_my_account(db, user_id=current_user["id"])
    return AccountResponse(**account)


@router.get("/system-balance", response_model=SystemBalanceResponse)
async def system_balance(db=Depends(get_db)):
    balance = await account_service.get_system_balance(db)
    return SystemBalanceResponse(system_balance=balance)


@router.get("/{account_number}", response_model=AccountPublicInfo)
async def lookup_account(account_number: str, db=Depends(get_db), current_user=Depends(get_current_user)):
    try:
        info = await account_service.lookup_account_by_number(
            db, account_number=account_number
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)
        ) from exc
    return AccountPublicInfo(**info)

