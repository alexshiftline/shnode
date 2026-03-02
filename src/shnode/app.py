import uvicorn
from contextlib import asynccontextmanager

from fastapi import FastAPI, status
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware

from shnode.utils.log_handler import logger
from shnode.utils.service_handler import (
    start_health_monitoring,
    stop_health_monitoring
)
from shnode.config import get_config


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Lifespan context manager for startup and shutdown events.
    Handles service initialization and cleanup.
    """
    config = get_config()
    
    # Startup
    logger.info(f"shnode  starting...")
    logger.info(f"Environment: {config.environment.value}")
    logger.info(f"API Docs enabled: {config.enable_api_docs}")
    
    try:
        start_health_monitoring("shnode")
        logger.info("Health monitoring started successfully")
        
    except Exception as e:
        logger.error(f"Failed to start health monitoring: {e}")
        raise
    
    yield
    
    # Shutdown
    logger.info("shnode is shutting down...")
    try:
        stop_health_monitoring()
        logger.info("Shutdown completed successfully")
    except Exception as e:
        logger.error(f"Error during shutdown: {e}")


# Load configuration
config = get_config()

# Initialize FastAPI application
app = FastAPI(
    title="shnode",
    lifespan=lifespan,
    docs_url="/docs" if config.enable_api_docs else None,
    redoc_url="/redoc" if config.enable_api_docs else None,
    debug=config.enable_debug_mode
)


# Security middleware - TrustedHost
if config.allowed_hosts and config.allowed_hosts != ["*"]:
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=config.allowed_hosts)
    logger.info(f"TrustedHost middleware enabled for: {config.allowed_hosts}")


# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=config.cors_origins,
    allow_credentials=config.cors_allow_credentials,
    allow_methods=["*"],
    allow_headers=["*"],
)
logger.info(f"CORS enabled for origins: {config.cors_origins}")


@app.get(
    "/health",
    status_code=status.HTTP_200_OK,
    tags=["monitoring"],
    summary="Health check endpoint"
)
async def health_check():
    """
    Health check endpoint for monitoring services.
    
    Returns:
        JSONResponse: Service health status including name, version, and environment
    """
    return JSONResponse(
        content={
            "status": "healthy",
            "service": "shnode",
            "environment": config.environment.value
        },
        status_code=status.HTTP_200_OK
    )


@app.get(
    "/",
    status_code=status.HTTP_200_OK,
    tags=["general"],
    summary="Root endpoint"
)
async def root():
    """
    Root endpoint with hello world message.
    
    Returns:
        dict: Hello world message
    """
    return {"message": "Hello World"}


def main():
    """
    Entry point for running the application.
    Starts the uvicorn server on 0.0.0.0:5000.
    """
    try:
        logger.info(f"Starting shnode on 0.0.0.0:5000")
        logger.info(f"Environment: {config.environment.value}")
        logger.info(f"Log level: {config.log_level}")
        
        uvicorn.run(
            "shnode.app:app",
            host="0.0.0.0",
            port=5000,
            log_level=config.log_level,
            reload=config.reload,
            access_log=not config.is_production
        )
    except Exception as e:
        logger.error(f"Failed to start application: {e}")
        raise


if __name__ == "__main__":
    main()