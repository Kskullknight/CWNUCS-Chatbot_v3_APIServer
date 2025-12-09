from fastapi import APIRouter

from app.api.v1.endpoint.chat import chat

api_v1_router = APIRouter(prefix="/api/v1")

api_v1_router.include_router(
    chat.chat_router,
    prefix="/chat",
    tags=["Chat"],
)