from typing import Annotated

import aiosqlite
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.config import settings
from app.database import get_db
from app.services import auth_service
from app.repositories import user_repo


security_scheme = HTTPBearer(auto_error=False)


DbConn = Annotated[aiosqlite.Connection, Depends(get_db)]


async def get_current_user(
    db: DbConn, credentials: HTTPAuthorizationCredentials | None = Depends(security_scheme)
):
    if credentials is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Not authenticated")

    token = credentials.credentials
    try:
        payload = auth_service.decode_token(token)
    except ValueError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token")

    user = await user_repo.get_user_by_id(db, payload["sub"])
    if not user or not user.get("is_active"):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User inactive")
    return user


async def require_admin(current_user=Depends(get_current_user)):
    if current_user["role"] != "admin":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Admin only")
    return current_user


def get_system_ids():
    return {"system_user_id": settings.SYSTEM_USER_ID, "system_account_id": settings.SYSTEM_ACCOUNT_ID}

