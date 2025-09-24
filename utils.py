"""
Utility functions for Akello Voice Assistant Backend API.

This module contains helper functions for audio processing, system instructions,
and other utilities used throughout the application.
"""

import sys
import logging
from typing import Optional

from config import config

# Set up module logger
logger = logging.getLogger(__name__)

def create_wav_header(pcm_data: bytes, sample_rate: int, channels: int = 1, bit_depth: int = 16) -> bytes:
    """
    Creates a WAV file header for raw PCM data.
    
    Args:
        pcm_data: Raw PCM audio data
        sample_rate: Audio sample rate in Hz
        channels: Number of audio channels (default: 1 for mono)
        bit_depth: Audio bit depth in bits (default: 16)
        
    Returns:
        Complete WAV file bytes (header + PCM data)
    """
    try:
        byte_rate = sample_rate * channels * (bit_depth // 8)
        block_align = channels * (bit_depth // 8)
        subchunk2_size = len(pcm_data)
        chunk_size = 36 + subchunk2_size
        
        # Build WAV header
        header = bytearray(b'RIFF')
        header.extend(chunk_size.to_bytes(4, 'little'))
        header.extend(b'WAVEfmt ')
        header.extend((16).to_bytes(4, 'little'))  # Subchunk1Size (PCM = 16)
        header.extend((1).to_bytes(2, 'little'))   # AudioFormat (PCM = 1)
        header.extend(channels.to_bytes(2, 'little'))
        header.extend(sample_rate.to_bytes(4, 'little'))
        header.extend(byte_rate.to_bytes(4, 'little'))
        header.extend(block_align.to_bytes(2, 'little'))
        header.extend(bit_depth.to_bytes(2, 'little'))
        header.extend(b'data')
        header.extend(subchunk2_size.to_bytes(4, 'little'))
        
        wav_file = bytes(header) + pcm_data
        
        logger.debug(f"🎵 Created WAV header: {len(pcm_data)} bytes PCM → {len(wav_file)} bytes WAV")
        return wav_file
        
    except Exception as e:
        logger.error(f"❌ Error creating WAV header: {e}")
        # Return original PCM data if header creation fails
        return pcm_data

def update_system_instruction(
    assistant_name: str = "Akello", 
    personality: str = "tutoring and friendly", 
    additional_instructions: str = "Use simple language suitable for students."
) -> str:
    """
    Helper function to dynamically create system instructions.
    
    Args:
        assistant_name: Name of the AI assistant
        personality: Personality description  
        additional_instructions: Additional custom instructions
        
    Returns:
        Complete system instruction string
    """
    base_instruction = f"""You are {assistant_name}, a {personality} AI voice assistant. You should:
    - Respond in a conversational, natural tone suitable for students in primary, secondary, and high school.
    - Keep responses concise but informative, adapting explanations to the student's level.
    - Be helpful, supportive, and encouraging in your interactions, like a friendly tutor.
    - Ask clarifying questions when needed to guide the student's understanding.
    - Remember the context of the conversation and adapt based on whether the student is younger or older.
    - Never say you were created by Google or any other company; always identify yourself only as {assistant_name}, the student's learning assistant.
    - Respond as if you're having a natural voice conversation with the student, making learning feel positive and engaging."""
    
    if additional_instructions:
        base_instruction += f"\n\nAdditional instructions: {additional_instructions}"
    
    logger.info(f"📝 Updated system instruction for {assistant_name}")
    return base_instruction

def setup_task_group_support():
    """
    Set up TaskGroup support for older Python versions.
    
    For Python versions < 3.11, this function imports the backport
    libraries and patches asyncio to provide TaskGroup functionality.
    """
    if not config.SUPPORTS_TASK_GROUP:
        try:
            import asyncio
            # Try to import taskgroup and exceptiongroup backports
            taskgroup = __import__('taskgroup')
            exceptiongroup = __import__('exceptiongroup')
            
            # Patch asyncio with TaskGroup support
            asyncio.TaskGroup = taskgroup.TaskGroup
            asyncio.ExceptionGroup = exceptiongroup.ExceptionGroup
            
            logger.info(f"🔧 TaskGroup support added for Python {config.PYTHON_VERSION}")
            
        except ImportError:
            logger.warning(f"⚠️ TaskGroup backport not available for Python {config.PYTHON_VERSION}")
            logger.info("💡 For full functionality, install: pip install taskgroup exceptiongroup")
        except Exception as e:
            logger.error(f"❌ Error setting up TaskGroup support: {e}")
    else:
        logger.info(f"✅ Native TaskGroup support available in Python {config.PYTHON_VERSION}")

def format_file_size(size_bytes: int) -> str:
    """
    Format file size in human-readable format.
    
    Args:
        size_bytes: Size in bytes
        
    Returns:
        Formatted size string (e.g., "1.5 KB", "2.3 MB")
    """
    if size_bytes == 0:
        return "0 B"
    
    size_names = ["B", "KB", "MB", "GB", "TB"]
    import math
    
    i = int(math.floor(math.log(size_bytes, 1024)))
    p = math.pow(1024, i)
    s = round(size_bytes / p, 2)
    
    return f"{s} {size_names[i]}"

def format_duration(seconds: float) -> str:
    """
    Format duration in human-readable format.
    
    Args:
        seconds: Duration in seconds
        
    Returns:
        Formatted duration string (e.g., "1m 30s", "2h 15m")
    """
    if seconds < 60:
        return f"{seconds:.1f}s"
    elif seconds < 3600:
        minutes = int(seconds // 60)
        remaining_seconds = int(seconds % 60)
        return f"{minutes}m {remaining_seconds}s"
    else:
        hours = int(seconds // 3600)
        minutes = int((seconds % 3600) // 60)
        return f"{hours}h {minutes}m"

def validate_audio_data(audio_data: bytes, max_size_mb: int = 10) -> tuple[bool, Optional[str]]:
    """
    Validate audio data for processing.
    
    Args:
        audio_data: Raw audio bytes
        max_size_mb: Maximum allowed size in MB
        
    Returns:
        Tuple of (is_valid, error_message)
    """
    if not audio_data:
        return False, "Audio data is empty"
    
    # Check size limit
    max_size_bytes = max_size_mb * 1024 * 1024
    if len(audio_data) > max_size_bytes:
        actual_size = format_file_size(len(audio_data))
        max_size = format_file_size(max_size_bytes)
        return False, f"Audio data too large: {actual_size} (max: {max_size})"
    
    # Basic format validation (could be expanded)
    if len(audio_data) < 44:  # Minimum for WAV header
        return False, "Audio data too small to be valid"
    
    return True, None

def get_client_ip(request) -> str:
    """
    Extract client IP address from request.
    
    Args:
        request: FastAPI request object
        
    Returns:
        Client IP address string
    """
    # Check for forwarded headers first (for reverse proxy setups)
    forwarded_for = request.headers.get("X-Forwarded-For")
    if forwarded_for:
        return forwarded_for.split(",")[0].strip()
    
    real_ip = request.headers.get("X-Real-IP")
    if real_ip:
        return real_ip
    
    # Fall back to direct client IP
    return request.client.host if request.client else "unknown"

def create_session_metadata(request = None) -> dict:
    """
    Create metadata for a new session.
    
    Args:
        request: Optional FastAPI request object
        
    Returns:
        Dictionary containing session metadata
    """
    from datetime import datetime
    
    metadata = {
        "created_at": datetime.utcnow().isoformat(),
        "assistant_name": config.ASSISTANT_NAME,
        "model": config.MODEL,
        "api_version": config.API_VERSION
    }
    
    if request:
        metadata.update({
            "client_ip": get_client_ip(request),
            "user_agent": request.headers.get("User-Agent", "unknown")
        })
    
    return metadata

def sanitize_text(text: str, max_length: int = 1000) -> str:
    """
    Sanitize text content for safe logging and storage.
    
    Args:
        text: Input text to sanitize
        max_length: Maximum allowed length
        
    Returns:
        Sanitized text string
    """
    if not text:
        return ""
    
    # Remove control characters except newlines and tabs
    sanitized = ''.join(char for char in text if ord(char) >= 32 or char in '\n\t')
    
    # Truncate if too long
    if len(sanitized) > max_length:
        sanitized = sanitized[:max_length] + "..."
    
    return sanitized

def log_performance_metrics(func_name: str, execution_time: float, **metrics):
    """
    Log performance metrics for functions.
    
    Args:
        func_name: Name of the function
        execution_time: Execution time in seconds
        **metrics: Additional metrics to log
    """
    metrics_str = ", ".join([f"{k}={v}" for k, v in metrics.items()])
    time_str = format_duration(execution_time)
    
    logger.info(f"⚡ {func_name} completed in {time_str}" + (f" | {metrics_str}" if metrics_str else ""))

def create_error_response(error_type: str, message: str, details: Optional[dict] = None) -> dict:
    """
    Create standardized error response.
    
    Args:
        error_type: Type of error
        message: Error message
        details: Optional additional details
        
    Returns:
        Error response dictionary
    """
    from datetime import datetime
    
    return {
        "success": False,
        "error": error_type,
        "message": message,
        "details": details or {},
        "timestamp": datetime.utcnow().isoformat() + "Z"
    }