from __future__ import annotations

from fastapi import APIRouter

from app.api.routes import (
    auth,
    chat,
    conversations,
    dashboard,
    documents,
    faqs,
    policies,
    products,
    stores,
)

api_router = APIRouter(prefix="/api")
api_router.include_router(auth.router)
api_router.include_router(stores.router)
api_router.include_router(faqs.router)
api_router.include_router(products.router)
api_router.include_router(policies.router)
api_router.include_router(documents.router)
api_router.include_router(chat.router)
api_router.include_router(conversations.router)
api_router.include_router(dashboard.router)
