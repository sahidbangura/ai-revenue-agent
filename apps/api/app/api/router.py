"""API route registration."""

from fastapi import APIRouter, Depends

from app.api.health import router as health_router
from app.modules.auth.dependencies import verify_csrf
from app.modules.auth.router import router as auth_router
from app.modules.organizations.router import router as organizations_router

api_router = APIRouter()
api_router.include_router(health_router, tags=["health"])

api_v1_router = APIRouter(prefix="/api/v1", dependencies=[Depends(verify_csrf)])
api_v1_router.include_router(auth_router)
api_v1_router.include_router(organizations_router)
api_router.include_router(api_v1_router)
