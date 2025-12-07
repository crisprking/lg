"""
API route definitions.
"""

from src.api.routes.auth import router as auth_router
from src.api.routes.brands import router as brands_router
from src.api.routes.clients import router as clients_router
from src.api.routes.health import router as health_router
from src.api.routes.orders import router as orders_router
from src.api.routes.products import router as products_router

__all__ = [
    "auth_router",
    "brands_router",
    "clients_router",
    "health_router",
    "orders_router",
    "products_router",
]
