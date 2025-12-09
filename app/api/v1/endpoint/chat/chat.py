from fastapi import APIRouter, Depends, status
from fastapi.responses import StreamingResponse

from app.schemas.chat import ChatRequest

chat_router = APIRouter()

from app.core.RAG.display_manager.StreamingDisplayManager import SSEStreamingDisplayManager
from app.core.RAG.RAGSystem import AdvancedSchoolNoticeRAG

rag = AdvancedSchoolNoticeRAG("http://0.0.0.0:55556")

@chat_router.post("/chat")
async def chat_endpoint(request: ChatRequest):
    """채팅 엔드포인트 - SSE 스트리밍"""
    sse_streaming_display_manager = SSEStreamingDisplayManager()

    return StreamingResponse(
        sse_streaming_display_manager.generate_streaming_response(request.message, rag),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
        }
    )


# @router.get(
#     "/me",
#     response_model=UserResponse,
#     responses={
#         status.HTTP_401_UNAUTHORIZED: {"model": responses.UnauthorizedResponse},
#         status.HTTP_429_TOO_MANY_REQUESTS: {
#             "model": responses.TooManyRequestsResponse,
#             "headers": {
#                 "X-RateLimit-Limit": {
#                     "description": "Maximum requests allowed (60/min)",
#                     "schema": {"type": "integer", "example": 60},
#                 },
#                 "X-RateLimit-Remaining": {
#                     "description": "Requests remaining in current window",
#                     "schema": {"type": "integer", "example": 59},
#                 },
#                 "X-RateLimit-Reset": {
#                     "description": "Unix timestamp when limit resets",
#                     "schema": {"type": "integer", "example": 1764425820102866},
#                 },
#             },
#         },
#     },
#     dependencies=(
#         [Depends(create_rate_limit_user_and_ip(limit=60, window=60, prefix="users:me:get"))]
#     ),
#     summary="Read current user",
#     description="Get the details of the currently authenticated user.",
# )
# async def read_user_me(current_user: Annotated[User, Depends(get_current_user)]):
#     return current_user


