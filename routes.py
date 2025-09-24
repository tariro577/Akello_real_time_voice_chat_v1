"""
API routes for Akello Voice Assistant Backend API.

This module contains all HTTP endpoint definitions including health checks,
system information, and API status endpoints.
"""

import sys
from datetime import datetime
from fastapi import APIRouter, Request
from typing import Dict, Any

from models import (
    APIInfoResponse, SystemHealthResponse, ModelHealthResponse,
    DatabaseHealthResponse, ConfigurationResponse, EndpointsResponse
)
from config import config
from database import db_manager
from logger import get_logger, log_request

# Set up module logger
logger = get_logger(__name__)

# Create API router
router = APIRouter()

@router.get("/", 
           response_model=APIInfoResponse,
           summary="API Information",
           description="Get basic information about the Akello Voice Assistant API",
           tags=["Information"])
async def get_root(request: Request):
    """
    Get API information and status.
    
    Returns basic information about the API including version, endpoints, and configuration.
    """
    log_request("GET", "/", request.client.host if request.client else "unknown")
    
    return APIInfoResponse(
        message=f"{config.ASSISTANT_NAME} Voice Assistant Backend API",
        status="running",
        websocket_endpoint="/ws",
        frontend="Use the vanilla-frontend folder for the UI",
        version=config.API_VERSION,
        assistant_name=config.ASSISTANT_NAME
    )

@router.get("/health",
           response_model=SystemHealthResponse,
           summary="System Health Check",
           description="Comprehensive health check of all system components",
           tags=["Health"])
async def health_check(request: Request):
    """
    Comprehensive system health check.
    
    Checks the status of:
    - Database connectivity
    - AI model availability  
    - Server runtime information
    
    Returns detailed health information for monitoring and diagnostics.
    """
    log_request("GET", "/health", request.client.host if request.client else "unknown")
    
    timestamp = datetime.utcnow().isoformat() + "Z"
    
    # Check database health
    db_health = db_manager.get_health_status()
    
    # Check AI model health
    model_health = {
        "model_name": config.MODEL,
        "available": bool(config.GOOGLE_API_KEY),
        "response_modalities": config.RESPONSE_MODALITIES,
        "status": "healthy" if config.GOOGLE_API_KEY else "unhealthy"
    }
    
    if not config.GOOGLE_API_KEY:
        model_health["error"] = "Google API key not configured"
    
    # Server health information
    server_health = {
        "host": config.API_HOST,
        "port": config.API_PORT,
        "assistant_name": config.ASSISTANT_NAME,
        "python_version": config.PYTHON_VERSION,
        "status": "healthy"
    }
    
    # Overall system status
    overall_status = "healthy"
    if not db_health["connected"] or not model_health["available"]:
        overall_status = "degraded"
    
    logger.info(f"🔍 Health check completed - Status: {overall_status}")
    
    return SystemHealthResponse(
        status=overall_status,
        timestamp=timestamp,
        version=config.API_VERSION,
        database=db_health,
        ai_model=model_health,
        server=server_health
    )

@router.get("/health/model",
           response_model=ModelHealthResponse,
           summary="AI Model Health Check",
           description="Check the availability and configuration of the AI model",
           tags=["Health"])
async def model_health_check(request: Request):
    """
    AI Model health check.
    
    Verifies:
    - Google API key configuration
    - Model accessibility
    - Model configuration details
    
    Returns specific information about the AI model status and capabilities.
    """
    log_request("GET", "/health/model", request.client.host if request.client else "unknown")
    
    timestamp = datetime.utcnow().isoformat() + "Z"
    
    model_available = bool(config.GOOGLE_API_KEY)
    status = "healthy" if model_available else "unhealthy"
    
    logger.info(f"🤖 Model health check - Status: {status}, Model: {config.MODEL}")
    
    return ModelHealthResponse(
        status=status,
        timestamp=timestamp,
        version=config.API_VERSION,
        model_name=config.MODEL,
        model_available=model_available,
        response_modalities=config.RESPONSE_MODALITIES
    )

@router.get("/health/database",
           response_model=DatabaseHealthResponse,
           summary="Database Health Check", 
           description="Check MongoDB connection and basic database operations",
           tags=["Health"])
async def database_health_check(request: Request):
    """
    Database health check.
    
    Verifies:
    - MongoDB connection status
    - Database accessibility
    - Basic database operations
    
    Returns detailed database connection information and operational status.
    """
    log_request("GET", "/health/database", request.client.host if request.client else "unknown")
    
    timestamp = datetime.utcnow().isoformat() + "Z"
    
    if not db_manager.is_connected():
        logger.warning("💾 Database health check - Status: unhealthy (not connected)")
        return DatabaseHealthResponse(
            status="unhealthy",
            timestamp=timestamp,
            version=config.API_VERSION,
            connected=False,
            host=config.MONGO_HOST,
            port=config.MONGO_PORT,
            database_name=config.MONGO_DB
        )
    
    db_health = db_manager.get_health_status()
    status = "healthy" if db_health["connected"] else "unhealthy"
    
    logger.info(f"💾 Database health check - Status: {status}")
    
    return DatabaseHealthResponse(
        status=status,
        timestamp=timestamp,
        version=config.API_VERSION,
        connected=db_health["connected"],
        host=config.MONGO_HOST,
        port=config.MONGO_PORT,
        database_name=config.MONGO_DB
    )

@router.get("/info/config",
           response_model=ConfigurationResponse,
           summary="API Configuration",
           description="Get current API configuration details",
           tags=["Information"])
async def get_config(request: Request):
    """
    Get API configuration information.
    
    Returns current configuration settings including model parameters,
    database settings, and server configuration.
    """
    log_request("GET", "/info/config", request.client.host if request.client else "unknown")
    
    logger.info("⚙️ Configuration requested")
    
    return ConfigurationResponse(
        assistant_name=config.ASSISTANT_NAME,
        model=config.MODEL,
        response_modalities=config.RESPONSE_MODALITIES,
        conversation_style=config.CONVERSATION_STYLE,
        api_version=config.API_VERSION,
        server=config.get_server_info(),
        database=config.get_database_info()
    )

@router.get("/info/endpoints",
           response_model=EndpointsResponse,
           summary="Available Endpoints",
           description="List all available API endpoints and their descriptions",
           tags=["Information"])
async def get_endpoints(request: Request):
    """
    Get information about all available API endpoints.
    
    Returns a comprehensive list of all endpoints with descriptions and usage information.
    """
    log_request("GET", "/info/endpoints", request.client.host if request.client else "unknown")
    
    logger.info("📋 Endpoints list requested")
    
    return EndpointsResponse(
        endpoints={
            "/": "API information and status",
            "/health": "Comprehensive system health check",
            "/health/model": "AI model health check",
            "/health/database": "Database health check", 
            "/info/config": "API configuration details",
            "/info/endpoints": "This endpoint list",
            "/ws": "WebSocket endpoint for real-time voice communication",
            "/docs": "Interactive API documentation (Swagger UI)",
            "/redoc": "Alternative API documentation (ReDoc)"
        },
        websocket={
            "/ws": {
                "description": "Real-time voice communication",
                "message_types": {
                    "client_to_server": ["audio"],
                    "server_to_client": ["audio", "text", "audio_start", "audio_end"]
                },
                "audio_format": {
                    "input": "16-bit PCM, mono",
                    "output": "16-bit WAV, mono, 24kHz"
                }
            }
        }
    )

@router.get("/info/stats",
           summary="System Statistics",
           description="Get system usage statistics and metrics",
           tags=["Information"])
async def get_stats(request: Request):
    """
    Get system statistics and usage metrics.
    
    Returns information about database usage, session counts, and system metrics.
    """
    log_request("GET", "/info/stats", request.client.host if request.client else "unknown")
    
    logger.info("📊 Statistics requested")
    
    # Get database statistics
    db_stats = db_manager.get_database_stats()
    
    # Get recent sessions info
    recent_sessions = db_manager.get_recent_sessions(limit=5)
    
    stats = {
        "system": {
            "api_version": config.API_VERSION,
            "python_version": config.PYTHON_VERSION,
            "assistant_name": config.ASSISTANT_NAME,
            "model": config.MODEL
        },
        "database": db_stats,
        "recent_sessions": len(recent_sessions),
        "timestamp": datetime.utcnow().isoformat() + "Z"
    }
    
    return stats

# Note: Request middleware is handled at the app level, not router level
# Individual request logging is done within each endpoint function