"""
Main FastAPI application for MRM Drill.
Model Risk Management Audit Simulator.
"""
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
import logging
from contextlib import asynccontextmanager

from app.core.config import settings
from app.api.endpoints import ingest, simulate, report, health
from app.services.storage import storage_service

# Configure logging
logging.basicConfig(
    level=logging.INFO if not settings.debug else logging.DEBUG,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan manager."""
    # Startup
    logger.info("Starting MRM Drill application...")
    logger.info(f"LLM Provider: {settings.llm_provider}")
    logger.info(f"Debug mode: {settings.debug}")
    
    # Health check storage
    health_status = storage_service.health_check()
    logger.info(f"Storage health: {health_status['status']}")
    
    yield
    
    # Shutdown
    logger.info("Shutting down MRM Drill application...")


# Create FastAPI application
app = FastAPI(
    title="MRM Drill - Model Risk Management Audit Simulator",
    description="""
    A comprehensive simulator for Model Risk Management (MRM) reviews following SR 11-7 guidelines.
    
    Features:
    - Model card ingestion (YAML/JSON)
    - Multi-agent simulation (MRM Validator, Model Owner, Auditor)
    - Real-time audit transcript via WebSocket
    - Automated markdown report generation
    - Support for multiple LLM providers (Azure OpenAI, OpenAI, Ollama)
    """,
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan
)

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include API routers
app.include_router(health.router, prefix="/api/v1", tags=["health"])
app.include_router(ingest.router, prefix="/api/v1", tags=["ingestion"])
app.include_router(simulate.router, prefix="/api/v1", tags=["simulation"])
app.include_router(report.router, prefix="/api/v1", tags=["reporting"])


# Global exception handler
@app.exception_handler(Exception)
async def global_exception_handler(request, exc):
    """Global exception handler for unhandled errors."""
    logger.error(f"Unhandled exception: {exc}", exc_info=True)
    return JSONResponse(
        status_code=500,
        content={
            "error": "Internal server error",
            "message": "An unexpected error occurred",
            "detail": str(exc) if settings.debug else None
        }
    )


# Root endpoint
@app.get("/", tags=["root"])
async def root():
    """Root endpoint with application information."""
    return {
        "name": "MRM Drill",
        "description": "Model Risk Management Audit Simulator",
        "version": "1.0.0",
        "status": "operational",
        "llm_provider": settings.llm_provider,
        "endpoints": {
            "health": "/api/v1/health",
            "ingest": "/api/v1/ingest/model_card",
            "simulate": "/api/v1/simulate",
            "report": "/api/v1/report/{card_id}",
            "docs": "/docs"
        }
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "app.main:app",
        host=settings.api_host,
        port=settings.api_port,
        reload=settings.debug,
        log_level="info" if not settings.debug else "debug"
    )
