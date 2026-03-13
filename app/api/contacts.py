from fastapi import APIRouter, Depends

from app.database import get_db
from app.dependencies import get_current_user
from app.schemas.contact import ContactAdd, ContactResponse
from app.services import contact_service
from app.config import settings


router = APIRouter()


@router.get("", response_model=list[ContactResponse])
async def list_contacts(db=Depends(get_db), current_user=Depends(get_current_user)):
    contacts = await contact_service.list_contacts(db, user_id=current_user["id"])
    return [ContactResponse(**c) for c in contacts]


@router.post("", response_model=ContactResponse)
async def add_contact(
    payload: ContactAdd, db=Depends(get_db), current_user=Depends(get_current_user)
):
    contact = await contact_service.add_contact(
        db,
        user_id=current_user["id"],
        contact_username=payload.contact_username,
        nickname=payload.nickname or "",
    )
    # enrich with joined info
    contacts = await contact_service.list_contacts(db, user_id=current_user["id"])
    full = next((c for c in contacts if c["id"] == contact["id"]), contact)
    return ContactResponse(**full)


@router.delete("/{contact_id}")
async def delete_contact(
    contact_id: str, db=Depends(get_db), current_user=Depends(get_current_user)
):
    await contact_service.remove_contact(
        db, user_id=current_user["id"], contact_id=contact_id
    )
    return {"status": "deleted"}


@router.get("/users")
async def list_users(db=Depends(get_db), current_user=Depends(get_current_user)):
    users = await contact_service.list_all_users(
        db,
        current_user_id=current_user["id"],
        system_user_id=settings.SYSTEM_USER_ID,
    )
    return users

