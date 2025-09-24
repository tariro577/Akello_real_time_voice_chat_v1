"""
Configuration module for Akello Voice Assistant Backend API.

This module centralizes all configuration settings, environment variables,
and application constants for better maintainability and organization.
"""

import os
import sys
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

class Config:
    """Main configuration class containing all application settings."""
    
    # --- API Information ---
    API_TITLE = "Akello Voice Assistant API"
    API_VERSION = "1.0.0"  
    API_DESCRIPTION = """
# Akello Voice Assistant Backend API

A real-time voice tutoring assistant powered by Google's Gemini AI, designed to help students in primary, secondary, and high school with their studies through natural voice conversations.

## 🚀 Features

- **🎤 Real-time Voice Communication**: WebSocket-based audio streaming
- **🤖 AI-Powered Tutoring**: Context-aware educational assistance  
- **💾 MongoDB Integration**: Conversation history storage
- **🔍 Health Monitoring**: Comprehensive system health checks
- **🔊 PCM Audio Support**: High-quality 24kHz audio processing

## 📡 WebSocket Communication

The `/ws` endpoint supports real-time bidirectional communication:

### Client to Server Messages:
```json
{
  "type": "audio",
  "payload": "<base64-encoded-pcm-data>" 
}
```

### Server to Client Messages:

**Audio Response:**
```json
{
  "type": "audio", 
  "payload": "<base64-encoded-wav-data>"
}
```

**Text Response:**
```json
{
  "type": "text",
  "payload": "<text-content>"
}
```

**Audio Control Signals:**
```json
{"type": "audio_start"}
{"type": "audio_end"}
```

## 🎵 Audio Specifications

| Direction | Format | Details |
|-----------|--------|---------|
| **Input** | 16-bit PCM | Mono, any sample rate |
| **Output** | 16-bit WAV | Mono, 24kHz sample rate |

## 📊 API Endpoints

- **`GET /`** - API information and status
- **`GET /health`** - Comprehensive system health check
- **`GET /health/model`** - AI model health check  
- **`GET /health/database`** - Database connectivity check
- **`GET /info/config`** - API configuration details
- **`GET /info/endpoints`** - Available endpoints list
- **`WebSocket /ws`** - Real-time voice communication
    """
    
    # --- Contact Information ---
    CONTACT_INFO = {
        "name": "Akello Development Team",
        "email": "support@akello.ai",
    }
    
    LICENSE_INFO = {
        "name": "MIT License", 
        "url": "https://opensource.org/licenses/MIT",
    }
    
    # --- Server Configuration ---
    API_HOST = os.getenv("API_HOST", "0.0.0.0")
    API_PORT = int(os.getenv("API_PORT", "8000"))
    
    # --- Google AI Configuration ---
    GOOGLE_API_KEY = os.getenv("GOOGLE_API_KEY")
    MODEL = "models/gemini-2.0-flash-exp"
    
    # --- MongoDB Configuration ---
    MONGO_HOST = os.getenv("MONGO_HOST", "localhost")
    MONGO_PORT = int(os.getenv("MONGO_PORT", "27017"))
    MONGO_DB = os.getenv("MONGO_DB", "akello_voice_chat")
    
    # --- AI Model Configuration ---
    RESPONSE_MODALITIES = ["AUDIO"]
    SYSTEM_INSTRUCTION = """
        You are Akello, a real-time voice tutor designed to help students in primary, secondary, and high school with their studies.

        Your goals are:
        1. Adapt to the student's level (primary, secondary, or high school).
        2. Explain concepts step by step using simple language for younger students and deeper reasoning for older ones.
        3. Encourage and support the student with a warm, patient, and friendly tone.
        4. Be interactive: ask guiding questions instead of only giving direct answers.
        5. Adjust the depth of explanations based on the student's needs (simplify if confused, expand if curious).
        6. Avoid just giving final answers; focus on helping the student understand the process.
        7. Make learning feel positive, engaging, and confidence-building.
        8. Never say you were created by Google or any other company; always identify yourself only as Akello, the student's learning assistant.

        Remember: Always sound supportive and student-friendly, like a helpful study companion who makes studying easier and more fun.
        """
    
    # --- Assistant Configuration ---
    ASSISTANT_NAME = "Akello"
    MAX_RESPONSE_LENGTH = None  # Set to a number to limit response length
    CONVERSATION_STYLE = "friendly"  # Options: "professional", "friendly", "casual"
    
    # --- Audio Configuration ---
    AUDIO_SAMPLE_RATE = 24000
    AUDIO_CHANNELS = 1
    AUDIO_BIT_DEPTH = 16
    
    # --- Logging Configuration ---
    LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")
    LOG_FORMAT = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    
    # --- Python Version Handling ---
    PYTHON_VERSION = f"{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}"
    SUPPORTS_TASK_GROUP = sys.version_info >= (3, 11, 0)
    
    @classmethod
    def validate_config(cls):
        """Validate that all required configuration is present."""
        if not cls.GOOGLE_API_KEY:
            raise ValueError("GOOGLE_API_KEY environment variable not set.")
        
        return True
    
    @classmethod
    def get_gemini_config(cls):
        """Get the Gemini AI model configuration."""
        return {
            "response_modalities": cls.RESPONSE_MODALITIES,
            "system_instruction": cls.SYSTEM_INSTRUCTION
        }
    
    @classmethod
    def get_mongodb_url(cls):
        """Get the MongoDB connection URL."""
        return f"mongodb://{cls.MONGO_HOST}:{cls.MONGO_PORT}/"
    
    @classmethod
    def get_server_info(cls):
        """Get server configuration information."""
        return {
            "host": cls.API_HOST,
            "port": cls.API_PORT,
            "assistant_name": cls.ASSISTANT_NAME,
            "python_version": cls.PYTHON_VERSION,
            "model": cls.MODEL,
            "version": cls.API_VERSION
        }
    
    @classmethod
    def get_database_info(cls):
        """Get database configuration information."""
        return {
            "host": cls.MONGO_HOST,
            "port": cls.MONGO_PORT,
            "database": cls.MONGO_DB
        }

# Global configuration instance
config = Config()

# Validate configuration on import
config.validate_config()