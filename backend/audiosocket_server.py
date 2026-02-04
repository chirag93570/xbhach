import asyncio
import struct
import logging
from typing import Optional, Dict
from datetime import datetime
import os
import httpx
from dotenv import load_dotenv

from whisper_service import WhisperService
from ollama_service import OllamaService
from websocket_manager import websocket_manager
from models import CallStatus, SpeakerType

# Load environment variables
load_dotenv()

logger = logging.getLogger(__name__)

class AudioSocketServer:
    """
    AudioSocket TCP server that receives raw audio from Asterisk.
    Protocol: 3-byte header (Type + Length) + Payload
    
    Frame Types:
    - 0x00: Hangup
    - 0x01: UUID (call identifier)
    - 0x10: Audio (Signed Linear 16-bit PCM, 8kHz)
    """
    
    def __init__(
        self,
        host: str = "0.0.0.0",
        port: int = 9092,
        supabase_url: str = None,
        supabase_key: str = None
    ):
        self.host = host
        self.port = port
        self.server = None
        
        # Services
        self.whisper_service = WhisperService(
            model_size="large-v3",
            device="cuda",
            compute_type="float16"
        )
        self.ollama_service = OllamaService()
        
        # Supabase connection
        self.supabase_url = supabase_url or os.environ.get('SUPABASE_URL')
        self.supabase_key = supabase_key or os.environ.get('SUPABASE_SERVICE_KEY')
        
        if not self.supabase_url or not self.supabase_key:
            raise ValueError("SUPABASE_URL and SUPABASE_SERVICE_KEY must be set in environment or passed as arguments")
        
        # HTTP client for Supabase API
        self.http_client = httpx.AsyncClient(timeout=30.0)
        
        # Active call sessions
        self.active_calls: Dict[str, dict] = {}
        
    async def handle_client(self, reader: asyncio.StreamReader, writer: asyncio.StreamWriter):
        """Handle a single AudioSocket connection from Asterisk."""
        addr = writer.get_extra_info('peername')
        logger.info(f"New AudioSocket connection from {addr}")
        
        call_id = None
        asterisk_uuid = None
        audio_buffer = bytearray()
        call_start_time = datetime.utcnow()
        
        try:
            while True:
                # Read 3-byte header
                header = await reader.readexactly(3)
                if not header:
                    break
                
                # Parse header: Type (1 byte) + Length (2 bytes, big-endian)
                frame_type, payload_length = struct.unpack('!BH', header)
                
                # Read payload
                if payload_length > 0:
                    payload = await reader.readexactly(payload_length)
                else:
                    payload = b''
                
                # Handle frame based on type
                if frame_type == 0x01:  # UUID frame
                    asterisk_uuid = payload.decode('utf-8').strip()
                    logger.info(f"Received UUID: {asterisk_uuid}")
                    
                    # Create or retrieve call record
                    call_id = await self._create_call_record(asterisk_uuid)
                    
                    # Initialize call session
                    self.active_calls[call_id] = {
                        "asterisk_uuid": asterisk_uuid,
                        "audio_buffer": audio_buffer,
                        "start_time": call_start_time,
                        "transcript_segments": [],
                        "last_suggestion_time": 0
                    }
                    
                    # Notify WebSocket clients
                    await websocket_manager.send_call_status(call_id, "active")
                    
                elif frame_type == 0x10:  # Audio frame
                    if call_id:
                        # Accumulate audio
                        audio_buffer.extend(payload)
                        
                        # Process audio in chunks (every 3 seconds)
                        if len(audio_buffer) >= 48000:  # 8000 Hz * 2 bytes * 3 sec
                            await self._process_audio_chunk(call_id, audio_buffer[:48000])
                            # Keep overlap for context
                            audio_buffer = audio_buffer[24000:]  # Keep last 1.5 sec
                    
                elif frame_type == 0x00:  # Hangup frame
                    logger.info(f"Hangup received for call: {call_id}")
                    
                    if call_id:
                        # Process remaining audio
                        if len(audio_buffer) > 0:
                            await self._process_audio_chunk(call_id, bytes(audio_buffer))
                        
                        # Finalize call
                        await self._finalize_call(call_id)
                    
                    break
                
                else:
                    logger.warning(f"Unknown frame type: 0x{frame_type:02x}")
        
        except asyncio.IncompleteReadError:
            logger.info(f"Connection closed by {addr}")
        except Exception as e:
            logger.error(f"Error handling client {addr}: {e}", exc_info=True)
        finally:
            writer.close()
            await writer.wait_closed()
            
            # Clean up call session
            if call_id and call_id in self.active_calls:
                del self.active_calls[call_id]
    
    async def _create_call_record(self, asterisk_uuid: str) -> str:
        """Create a call record in Supabase."""
        import uuid
        
        call_id = str(uuid.uuid4())
        
        call_data = {
            "id": call_id,
            "phone_number": "unknown",  # Will be updated from dialplan if available
            "call_direction": "inbound",
            "timestamp": datetime.utcnow().isoformat(),
            "started_at": datetime.utcnow().isoformat(),
            "duration_seconds": 0,
            "outcome": "Active"
        }
        
        try:
            headers = {
                "apikey": self.supabase_key,
                "Authorization": f"Bearer {self.supabase_key}",
                "Content-Type": "application/json",
                "Prefer": "return=representation"
            }
            
            response = await self.http_client.post(
                f"{self.supabase_url}/rest/v1/ai_call_logs",
                json=call_data,
                headers=headers
            )
            
            if response.status_code in (200, 201):
                logger.info(f"Created call record: {call_id}")
                return call_id
            else:
                logger.error(f"Failed to create call: {response.status_code} - {response.text}")
                return call_id  # Return ID anyway, we'll try to update it later
        except Exception as e:
            logger.error(f"Error creating call record: {e}")
            return call_id
    
    async def _process_audio_chunk(self, call_id: str, audio_data: bytes):
        """Process an audio chunk through Whisper."""
        try:
            call_session = self.active_calls.get(call_id)
            if not call_session:
                return
            
            # Transcribe audio
            async for segment in self.whisper_service.transcribe_chunk(audio_data):
                text = segment["text"]
                if not text:
                    continue
                
                # Create transcript segment
                segment_doc = {
                    "call_id": call_id,
                    "start_offset": segment["start"],
                    "end_offset": segment["end"],
                    "speaker": "unknown",  # TODO: Implement diarization
                    "content": text,
                    "confidence": segment.get("confidence", 0.0),
                    "timestamp": datetime.utcnow().isoformat()
                }
                
                # Save to MongoDB
                await self.db.transcript_segments.insert_one(segment_doc)
                
                # Update full transcript
                await self.db.transcripts.update_one(
                    {"call_id": call_id},
                    {"$set": {
                        "full_text": await self._get_full_transcript(call_id),
                        "updated_at": datetime.utcnow().isoformat()
                    }}
                )
                
                # Store in session
                call_session["transcript_segments"].append(text)
                
                # Send to WebSocket clients
                await websocket_manager.send_transcript_segment(call_id, {
                    "text": text,
                    "start": segment["start"],
                    "end": segment["end"],
                    "speaker": "unknown"
                })
                
                # Generate real-time suggestion every 30 seconds
                current_time = asyncio.get_event_loop().time()
                if current_time - call_session["last_suggestion_time"] > 30:
                    recent_text = " ".join(call_session["transcript_segments"][-10:])
                    if len(recent_text) > 100:  # Only if enough context
                        suggestion = await self.ollama_service.generate_realtime_suggestion(recent_text)
                        await websocket_manager.send_realtime_suggestion(call_id, suggestion)
                        call_session["last_suggestion_time"] = current_time
                
        except Exception as e:
            logger.error(f"Error processing audio chunk: {e}", exc_info=True)
    
    async def _get_full_transcript(self, call_id: str) -> str:
        """Get the complete transcript text."""
        segments = await self.db.transcript_segments.find(
            {"call_id": call_id}
        ).sort("start_offset", 1).to_list(None)
        
        return " ".join([seg["content"] for seg in segments])
    
    async def _finalize_call(self, call_id: str):
        """Finalize call and run AI analysis."""
        try:
            # Get full transcript
            full_transcript = await self._get_full_transcript(call_id)
            
            if not full_transcript.strip():
                logger.warning(f"No transcript available for call {call_id}")
                full_transcript = "[No audio transcribed]"
            
            # Run AI analysis
            analysis = await self.ollama_service.analyze_transcript(full_transcript)
            
            # Update transcript with analysis
            await self.db.transcripts.update_one(
                {"call_id": call_id},
                {"$set": {
                    "json_analysis": analysis,
                    "updated_at": datetime.utcnow().isoformat()
                }}
            )
            
            # Update call status
            call_session = self.active_calls.get(call_id, {})
            duration = (datetime.utcnow() - call_session.get("start_time", datetime.utcnow())).seconds
            
            await self.db.calls.update_one(
                {"_id": call_id},
                {"$set": {
                    "status": "completed",
                    "ended_at": datetime.utcnow().isoformat(),
                    "duration": duration
                }}
            )
            
            # Send analysis to WebSocket clients
            await websocket_manager.send_ai_analysis(call_id, analysis)
            await websocket_manager.send_call_status(call_id, "completed")
            
            logger.info(f"Call {call_id} finalized with AI analysis")
            
        except Exception as e:
            logger.error(f"Error finalizing call: {e}", exc_info=True)
    
    async def start(self):
        """Start the AudioSocket server."""
        # Initialize Whisper model
        await self.whisper_service.initialize()
        
        # Check Ollama availability
        ollama_available = await self.ollama_service.check_availability()
        if not ollama_available:
            logger.warning("Ollama service not available. AI analysis will be limited.")
        
        # Start TCP server
        self.server = await asyncio.start_server(
            self.handle_client,
            self.host,
            self.port
        )
        
        addr = self.server.sockets[0].getsockname()
        logger.info(f"AudioSocket server listening on {addr}")
        logger.info(f"Whisper model: {self.whisper_service.model_size} on {self.whisper_service.device}")
        logger.info(f"Ollama model: {self.ollama_service.model}")
        
        async with self.server:
            await self.server.serve_forever()
    
    async def stop(self):
        """Stop the AudioSocket server."""
        if self.server:
            self.server.close()
            await self.server.wait_closed()
        
        # Cleanup
        self.whisper_service.cleanup()
        await self.ollama_service.close()
        self.mongo_client.close()
        
        logger.info("AudioSocket server stopped")

if __name__ == "__main__":
    # Configure logging
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    # Run server
    server = AudioSocketServer()
    
    try:
        asyncio.run(server.start())
    except KeyboardInterrupt:
        logger.info("Shutting down...")
