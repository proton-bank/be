from fastapi import APIRouter, Depends, HTTPException, Query, status

from app.database import get_db
from app.dependencies import get_current_user
from app.schemas.transaction import (
    DepositRequest,
    WithdrawRequest,
    TransferRequest,
    TransactionResponse,
)
from app.services import transaction_service, account_service


router = APIRouter()


@router.post("/deposit", response_model=TransactionResponse)
async def deposit(payload: DepositRequest, db=Depends(get_db), current_user=Depends(get_current_user)):
    account = await account_service.get_my_account(db, user_id=current_user["id"])
    try:
        tx = await transaction_service.deposit(
            db,
            user_account_id=account["id"],
            amount=payload.amount,
            description=payload.description or "",
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)
        ) from exc
    return TransactionResponse(**tx)


@router.post("/withdraw", response_model=TransactionResponse)
async def withdraw(payload: WithdrawRequest, db=Depends(get_db), current_user=Depends(get_current_user)):
    account = await account_service.get_my_account(db, user_id=current_user["id"])
    try:
        tx = await transaction_service.withdraw(
            db,
            user_account_id=account["id"],
            amount=payload.amount,
            description=payload.description or "",
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)
        ) from exc
    return TransactionResponse(**tx)


@router.post("/transfer", response_model=TransactionResponse)
async def transfer(payload: TransferRequest, db=Depends(get_db), current_user=Depends(get_current_user)):
    from_account = await account_service.get_my_account(db, user_id=current_user["id"])
    try:
        to_account = await account_service.get_account_by_number(
            db, account_number=payload.to_account_number
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)
        ) from exc
    if to_account["id"] == from_account["id"]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot transfer to your own account",
        )
    try:
        tx = await transaction_service.transfer(
            db,
            from_account_id=from_account["id"],
            to_account_id=to_account["id"],
            amount=payload.amount,
            description=payload.description or "",
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)
        ) from exc
    return TransactionResponse(**tx)


@router.get("/history")
async def history(
    limit: int = Query(20, ge=1, le=100),
    db=Depends(get_db),
    current_user=Depends(get_current_user),
):
    account = await account_service.get_my_account(db, user_id=current_user["id"])
    txs = await transaction_service.history_for_user(
        db, account_id=account["id"], limit=limit
    )
    return [TransactionResponse(**tx) for tx in txs]

