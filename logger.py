"""
Enhanced logging configuration for Akello Voice Assistant Backend API.

This module provides a professional logging setup with colored output,
structured formatting, and smart terminal display for better debugging
and monitoring experience.
"""

import logging
import sys
from datetime import datetime
from typing import Optional

from config import config

# ANSI color codes for colored terminal output
class Colors:
    """ANSI color codes for terminal output."""
    RESET = '\033[0m'
    BOLD = '\033[1m'
    DIM = '\033[2m'
    
    # Standard colors
    BLACK = '\033[30m'
    RED = '\033[31m'
    GREEN = '\033[32m'
    YELLOW = '\033[33m'
    BLUE = '\033[34m'
    MAGENTA = '\033[35m'
    CYAN = '\033[36m'
    WHITE = '\033[37m'
    
    # Bright colors
    BRIGHT_BLACK = '\033[90m'
    BRIGHT_RED = '\033[91m'
    BRIGHT_GREEN = '\033[92m'
    BRIGHT_YELLOW = '\033[93m'
    BRIGHT_BLUE = '\033[94m'
    BRIGHT_MAGENTA = '\033[95m'
    BRIGHT_CYAN = '\033[96m'
    BRIGHT_WHITE = '\033[97m'
    
    # Background colors
    BG_RED = '\033[41m'
    BG_GREEN = '\033[42m'
    BG_YELLOW = '\033[43m'
    BG_BLUE = '\033[44m'

class ColoredFormatter(logging.Formatter):
    """Custom formatter with colored output and emojis."""
    
    # Level-specific formatting
    LEVEL_COLORS = {
        logging.DEBUG: Colors.BRIGHT_BLACK,
        logging.INFO: Colors.BRIGHT_BLUE,
        logging.WARNING: Colors.BRIGHT_YELLOW,
        logging.ERROR: Colors.BRIGHT_RED,
        logging.CRITICAL: Colors.BG_RED + Colors.BRIGHT_WHITE,
    }
    
    LEVEL_EMOJIS = {
        logging.DEBUG: "🔍",
        logging.INFO: "ℹ️",
        logging.WARNING: "⚠️",
        logging.ERROR: "❌",
        logging.CRITICAL: "🚨",
    }
    
    def __init__(self, use_colors: bool = True, use_emojis: bool = True):
        """
        Initialize the colored formatter.
        
        Args:
            use_colors: Whether to use ANSI color codes
            use_emojis: Whether to use emoji indicators
        """
        self.use_colors = use_colors
        self.use_emojis = use_emojis
        
        # Base format without colors
        base_format = "%(asctime)s | %(name)s | %(levelname)s | %(message)s"
        super().__init__(base_format, datefmt="%H:%M:%S")
    
    def format(self, record):
        """Format log record with colors and emojis."""
        # Make a copy to avoid modifying the original record
        record_copy = logging.makeLogRecord(record.__dict__)
        
        # Add emoji if enabled
        if self.use_emojis:
            emoji = self.LEVEL_EMOJIS.get(record_copy.levelno, "")
            if emoji:
                record_copy.msg = f"{emoji} {record_copy.msg}"
        
        # Apply base formatting
        formatted = super().format(record_copy)
        
        # Add colors if enabled and terminal supports it
        if self.use_colors and self._supports_color():
            level_color = self.LEVEL_COLORS.get(record_copy.levelno, "")
            if level_color:
                # Color the level name
                level_name = record_copy.levelname
                colored_level = f"{level_color}{level_name}{Colors.RESET}"
                formatted = formatted.replace(level_name, colored_level)
                
                # Color the timestamp
                timestamp = record_copy.asctime
                colored_timestamp = f"{Colors.DIM}{timestamp}{Colors.RESET}"
                formatted = formatted.replace(timestamp, colored_timestamp)
                
                # Color the logger name
                logger_name = record_copy.name
                colored_name = f"{Colors.CYAN}{logger_name}{Colors.RESET}"
                formatted = formatted.replace(logger_name, colored_name)
        
        return formatted
    
    def _supports_color(self) -> bool:
        """Check if the terminal supports color output."""
        # Check if we're in a terminal
        if not hasattr(sys.stdout, 'isatty') or not sys.stdout.isatty():
            return False
        
        # Check environment variables
        term = os.getenv('TERM', '').lower()
        if 'color' in term or 'xterm' in term or 'screen' in term:
            return True
        
        # Check for Windows terminal support
        if sys.platform == 'win32':
            try:
                import colorama
                return True
            except ImportError:
                pass
        
        return True  # Assume support by default

class AkelloLogger:
    """Enhanced logger for Akello Voice Assistant."""
    
    def __init__(self):
        """Initialize the enhanced logger."""
        self.setup_logging()
    
    def setup_logging(self):
        """Set up comprehensive logging configuration."""
        # Clear any existing handlers
        root_logger = logging.getLogger()
        root_logger.handlers.clear()
        
        # Set global log level
        log_level = getattr(logging, config.LOG_LEVEL.upper(), logging.INFO)
        root_logger.setLevel(log_level)
        
        # Create console handler with colored formatter
        console_handler = logging.StreamHandler(sys.stdout)
        console_handler.setLevel(log_level)
        
        # Set up colored formatter
        colored_formatter = ColoredFormatter(
            use_colors=True,
            use_emojis=True
        )
        console_handler.setFormatter(colored_formatter)
        
        # Add handler to root logger
        root_logger.addHandler(console_handler)
        
        # Create file handler for persistent logging (optional)
        try:
            import os
            logs_dir = "logs"
            if not os.path.exists(logs_dir):
                os.makedirs(logs_dir)
            
            log_filename = f"{logs_dir}/akello_{datetime.now().strftime('%Y%m%d')}.log"
            file_handler = logging.FileHandler(log_filename, encoding='utf-8')
            file_handler.setLevel(logging.DEBUG)  # Log everything to file
            
            # File formatter without colors
            file_formatter = logging.Formatter(
                "%(asctime)s | %(name)s | %(levelname)s | %(message)s",
                datefmt="%Y-%m-%d %H:%M:%S"
            )
            file_handler.setFormatter(file_formatter)
            
            root_logger.addHandler(file_handler)
            
        except Exception as e:
            # If file logging fails, continue without it
            console_logger = logging.getLogger(__name__)
            console_logger.warning(f"Could not set up file logging: {e}")
    
    def log_startup_banner(self):
        """Display a professional startup banner."""
        logger = logging.getLogger("akello.startup")
        
        banner = f"""
{Colors.BRIGHT_CYAN}╔══════════════════════════════════════════════════════════════════════════════╗
║                          🎤 AKELLO VOICE ASSISTANT API 🤖                    ║
║                                                                              ║
║  Version: {config.API_VERSION:<10} │ Model: {config.MODEL:<25} ║
║  Host: {config.API_HOST:<13} │ Port: {config.API_PORT:<10}                             ║
║  Database: {config.MONGO_HOST}:{config.MONGO_PORT} │ Python: {config.PYTHON_VERSION:<8}              ║
║                                                                              ║
║  🚀 Starting up...                                                           ║
╚══════════════════════════════════════════════════════════════════════════════╝{Colors.RESET}
        """
        
        # Print banner directly to avoid logger formatting
        print(banner)
        
        # Log structured startup info
        logger.info("🎬 Akello Voice Assistant API starting up")
        logger.info(f"📊 Configuration: {config.ASSISTANT_NAME} v{config.API_VERSION}")
        logger.info(f"🌐 Server: {config.API_HOST}:{config.API_PORT}")
        logger.info(f"🤖 AI Model: {config.MODEL}")
        logger.info(f"💾 Database: {config.MONGO_HOST}:{config.MONGO_PORT}/{config.MONGO_DB}")
        logger.info(f"🐍 Python: {config.PYTHON_VERSION}")
    
    def log_shutdown_banner(self):
        """Display shutdown information."""
        logger = logging.getLogger("akello.shutdown")
        logger.info("🛑 Akello Voice Assistant API shutting down")
        logger.info("👋 Goodbye!")

# Global logger instance
akello_logger = AkelloLogger()

def get_logger(name: str) -> logging.Logger:
    """
    Get a logger instance with the specified name.
    
    Args:
        name: Logger name (usually __name__)
        
    Returns:
        Configured logger instance
    """
    return logging.getLogger(name)

def log_request(method: str, path: str, client_ip: str, status_code: Optional[int] = None):
    """
    Log HTTP request information.
    
    Args:
        method: HTTP method
        path: Request path
        client_ip: Client IP address
        status_code: Response status code (if available)
    """
    logger = get_logger("akello.http")
    
    status_emoji = ""
    if status_code:
        if 200 <= status_code < 300:
            status_emoji = "✅"
        elif 300 <= status_code < 400:
            status_emoji = "↩️"
        elif 400 <= status_code < 500:
            status_emoji = "⚠️"
        else:
            status_emoji = "❌"
    
    status_info = f" [{status_code}]" if status_code else ""
    logger.info(f"{status_emoji} {method} {path} from {client_ip}{status_info}")

def log_websocket_event(event: str, session_id: str, details: str = ""):
    """
    Log WebSocket events.
    
    Args:
        event: Event type (connect, disconnect, message, etc.)
        session_id: Session identifier
        details: Additional event details
    """
    logger = get_logger("akello.websocket")
    
    event_emojis = {
        "connect": "🔌",
        "disconnect": "🔌❌",
        "message": "📨",
        "audio_start": "🎤",
        "audio_end": "🎤✅",
        "error": "❌"
    }
    
    emoji = event_emojis.get(event, "📡")
    details_str = f" | {details}" if details else ""
    logger.info(f"{emoji} WebSocket {event}: {session_id}{details_str}")

def log_ai_interaction(action: str, duration: Optional[float] = None, details: str = ""):
    """
    Log AI interaction events.
    
    Args:
        action: Action type (request, response, error)
        duration: Action duration in seconds
        details: Additional details
    """
    logger = get_logger("akello.ai")
    
    action_emojis = {
        "request": "🤖➡️",
        "response": "🤖⬅️", 
        "session_start": "🚀",
        "session_end": "🏁",
        "error": "❌"
    }
    
    emoji = action_emojis.get(action, "🤖")
    duration_str = f" ({duration:.2f}s)" if duration else ""
    details_str = f" | {details}" if details else ""
    logger.info(f"{emoji} AI {action}{duration_str}{details_str}")

def log_database_operation(operation: str, collection: str, details: str = "", success: bool = True):
    """
    Log database operations.
    
    Args:
        operation: Operation type (insert, update, delete, find)
        collection: Collection name
        details: Additional details
        success: Whether operation was successful
    """
    logger = get_logger("akello.database")
    
    emoji = "💾✅" if success else "💾❌"
    status = "completed" if success else "failed"
    details_str = f" | {details}" if details else ""
    logger.info(f"{emoji} Database {operation} on {collection} {status}{details_str}")

# Import os for file logging
import os