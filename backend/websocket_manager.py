import asyncio
import logging
from typing import Dict, Set
from fastapi import WebSocket, WebSocketDisconnect
import json
from datetime import datetime

logger = logging.getLogger(__name__)

class ConnectionManager:
    """
    Manages WebSocket connections for real-time updates.
    Allows broadcasting to all clients or specific call rooms.
    """
    
    def __init__(self):
        # All active WebSocket connections
        self.active_connections: Set[WebSocket] = set()
        
        # Connections subscribed to specific calls
        self.call_subscriptions: Dict[str, Set[WebSocket]] = {}
        
    async def connect(self, websocket: WebSocket):
        """Accept a new WebSocket connection."""
        await websocket.accept()
        self.active_connections.add(websocket)
        logger.info(f"Client connected. Total connections: {len(self.active_connections)}")
        
    def disconnect(self, websocket: WebSocket):
        """Remove a WebSocket connection."""
        self.active_connections.discard(websocket)
        
        # Remove from all call subscriptions
        for call_id, subscribers in list(self.call_subscriptions.items()):
            subscribers.discard(websocket)
            if not subscribers:
                del self.call_subscriptions[call_id]
        
        logger.info(f"Client disconnected. Total connections: {len(self.active_connections)}")
    
    def subscribe_to_call(self, websocket: WebSocket, call_id: str):
        """Subscribe a connection to updates for a specific call."""
        if call_id not in self.call_subscriptions:
            self.call_subscriptions[call_id] = set()
        
        self.call_subscriptions[call_id].add(websocket)
        logger.info(f"Client subscribed to call: {call_id}")
    
    def unsubscribe_from_call(self, websocket: WebSocket, call_id: str):
        """Unsubscribe a connection from a call."""
        if call_id in self.call_subscriptions:
            self.call_subscriptions[call_id].discard(websocket)
            if not self.call_subscriptions[call_id]:
                del self.call_subscriptions[call_id]
    
    async def send_personal_message(self, message: dict, websocket: WebSocket):
        """Send a message to a specific client."""
        try:
            await websocket.send_json(message)
        except Exception as e:
            logger.error(f"Error sending personal message: {e}")
    
    async def broadcast(self, message: dict):
        """Broadcast a message to all connected clients."""
        disconnected = set()
        
        for connection in self.active_connections:
            try:
                await connection.send_json(message)
            except Exception as e:
                logger.error(f"Error broadcasting to client: {e}")
                disconnected.add(connection)
        
        # Clean up disconnected clients
        for connection in disconnected:
            self.disconnect(connection)
    
    async def broadcast_to_call(self, call_id: str, message: dict):
        """Broadcast a message to all clients subscribed to a specific call."""
        if call_id not in self.call_subscriptions:
            return
        
        disconnected = set()
        subscribers = self.call_subscriptions[call_id].copy()
        
        for connection in subscribers:
            try:
                await connection.send_json(message)
            except Exception as e:
                logger.error(f"Error broadcasting to call subscriber: {e}")
                disconnected.add(connection)
        
        # Clean up disconnected clients
        for connection in disconnected:
            self.disconnect(connection)
    
    async def send_transcript_segment(self, call_id: str, segment: dict):
        """Send a transcript segment update."""
        message = {
            "type": "transcript_segment",
            "call_id": call_id,
            "data": segment,
            "timestamp": datetime.utcnow().isoformat()
        }
        await self.broadcast_to_call(call_id, message)
    
    async def send_ai_analysis(self, call_id: str, analysis: dict):
        """Send AI analysis update."""
        message = {
            "type": "ai_analysis",
            "call_id": call_id,
            "data": analysis,
            "timestamp": datetime.utcnow().isoformat()
        }
        await self.broadcast_to_call(call_id, message)
    
    async def send_call_status(self, call_id: str, status: str):
        """Send call status update (active, completed, failed)."""
        message = {
            "type": "call_status",
            "call_id": call_id,
            "data": {"status": status},
            "timestamp": datetime.utcnow().isoformat()
        }
        await self.broadcast_to_call(call_id, message)
    
    async def send_realtime_suggestion(self, call_id: str, suggestion: str):
        """Send real-time coaching suggestion."""
        message = {
            "type": "realtime_suggestion",
            "call_id": call_id,
            "data": {"suggestion": suggestion},
            "timestamp": datetime.utcnow().isoformat()
        }
        await self.broadcast_to_call(call_id, message)

# Global connection manager instance
websocket_manager = ConnectionManager()
