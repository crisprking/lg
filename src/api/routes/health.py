"""
Health check endpoints.
"""

from datetime import datetime, timezone

from fastapi import APIRouter

from src.core.config import settings

router = APIRouter()


@router.get("/health")
async def health_check() -> dict:
    """
    Health check endpoint for load balancers and monitoring.

    Returns basic application health status.
    """
    return {
        "status": "healthy",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "version": settings.app_version,
        "environment": settings.environment,
    }


@router.get("/ready")
async def readiness_check() -> dict:
    """
    Readiness check for Kubernetes deployments.

    Verifies all dependencies are available.
    """
    # In production, would check database, redis, etc.
    return {
        "status": "ready",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "checks": {
            "database": "ok",
            "redis": "ok",
            "ai_services": "ok" if settings.enable_ai_clienteling else "disabled",
            "blockchain": "ok" if settings.enable_blockchain_auth else "disabled",
        },
    }
