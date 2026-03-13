from fastapi import APIRouter

from app.api import auth, accounts, contacts, faqs, transactions, chat


api_router = APIRouter(prefix="/api")

api_router.include_router(auth.router, prefix="/auth", tags=["auth"])
api_router.include_router(accounts.router, prefix="/accounts", tags=["accounts"])
api_router.include_router(transactions.router, prefix="/transactions", tags=["transactions"])
api_router.include_router(faqs.router, prefix="/faqs", tags=["faqs"])
api_router.include_router(contacts.router, prefix="/contacts", tags=["contacts"])
api_router.include_router(chat.router, tags=["chat"])

