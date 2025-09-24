"""
Akello Voice Assistant Backend API

A professional, modular FastAPI application providing real-time voice tutoring
through WebSocket connections with Google's Gemini AI.

This is the main application entry point that initializes and configures
all components of the voice assistant system.
"""

from fastapi import FastAPI, WebSocket
from contextlib import asynccontextmanager
import uvicorn

# Import our organized modules
from config import config
from logger import akello_logger, get_logger
from routes import router
from websocket_handler import websocket_handler
from database import db_manager

# Set up module logger
logger = get_logger(__name__)

@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Application lifespan manager.
    
    Handles startup and shutdown procedures for the application.
    """
    # Startup
    akello_logger.log_startup_banner()
    logger.info("🚀 Application startup complete")
    
    yield
    
    # Shutdown  
    logger.info("🛑 Application shutdown initiated")
    db_manager.close_connection()
    akello_logger.log_shutdown_banner()

# Initialize FastAPI application with comprehensive configuration
app = FastAPI(
    title=config.API_TITLE,
    description=config.API_DESCRIPTION,
    version=config.API_VERSION,
    contact=config.CONTACT_INFO,
    license_info=config.LICENSE_INFO,
    docs_url="/docs",
    redoc_url="/redoc", 
    openapi_url="/openapi.json",
    lifespan=lifespan
)

# Include API routes
app.include_router(router)

@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    """
    Real-time voice communication WebSocket endpoint.
    
    Establishes a persistent connection for bidirectional audio streaming between 
    the client and the AI assistant.
    
    ## Message Format
    
    ### Client to Server (Audio Input):
    ```json
    {
        "type": "audio",
        "payload": "<base64-encoded-pcm-data>"
    }
    ```
    
    ### Server to Client (AI Response):
    ```json
    {
        "type": "audio",
        "payload": "<base64-encoded-wav-data>"
    }
    ```
    
    ### Server to Client (Text Response):
    ```json
    {
        "type": "text", 
        "payload": "<text-content>"
    }
    ```
    
    ### Server to Client (Audio Signals):
    ```json
    {"type": "audio_start"}  // AI begins speaking
    {"type": "audio_end"}    // AI finishes speaking
    ```
    
    ## Audio Specifications
    - **Input Format**: 16-bit PCM, mono, any sample rate
    - **Output Format**: 16-bit WAV, mono, 24kHz
    - **Real-time Processing**: Low-latency streaming
    
    ## Connection Lifecycle
    1. Client connects to WebSocket
    2. Server creates unique session ID
    3. AI session established with Google Gemini
    4. Bidirectional audio streaming begins
    5. Conversation history saved to MongoDB
    6. Connection closed gracefully or on error
    
    ## Error Handling
    - Automatic reconnection support
    - Graceful degradation on AI unavailability
    - Comprehensive error logging
    """
    await websocket_handler.handle_connection(websocket)

# Main execution
if __name__ == "__main__":
    logger.info("🎬 Starting Akello Voice Assistant API server")
    print(f"\n🌐 Server will be available at: http://{config.API_HOST}:{config.API_PORT}")
    print(f"📚 API Documentation: http://{config.API_HOST}:{config.API_PORT}/docs")
    print(f"🔍 Health Check: http://{config.API_HOST}:{config.API_PORT}/health")
    print("\n" + "="*80)
    
    uvicorn.run(
        app, 
        host=config.API_HOST, 
        port=config.API_PORT,
        log_config=None  # Use our custom logging
    )

# To run the server:
# Method 1 (Recommended): python backend.py
# Method 2: uvicorn backend:app --host 0.0.0.0 --port 8000 --reload
# 
# Access the API documentation at:
# - Swagger UI: http://localhost:8000/docs
# - ReDoc: http://localhost:8000/redoc
# - Health Check: http://localhost:8000/health