"""
WebSocket handler for Akello Voice Assistant Backend API.

This module handles real-time voice communication through WebSocket connections,
managing bidirectional audio streaming between clients and the AI assistant.
"""

import asyncio
import base64
import time
from datetime import datetime
from fastapi import WebSocket, WebSocketDisconnect

from google import genai
from config import config
from database import db_manager
from utils import create_wav_header, setup_task_group_support
from logger import get_logger, log_websocket_event, log_ai_interaction

# Set up module logger
logger = get_logger(__name__)

class WebSocketHandler:
    """Handles WebSocket connections for real-time voice communication."""
    
    def __init__(self):
        """Initialize the WebSocket handler."""
        # Set up TaskGroup support for older Python versions
        setup_task_group_support()
        
        # AI configuration
        self.model = config.MODEL
        self.ai_config = config.get_gemini_config()
        
        logger.info(f"🔧 WebSocket handler initialized with model: {self.model}")
    
    async def handle_connection(self, websocket: WebSocket):
        """
        Handle a new WebSocket connection.
        
        Args:
            websocket: FastAPI WebSocket connection
        """
        await websocket.accept()
        client_ip = websocket.client.host if websocket.client else "unknown"
        
        # Create a unique session ID for this conversation
        session_id = db_manager.create_session_id()
        
        # Enhanced logging for connection
        log_websocket_event("connect", session_id, f"from {client_ip}")
        logger.info(f"🔗 New WebSocket connection established")
        logger.info(f"👤 Client: {client_ip}")
        logger.info(f"🆔 Session: {session_id}")
        log_websocket_event("session_start", session_id, f"AI model: {self.model}")
        
        # Variables to track current conversation turns
        current_user_turn = {"audio_chunks": [], "start_time": None}
        current_ai_turn = {"audio_data": None, "text_content": None, "start_time": None}
        
        try:
            # Establish connection with Google AI
            logger.info(f"🤖 Connecting to Google AI model: {self.model}")
            async with genai.Client().aio.live.connect(
                model=self.model, 
                config=self.ai_config
            ) as ai_session:
                
                logger.info(f"✅ Google AI session established successfully")
                log_ai_interaction("session_start", details=f"Model: {self.model}")
                
                # Start bidirectional communication tasks
                await self._handle_bidirectional_communication(
                    websocket=websocket,
                    ai_session=ai_session,
                    session_id=session_id,
                    current_user_turn=current_user_turn,
                    current_ai_turn=current_ai_turn
                )
                
        except WebSocketDisconnect:
            log_websocket_event("disconnect", session_id, "client disconnected")
        except Exception as e:
            logger.error(f"❌ WebSocket error for session {session_id}: {e}")
            log_websocket_event("error", session_id, str(e))
            
            # Try to close websocket gracefully
            try:
                if websocket.client_state.name != "DISCONNECTED":
                    await websocket.close(code=1011, reason=f"Server error: {e}")
            except Exception as close_error:
                logger.error(f"❌ Error closing websocket: {close_error}")
        finally:
            log_websocket_event("session_end", session_id)
    
    async def _handle_bidirectional_communication(
        self,
        websocket: WebSocket,
        ai_session,
        session_id: str,
        current_user_turn: dict,
        current_ai_turn: dict
    ):
        """
        Handle bidirectional communication between client and AI.
        
        Args:
            websocket: WebSocket connection
            ai_session: Google AI session
            session_id: Unique session identifier
            current_user_turn: User turn tracking data
            current_ai_turn: AI turn tracking data
        """
        try:
            async with asyncio.TaskGroup() as tg:
                # Create tasks for both directions
                tg.create_task(self._client_to_ai_stream(
                    websocket, ai_session, session_id, current_user_turn
                ))
                tg.create_task(self._ai_to_client_stream(
                    websocket, ai_session, session_id, current_user_turn, current_ai_turn
                ))
                
        except* WebSocketDisconnect:
            log_websocket_event("disconnect", session_id, "during communication")
        except* Exception as eg:
            logger.error(f"❌ Communication error for session {session_id}: {eg}")
            raise
    
    async def _client_to_ai_stream(
        self,
        websocket: WebSocket,
        ai_session,
        session_id: str,
        current_user_turn: dict
    ):
        """
        Handle audio stream from client to AI.
        
        Args:
            websocket: WebSocket connection
            ai_session: Google AI session  
            session_id: Session identifier
            current_user_turn: User turn tracking data
        """
        try:
            while True:
                # Receive message from client
                data = await websocket.receive_json()
                
                # Extract audio payload
                payload_b64 = data.get("payload")
                if not payload_b64:
                    continue
                
                payload_bytes = base64.b64decode(payload_b64)
                
                if data.get('type') == 'audio':
                    # Track user turn start time
                    if current_user_turn["start_time"] is None:
                        current_user_turn["start_time"] = datetime.utcnow()
                        log_websocket_event("audio_start", session_id, "user speaking")
                        logger.info(f"🎙️ User started speaking in session {session_id}")
                    
                    # Collect audio chunks
                    current_user_turn["audio_chunks"].append(payload_bytes)
                    
                    # Forward to AI
                    await ai_session.send(input={
                        "data": payload_bytes, 
                        "mime_type": "audio/pcm"
                    })
                    
                    # Log audio chunk received
                    logger.info(f"📡 Audio chunk received: {len(payload_bytes)} bytes → forwarded to AI")
                    
        except WebSocketDisconnect:
            log_websocket_event("disconnect", session_id, "client stream ended")
        except Exception as e:
            logger.error(f"❌ Client-to-AI stream error: {e}")
            raise
    
    async def _ai_to_client_stream(
        self,
        websocket: WebSocket,
        ai_session,
        session_id: str,
        current_user_turn: dict,
        current_ai_turn: dict
    ):
        """
        Handle response stream from AI to client.
        
        Args:
            websocket: WebSocket connection
            ai_session: Google AI session
            session_id: Session identifier
            current_user_turn: User turn tracking data
            current_ai_turn: AI turn tracking data
        """
        try:
            while True:
                # Save completed user turn if there's audio data
                if current_user_turn["audio_chunks"]:
                    logger.info(f"💾 Saving user turn: {len(current_user_turn['audio_chunks'])} audio chunks")
                    await self._save_user_turn(session_id, current_user_turn)
                    # Reset user turn
                    current_user_turn["audio_chunks"] = []
                    current_user_turn["start_time"] = None
                
                # Initialize AI turn
                current_ai_turn["start_time"] = datetime.utcnow()
                ai_audio_chunks = []
                ai_text_parts = []
                first_audio_sent = False
                
                # Get AI response
                turn_start_time = time.time()
                logger.info(f"🤖 Requesting AI response for session {session_id}")
                turn = ai_session.receive()
                
                async for response in turn:
                    # Handle audio data
                    if data := response.data:
                        # Send audio_start signal with first audio
                        if not first_audio_sent:
                            await websocket.send_json({"type": "audio_start"})
                            log_websocket_event("audio_start", session_id, "AI responding")
                            first_audio_sent = True
                        
                        # Convert PCM to WAV and send
                        wav_data = create_wav_header(data, sample_rate=config.AUDIO_SAMPLE_RATE)
                        encoded_audio = base64.b64encode(wav_data).decode('utf-8')
                        ai_audio_chunks.append(data)
                        
                        await websocket.send_json({
                            "type": "audio", 
                            "payload": encoded_audio
                        })
                        
                        logger.info(f"🔊 AI audio sent to client: {len(wav_data)} bytes WAV")
                    
                    # Handle text data
                    if text := response.text:
                        ai_text_parts.append(text)
                        await websocket.send_json({
                            "type": "text", 
                            "payload": text
                        })
                        logger.info(f"📝 AI text sent to client: '{text[:50]}{'...' if len(text) > 50 else ''}' ({len(text)} chars)")
                
                # Send audio_end signal when AI turn is complete
                if first_audio_sent:
                    await websocket.send_json({"type": "audio_end"})
                    log_websocket_event("audio_end", session_id, "AI finished")
                
                # Calculate and log AI response time
                turn_duration = time.time() - turn_start_time
                log_ai_interaction("response", turn_duration, f"Audio: {len(ai_audio_chunks)} chunks")
                
                # Save the completed AI turn
                if ai_audio_chunks or ai_text_parts:
                    await self._save_ai_turn(
                        session_id, current_ai_turn, ai_audio_chunks, ai_text_parts
                    )
                
        except WebSocketDisconnect:
            log_websocket_event("disconnect", session_id, "AI stream ended")
        except Exception as e:
            logger.error(f"❌ AI-to-client stream error: {e}")
            raise
    
    async def _save_user_turn(self, session_id: str, current_user_turn: dict):
        """
        Save user conversation turn to database.
        
        Args:
            session_id: Session identifier
            current_user_turn: User turn data
        """
        try:
            user_audio_data = b''.join(current_user_turn["audio_chunks"])
            
            turn_id = db_manager.save_conversation_turn(
                session_id=session_id,
                speaker="user",
                audio_data=user_audio_data,
                text_content="[Audio input - no transcription available]",
                metadata={
                    "audio_size_bytes": len(user_audio_data),
                    "mime_type": "audio/pcm",
                    "chunks_count": len(current_user_turn["audio_chunks"]),
                    "start_time": current_user_turn["start_time"].isoformat() if current_user_turn["start_time"] else None
                }
            )
            
            if turn_id:
                logger.info(f"💾 User turn saved to database: {turn_id}")
            
        except Exception as e:
            logger.error(f"❌ Error saving user turn: {e}")
    
    async def _save_ai_turn(
        self, 
        session_id: str, 
        current_ai_turn: dict, 
        ai_audio_chunks: list, 
        ai_text_parts: list
    ):
        """
        Save AI conversation turn to database.
        
        Args:
            session_id: Session identifier
            current_ai_turn: AI turn data
            ai_audio_chunks: List of audio chunks
            ai_text_parts: List of text parts
        """
        try:
            combined_audio = b''.join(ai_audio_chunks) if ai_audio_chunks else None
            combined_text = ''.join(ai_text_parts) if ai_text_parts else None
            
            turn_id = db_manager.save_conversation_turn(
                session_id=session_id,
                speaker="ai",
                audio_data=combined_audio,
                text_content=combined_text,
                metadata={
                    "audio_size_bytes": len(combined_audio) if combined_audio else 0,
                    "sample_rate": config.AUDIO_SAMPLE_RATE,
                    "text_length": len(combined_text) if combined_text else 0,
                    "audio_chunks_count": len(ai_audio_chunks),
                    "start_time": current_ai_turn["start_time"].isoformat() if current_ai_turn["start_time"] else None
                }
            )
            
            if turn_id:
                logger.info(f"💾 AI turn saved to database: {turn_id}")
            
        except Exception as e:
            logger.error(f"❌ Error saving AI turn: {e}")

# Global WebSocket handler instance
websocket_handler = WebSocketHandler()