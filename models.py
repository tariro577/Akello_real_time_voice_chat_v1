"""
Pydantic models and data schemas for Akello Voice Assistant Backend API.

This module contains all the data models used for API request/response validation,
documentation, and type checking throughout the application.
"""

from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from datetime import datetime

# --- Base Models ---

class HealthStatus(BaseModel):
    """Base health status response model."""
    status: str = Field(..., description="Overall health status", example="healthy")
    timestamp: str = Field(..., description="ISO timestamp of health check", example="2025-09-24T10:30:00Z")
    version: str = Field(..., description="API version", example="1.0.0")

class APIResponse(BaseModel):
    """Base API response model."""
    success: bool = Field(default=True, description="Whether the request was successful")
    message: str = Field(..., description="Response message")
    timestamp: str = Field(default_factory=lambda: datetime.utcnow().isoformat() + "Z")

# --- API Information Models ---

class APIInfoResponse(BaseModel):
    """API information response model."""
    message: str = Field(..., description="Welcome message")
    status: str = Field(..., description="API status", example="running")
    websocket_endpoint: str = Field(..., description="WebSocket endpoint path", example="/ws")
    frontend: str = Field(..., description="Frontend information")
    version: str = Field(..., description="API version", example="1.0.0")
    assistant_name: str = Field(..., description="Assistant name", example="Akello")

class ConfigurationResponse(BaseModel):
    """API configuration response model."""
    assistant_name: str = Field(..., description="Assistant name")
    model: str = Field(..., description="AI model name")
    response_modalities: List[str] = Field(..., description="Supported response types")
    conversation_style: str = Field(..., description="Conversation style")
    api_version: str = Field(..., description="API version")
    server: Dict[str, Any] = Field(..., description="Server configuration")
    database: Dict[str, Any] = Field(..., description="Database configuration")

class EndpointsResponse(BaseModel):
    """Available endpoints response model."""
    endpoints: Dict[str, str] = Field(..., description="Available HTTP endpoints")
    websocket: Dict[str, Any] = Field(..., description="WebSocket endpoint information")

# --- Health Check Models ---

class SystemHealthResponse(HealthStatus):
    """Comprehensive system health response model."""
    database: Dict[str, Any] = Field(..., description="Database connection status and details")
    ai_model: Dict[str, Any] = Field(..., description="AI model availability and configuration")
    server: Dict[str, Any] = Field(..., description="Server runtime information")

class ModelHealthResponse(HealthStatus):
    """AI model health response model."""
    model_config = {"protected_namespaces": ()}
    
    model_name: str = Field(..., description="Name of the AI model", example="gemini-2.0-flash-exp")
    model_available: bool = Field(..., description="Whether the model is accessible")
    response_modalities: List[str] = Field(..., description="Supported response types", example=["AUDIO"])

class DatabaseHealthResponse(HealthStatus):
    """Database health response model."""
    connected: bool = Field(..., description="Database connection status")
    host: str = Field(..., description="Database host")
    port: int = Field(..., description="Database port")
    database_name: str = Field(..., description="Database name")

# --- WebSocket Message Models ---

class WebSocketMessage(BaseModel):
    """Base WebSocket message format."""
    type: str = Field(..., description="Message type")
    
    class Config:
        """Pydantic configuration."""
        schema_extra = {
            "description": "Base WebSocket message format for all communications"
        }

class AudioMessage(WebSocketMessage):
    """Audio WebSocket message format."""
    type: str = Field(default="audio", description="Message type for audio data")
    payload: str = Field(..., description="Base64 encoded PCM audio data")
    
    class Config:
        """Pydantic configuration with examples."""
        schema_extra = {
            "example": {
                "type": "audio",
                "payload": "base64-encoded-pcm-data-here"
            }
        }

class TextMessage(WebSocketMessage):
    """Text WebSocket message format."""
    type: str = Field(default="text", description="Message type for text data")
    payload: str = Field(..., description="Text content")
    
    class Config:
        """Pydantic configuration with examples."""
        schema_extra = {
            "example": {
                "type": "text",
                "payload": "Hello, how can I help you today?"
            }
        }

class AudioSignal(WebSocketMessage):
    """Audio signal message format."""
    type: str = Field(..., description="Signal type", example="audio_start")
    
    class Config:
        """Pydantic configuration with examples.""" 
        schema_extra = {
            "examples": [
                {"type": "audio_start"},
                {"type": "audio_end"}
            ]
        }

# --- Database Models ---

class ConversationTurn(BaseModel):
    """Model for conversation turn data."""
    session_id: str = Field(..., description="Unique session identifier")
    speaker: str = Field(..., description="Speaker type", example="user")
    text_content: Optional[str] = Field(None, description="Text content of the turn")
    audio_data: Optional[str] = Field(None, description="Base64 encoded audio data")
    metadata: Dict[str, Any] = Field(default_factory=dict, description="Additional metadata")
    timestamp: datetime = Field(default_factory=datetime.utcnow, description="Turn timestamp")
    assistant_name: str = Field(..., description="Name of the assistant")

class SessionInfo(BaseModel):
    """Model for session information."""
    session_id: str = Field(..., description="Unique session identifier")
    created_at: datetime = Field(default_factory=datetime.utcnow, description="Session creation time")
    total_turns: int = Field(default=0, description="Total conversation turns")
    last_activity: datetime = Field(default_factory=datetime.utcnow, description="Last activity timestamp")

# --- Error Models ---

class ErrorResponse(BaseModel):
    """Error response model."""
    success: bool = Field(default=False, description="Success status")
    error: str = Field(..., description="Error type")
    message: str = Field(..., description="Error message")
    details: Optional[Dict[str, Any]] = Field(None, description="Additional error details")
    timestamp: str = Field(default_factory=lambda: datetime.utcnow().isoformat() + "Z")

class ValidationError(BaseModel):
    """Validation error model."""
    field: str = Field(..., description="Field that failed validation")
    message: str = Field(..., description="Validation error message")
    value: Any = Field(..., description="Value that failed validation")

# --- Audio Configuration Models ---

class AudioConfig(BaseModel):
    """Audio configuration model."""
    sample_rate: int = Field(default=24000, description="Audio sample rate in Hz")
    channels: int = Field(default=1, description="Number of audio channels")
    bit_depth: int = Field(default=16, description="Audio bit depth")
    format: str = Field(default="PCM", description="Audio format")

class AudioSpecification(BaseModel):
    """Audio specification model for documentation."""
    input_format: str = Field(..., description="Input audio format", example="16-bit PCM, mono")
    output_format: str = Field(..., description="Output audio format", example="16-bit WAV, mono, 24kHz")
    supported_sample_rates: List[int] = Field(..., description="Supported sample rates", example=[16000, 24000, 44100])
    max_duration: Optional[int] = Field(None, description="Maximum audio duration in seconds")

# --- System Information Models ---

class SystemInfo(BaseModel):
    """System information model."""
    python_version: str = Field(..., description="Python version")
    api_version: str = Field(..., description="API version")
    uptime: Optional[str] = Field(None, description="Server uptime")
    memory_usage: Optional[Dict[str, Any]] = Field(None, description="Memory usage statistics")
    cpu_usage: Optional[float] = Field(None, description="CPU usage percentage")

class DatabaseStats(BaseModel):
    """Database statistics model."""
    total_sessions: int = Field(default=0, description="Total number of sessions")
    total_turns: int = Field(default=0, description="Total conversation turns")
    database_size: Optional[str] = Field(None, description="Database size")
    collections: Dict[str, int] = Field(default_factory=dict, description="Collection document counts")

# --- Response Wrapper Models ---

class HealthCheckResponse(BaseModel):
    """Wrapper for health check responses."""
    status: str = Field(..., description="Overall system health")
    components: Dict[str, Any] = Field(..., description="Individual component health")
    timestamp: str = Field(..., description="Health check timestamp")
    
class DataResponse(BaseModel):
    """Generic data response wrapper."""
    data: Any = Field(..., description="Response data")
    meta: Optional[Dict[str, Any]] = Field(None, description="Response metadata")
    links: Optional[Dict[str, str]] = Field(None, description="Related links")