"""
Database module for Akello Voice Assistant Backend API.

This module handles all MongoDB operations including connection management,
conversation history storage, and database health monitoring.
"""

import base64
import logging
from datetime import datetime
from typing import Optional, List, Dict, Any
from pymongo import MongoClient
from pymongo.errors import ConnectionFailure, ServerSelectionTimeoutError

from config import config

# Set up module logger
logger = logging.getLogger(__name__)

class DatabaseManager:
    """MongoDB database manager for the Akello Voice Assistant."""
    
    def __init__(self):
        """Initialize the database manager."""
        self.client: Optional[MongoClient] = None
        self.db = None
        self.chat_history_collection = None
        self._connect()
    
    def _connect(self):
        """Establish connection to MongoDB."""
        try:
            logger.info(f"🔌 Connecting to MongoDB at {config.MONGO_HOST}:{config.MONGO_PORT}")
            
            self.client = MongoClient(
                config.get_mongodb_url(),
                serverSelectionTimeoutMS=5000  # 5 second timeout
            )
            
            # Test the connection
            self.client.admin.command('ping')
            
            # Set up database and collections
            self.db = self.client[config.MONGO_DB]
            self.chat_history_collection = self.db.chat_history
            
            logger.info(f"✅ Successfully connected to MongoDB at {config.MONGO_HOST}:{config.MONGO_PORT}")
            logger.info(f"📊 Using database: {config.MONGO_DB}")
            
        except (ConnectionFailure, ServerSelectionTimeoutError) as e:
            logger.error(f"❌ Failed to connect to MongoDB at {config.MONGO_HOST}:{config.MONGO_PORT}")
            logger.error(f"🔍 Error details: {str(e)}")
            
            self.client = None
            self.db = None
            self.chat_history_collection = None
    
    def is_connected(self) -> bool:
        """Check if database is connected."""
        return self.client is not None
    
    def get_health_status(self) -> Dict[str, Any]:
        """Get detailed database health status."""
        if not self.client:
            return {
                "connected": False,
                "host": config.MONGO_HOST,
                "port": config.MONGO_PORT,
                "database": config.MONGO_DB,
                "status": "unhealthy",
                "error": "No database connection"
            }
        
        try:
            # Test the connection with a ping
            self.client.admin.command('ping')
            
            # Get collection stats
            collections_info = {}
            if self.chat_history_collection:
                collections_info["chat_history"] = self.chat_history_collection.count_documents({})
            
            return {
                "connected": True,
                "host": config.MONGO_HOST,
                "port": config.MONGO_PORT,
                "database": config.MONGO_DB,
                "status": "healthy",
                "ping_successful": True,
                "collections": collections_info
            }
            
        except Exception as e:
            logger.error(f"❌ Database health check failed: {str(e)}")
            return {
                "connected": False,
                "host": config.MONGO_HOST,
                "port": config.MONGO_PORT,
                "database": config.MONGO_DB,
                "status": "unhealthy",
                "error": str(e),
                "ping_successful": False
            }
    
    def create_session_id(self) -> str:
        """Generate a unique session ID for each conversation."""
        import uuid
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        unique_id = str(uuid.uuid4())[:8]
        session_id = f"session_{timestamp}_{unique_id}"
        
        logger.info(f"🆔 Created new session: {session_id}")
        return session_id
    
    def save_conversation_turn(
        self, 
        session_id: str, 
        speaker: str, 
        audio_data: Optional[bytes] = None, 
        text_content: Optional[str] = None, 
        metadata: Optional[Dict[str, Any]] = None
    ) -> Optional[str]:
        """
        Save a complete conversation turn to MongoDB.
        
        Args:
            session_id: Unique identifier for the conversation session
            speaker: 'user' or 'ai'
            audio_data: Raw audio bytes (will be base64 encoded for storage)
            text_content: Text transcription or response
            metadata: Additional metadata like audio duration, sample rate, etc.
            
        Returns:
            MongoDB ObjectId as string if successful, None otherwise
        """
        if not self.is_connected():
            logger.warning("⚠️ MongoDB not connected, cannot save conversation turn")
            return None
        
        try:
            # Encode audio data as base64 for storage if provided
            encoded_audio = None
            audio_size = 0
            if audio_data:
                encoded_audio = base64.b64encode(audio_data).decode('utf-8')
                audio_size = len(audio_data)
            
            conversation_document = {
                "session_id": session_id,
                "timestamp": datetime.utcnow(),
                "speaker": speaker,  # 'user' or 'ai'
                "text_content": text_content,
                "audio_data": encoded_audio,  # base64 encoded audio
                "metadata": metadata or {},
                "assistant_name": config.ASSISTANT_NAME,
                "audio_size_bytes": audio_size
            }
            
            result = self.chat_history_collection.insert_one(conversation_document)
            
            # Log with appropriate emoji based on speaker
            speaker_emoji = "🎤" if speaker == "user" else "🤖"
            content_info = f"text({len(text_content)} chars)" if text_content else ""
            audio_info = f"audio({audio_size} bytes)" if audio_data else ""
            content_summary = ", ".join(filter(None, [content_info, audio_info]))
            
            logger.info(f"💾 {speaker_emoji} Saved {speaker} turn: {content_summary} [ID: {result.inserted_id}]")
            return str(result.inserted_id)
            
        except Exception as e:
            logger.error(f"❌ Error saving conversation turn: {e}")
            return None
    
    def update_conversation_turn(
        self, 
        turn_id: str, 
        audio_data: Optional[bytes] = None, 
        text_content: Optional[str] = None, 
        metadata_update: Optional[Dict[str, Any]] = None
    ) -> bool:
        """
        Update an existing conversation turn with additional data.
        
        Args:
            turn_id: The MongoDB ObjectId of the turn to update
            audio_data: Additional or updated audio data
            text_content: Additional or updated text content
            metadata_update: Additional metadata to merge
            
        Returns:
            True if update successful, False otherwise
        """
        if not self.is_connected():
            logger.warning("⚠️ MongoDB not connected, cannot update conversation turn")
            return False
        
        try:
            from bson import ObjectId
            
            update_data = {}
            
            if audio_data:
                encoded_audio = base64.b64encode(audio_data).decode('utf-8')
                update_data["audio_data"] = encoded_audio
                update_data["audio_size_bytes"] = len(audio_data)
                
            if text_content:
                update_data["text_content"] = text_content
                
            if metadata_update:
                update_data["metadata"] = metadata_update
            
            if update_data:
                result = self.chat_history_collection.update_one(
                    {"_id": ObjectId(turn_id)},
                    {"$set": update_data}
                )
                
                if result.modified_count > 0:
                    logger.info(f"📝 Updated conversation turn {turn_id}")
                    return True
                else:
                    logger.warning(f"⚠️ No document updated for turn {turn_id}")
                    return False
        
        except Exception as e:
            logger.error(f"❌ Error updating conversation turn: {e}")
            return False
    
    def get_session_history(self, session_id: str) -> List[Dict[str, Any]]:
        """
        Retrieve chat history for a specific session.
        
        Args:
            session_id: Unique session identifier
            
        Returns:
            List of conversation turns sorted by timestamp
        """
        if not self.is_connected():
            logger.warning("⚠️ MongoDB not connected, cannot retrieve session history")
            return []
        
        try:
            history = list(
                self.chat_history_collection.find(
                    {"session_id": session_id}
                ).sort("timestamp", 1)
            )
            
            logger.info(f"📚 Retrieved {len(history)} turns for session {session_id}")
            return history
            
        except Exception as e:
            logger.error(f"❌ Error retrieving session history: {e}")
            return []
    
    def get_recent_sessions(self, limit: int = 10) -> List[Dict[str, Any]]:
        """
        Get information about recent sessions.
        
        Args:
            limit: Maximum number of sessions to return
            
        Returns:
            List of session information
        """
        if not self.is_connected():
            return []
        
        try:
            pipeline = [
                {
                    "$group": {
                        "_id": "$session_id",
                        "created_at": {"$min": "$timestamp"},
                        "last_activity": {"$max": "$timestamp"},
                        "total_turns": {"$sum": 1},
                        "assistant_name": {"$first": "$assistant_name"}
                    }
                },
                {"$sort": {"last_activity": -1}},
                {"$limit": limit}
            ]
            
            sessions = list(self.chat_history_collection.aggregate(pipeline))
            logger.info(f"📊 Retrieved {len(sessions)} recent sessions")
            return sessions
            
        except Exception as e:
            logger.error(f"❌ Error retrieving recent sessions: {e}")
            return []
    
    def get_database_stats(self) -> Dict[str, Any]:
        """Get database statistics."""
        if not self.is_connected():
            return {"error": "Database not connected"}
        
        try:
            stats = {
                "total_documents": self.chat_history_collection.count_documents({}),
                "database_name": self.db.name,
                "collections": {}
            }
            
            # Get collection stats
            for collection_name in self.db.list_collection_names():
                collection = self.db[collection_name]
                stats["collections"][collection_name] = collection.count_documents({})
            
            # Get unique sessions count
            unique_sessions = len(self.chat_history_collection.distinct("session_id"))
            stats["unique_sessions"] = unique_sessions
            
            logger.info(f"📈 Database stats: {stats['total_documents']} documents, {unique_sessions} sessions")
            return stats
            
        except Exception as e:
            logger.error(f"❌ Error retrieving database stats: {e}")
            return {"error": str(e)}
    
    def cleanup_old_sessions(self, days_old: int = 30) -> int:
        """
        Clean up old sessions older than specified days.
        
        Args:
            days_old: Number of days to keep sessions
            
        Returns:
            Number of documents deleted
        """
        if not self.is_connected():
            return 0
        
        try:
            from datetime import timedelta
            
            cutoff_date = datetime.utcnow() - timedelta(days=days_old)
            
            result = self.chat_history_collection.delete_many({
                "timestamp": {"$lt": cutoff_date}
            })
            
            deleted_count = result.deleted_count
            if deleted_count > 0:
                logger.info(f"🧹 Cleaned up {deleted_count} old conversation turns")
            
            return deleted_count
            
        except Exception as e:
            logger.error(f"❌ Error during cleanup: {e}")
            return 0
    
    def close_connection(self):
        """Close the database connection."""
        if self.client:
            self.client.close()
            logger.info("🔌 MongoDB connection closed")

# Global database manager instance
db_manager = DatabaseManager()