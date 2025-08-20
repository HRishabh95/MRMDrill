"""
Health check endpoints for MRM Drill.
Provides system status and diagnostic information.
"""
from fastapi import APIRouter
from datetime import datetime
import sys
import platform

from app.core.config import settings, get_llm_config
from app.services.storage import storage_service

router = APIRouter()


@router.get("/health")
async def health_check():
    """Basic health check endpoint."""
    return {
        "status": "healthy",
        "timestamp": datetime.now().isoformat(),
        "version": "1.0.0"
    }


@router.get("/health/detailed")
async def detailed_health_check():
    """Detailed health check with system information."""
    
    # Check storage health
    storage_health = storage_service.health_check()
    
    # Check LLM configuration
    llm_status = "unknown"
    llm_error = None
    try:
        llm_config = get_llm_config()
        llm_status = "configured"
    except Exception as e:
        llm_status = "error"
        llm_error = str(e)
    
    return {
        "status": "healthy",
        "timestamp": datetime.now().isoformat(),
        "version": "1.0.0",
        "system": {
            "python_version": sys.version,
            "platform": platform.platform(),
            "debug_mode": settings.debug
        },
        "services": {
            "storage": storage_health,
            "llm": {
                "status": llm_status,
                "provider": settings.llm_provider,
                "error": llm_error
            }
        },
        "configuration": {
            "api_host": settings.api_host,
            "api_port": settings.api_port,
            "max_stored_cards": settings.max_stored_cards,
            "cors_origins": settings.cors_origins
        }
    }


@router.get("/health/storage")
async def storage_health():
    """Storage-specific health check."""
    return storage_service.health_check()
