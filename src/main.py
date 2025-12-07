"""
Atelier Intelligence - Main Application Entry Point

Enterprise SaaS platform for luxury fashion houses.
"""

import asyncio
from contextlib import asynccontextmanager
from typing import AsyncGenerator

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from src.core.config import settings
from src.core.database import close_database, init_database
from src.core.exceptions import AtelierException
from src.core.logging import configure_logging, get_logger

# Configure logging on import
configure_logging()
logger = get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """Application lifespan manager."""
    # Startup
    logger.info(
        "application_starting",
        app_name=settings.app_name,
        version=settings.app_version,
        environment=settings.environment,
    )

    # Initialize database
    await init_database()

    # Initialize services
    await initialize_services()

    logger.info("application_started")

    yield

    # Shutdown
    logger.info("application_shutting_down")

    await close_database()

    logger.info("application_stopped")


async def initialize_services() -> None:
    """Initialize all platform services."""
    # Initialize AI services if enabled
    if settings.enable_ai_clienteling:
        from src.modules.clienteling import RecommendationEngine, StyleAnalyzer

        recommendation_engine = RecommendationEngine()
        await recommendation_engine.initialize()

        style_analyzer = StyleAnalyzer()
        await style_analyzer.initialize()

        logger.info("ai_services_initialized")

    # Initialize blockchain if enabled
    if settings.enable_blockchain_auth:
        from src.modules.authentication import BlockchainAuthenticator

        blockchain = BlockchainAuthenticator()
        await blockchain.initialize()

        logger.info("blockchain_services_initialized")

    # Initialize payment service
    from src.modules.commerce import PaymentService

    payment_service = PaymentService()
    await payment_service.initialize()

    logger.info("payment_services_initialized")


def create_application() -> FastAPI:
    """Create and configure the FastAPI application."""
    app = FastAPI(
        title=settings.app_name,
        description="Enterprise SaaS platform for luxury fashion houses",
        version=settings.app_version,
        docs_url=f"{settings.api_prefix}/docs" if settings.is_development else None,
        redoc_url=f"{settings.api_prefix}/redoc" if settings.is_development else None,
        openapi_url=f"{settings.api_prefix}/openapi.json" if settings.is_development else None,
        lifespan=lifespan,
    )

    # Add CORS middleware
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.allowed_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # Register exception handlers
    register_exception_handlers(app)

    # Include API routers
    register_routers(app)

    return app


def register_exception_handlers(app: FastAPI) -> None:
    """Register custom exception handlers."""

    @app.exception_handler(AtelierException)
    async def atelier_exception_handler(
        request: Request,
        exc: AtelierException,
    ) -> JSONResponse:
        logger.warning(
            "handled_exception",
            error_code=exc.error_code,
            message=exc.message,
            path=request.url.path,
        )
        return JSONResponse(
            status_code=exc.status_code,
            content=exc.to_dict(),
        )

    @app.exception_handler(Exception)
    async def general_exception_handler(
        request: Request,
        exc: Exception,
    ) -> JSONResponse:
        logger.exception(
            "unhandled_exception",
            error=str(exc),
            path=request.url.path,
        )
        return JSONResponse(
            status_code=500,
            content={
                "error": True,
                "error_code": "INTERNAL_ERROR",
                "message": "An unexpected error occurred",
            },
        )


def register_routers(app: FastAPI) -> None:
    """Register API routers."""
    from src.api.routes import (
        auth_router,
        brands_router,
        clients_router,
        health_router,
        orders_router,
        products_router,
    )

    # Health check (no prefix)
    app.include_router(health_router, tags=["Health"])

    # API v1 routes
    app.include_router(
        auth_router,
        prefix=f"{settings.api_prefix}/auth",
        tags=["Authentication"],
    )
    app.include_router(
        brands_router,
        prefix=f"{settings.api_prefix}/brands",
        tags=["Brands"],
    )
    app.include_router(
        products_router,
        prefix=f"{settings.api_prefix}/products",
        tags=["Products"],
    )
    app.include_router(
        clients_router,
        prefix=f"{settings.api_prefix}/clients",
        tags=["Clients"],
    )
    app.include_router(
        orders_router,
        prefix=f"{settings.api_prefix}/orders",
        tags=["Orders"],
    )


# Create application instance
app = create_application()


def main() -> None:
    """Run the application with uvicorn."""
    import uvicorn

    uvicorn.run(
        "src.main:app",
        host=settings.host,
        port=settings.port,
        workers=settings.workers if settings.is_production else 1,
        reload=settings.is_development,
        log_level=settings.log_level.lower(),
    )


if __name__ == "__main__":
    main()
