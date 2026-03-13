from fastapi import APIRouter, Depends, HTTPException, status

from app.database import get_db
from app.schemas.auth import SignupRequest, LoginRequest, TokenResponse
from app.services import auth_service


router = APIRouter()


@router.post("/signup", response_model=TokenResponse)
async def signup(payload: SignupRequest, db=Depends(get_db)):
    try:
        await auth_service.signup(
            db,
            username=payload.username,
            full_name=payload.full_name,
            pin=payload.pin,
            role=payload.role,
        )
        token = await auth_service.login(
            db, username=payload.username, pin=payload.pin
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)
        ) from exc
    return TokenResponse(access_token=token)


@router.post("/login", response_model=TokenResponse)
async def login(payload: LoginRequest, db=Depends(get_db)):
    try:
        token = await auth_service.login(
            db, username=payload.username, pin=payload.pin
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)
        ) from exc
    return TokenResponse(access_token=token)

