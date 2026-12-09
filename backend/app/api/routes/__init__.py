from fastapi import APIRouter

from app.api.routes.admin import router as admin_router
from app.api.routes.auth import router as auth_router
from app.api.routes.auth import users_router
from app.api.routes.cart import router as cart_router
from app.api.routes.catalog import router as catalog_router
from app.api.routes.favorites import router as favorites_router
from app.api.routes.learning import router as learning_router

api_router = APIRouter()
api_router.include_router(auth_router)
api_router.include_router(users_router)
api_router.include_router(catalog_router)
api_router.include_router(favorites_router)
api_router.include_router(cart_router)
api_router.include_router(learning_router)
api_router.include_router(admin_router)
