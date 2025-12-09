from fastapi import APIRouter

from app.api.v1.routers import api_v1_router

api_router = APIRouter()


# @api_router.get(
#     "/health",
#     response_model=HealthCheckResponse,
#     tags=["Health"],
#     summary="Health Check",
# )

# async def health_check():
#     return {"status": "healthy"}


api_router.include_router(
    api_v1_router,
)