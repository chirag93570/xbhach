from fastapi import FastAPI, APIRouter, WebSocket, WebSocketDisconnect, Query, HTTPException
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
import os
import logging
from pathlib import Path
from pydantic import BaseModel, Field, ConfigDict
from typing import List, Optional, Dict, Any
import uuid
from datetime import datetime, timezone
from supabase import create_client, Client

from models import Call, CallCreate, CallUpdate, Transcript, TranscriptSegment
from websocket_manager import websocket_manager

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# Supabase connection
supabase_url = os.environ['SUPABASE_URL']
supabase_key = os.environ['SUPABASE_SERVICE_KEY']
supabase: Client = create_client(supabase_url, supabase_key)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Create the main app without a prefix
app = FastAPI(title="Call Intelligence API")

# Create a router with the /api prefix
api_router = APIRouter(prefix="/api")


# Define Models
class StatusCheck(BaseModel):
    model_config = ConfigDict(extra="ignore")
    
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    client_name: str
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class StatusCheckCreate(BaseModel):
    client_name: str


# ==================== CALL ENDPOINTS ====================

@api_router.post("/calls", response_model=Dict[str, Any])
async def create_call(call_input: CallCreate):
    """Create a new call record in Supabase."""
    try:
        call_dict = call_input.model_dump()
        call_dict['id'] = str(uuid.uuid4())
        call_dict['started_at'] = datetime.utcnow().isoformat()
        call_dict['status'] = 'active'
        
        response = supabase.table('ai_call_logs').insert(call_dict).execute()
        
        if response.data:
            return response.data[0]
        else:
            raise HTTPException(status_code=500, detail="Failed to create call")
    except Exception as e:
        logger.error(f"Error creating call: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@api_router.get("/calls", response_model=List[Dict[str, Any]])
async def get_calls(
    limit: int = Query(50, le=100),
    skip: int = Query(0, ge=0),
    status: Optional[str] = None
):
    """Get list of calls with optional filtering."""
    try:
        query = supabase.table('ai_call_logs').select('*')
        
        if status:
            query = query.eq('outcome', status)  # Using 'outcome' instead of 'status'
        
        response = query.order('timestamp', desc=True).range(skip, skip + limit - 1).execute()
        
        return response.data if response.data else []
    except Exception as e:
        logger.error(f"Error fetching calls: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@api_router.get("/calls/{call_id}")
async def get_call(call_id: str):
    """Get a specific call by ID."""
    try:
        response = supabase.table('ai_call_logs').select('*').eq('id', call_id).execute()
        
        if not response.data or len(response.data) == 0:
            raise HTTPException(status_code=404, detail="Call not found")
        
        call = response.data[0]
        
        # Parse key_topics if it's a string
        if isinstance(call.get('key_topics'), str):
            import json
            try:
                call['key_topics'] = json.loads(call['key_topics'])
            except:
                pass
        
        return call
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error fetching call: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@api_router.patch("/calls/{call_id}")
async def update_call(call_id: str, update_data: Dict[str, Any]):
    """Update a call record."""
    try:
        # Filter out None values
        update_dict = {k: v for k, v in update_data.items() if v is not None}
        
        # Convert datetime objects to ISO strings
        for key, value in update_dict.items():
            if isinstance(value, datetime):
                update_dict[key] = value.isoformat()
        
        response = supabase.table('ai_call_logs').update(update_dict).eq('id', call_id).execute()
        
        if not response.data:
            raise HTTPException(status_code=404, detail="Call not found")
        
        return {"success": True, "data": response.data[0]}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error updating call: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ==================== TRANSCRIPT ENDPOINTS ====================

@api_router.get("/calls/{call_id}/transcript")
async def get_transcript(call_id: str):
    """Get the full transcript for a call."""
    try:
        # Get the call which contains the transcript
        response = supabase.table('ai_call_logs').select('*').eq('id', call_id).execute()
        
        if not response.data or len(response.data) == 0:
            raise HTTPException(status_code=404, detail="Transcript not found")
        
        call = response.data[0]
        
        # Format transcript data
        transcript = {
            "id": call['id'],
            "call_id": call_id,
            "full_text": call.get('transcript', ''),
            "json_analysis": {
                "summary": call.get('summary'),
                "sentiment_score": call.get('sentiment_score'),
                "customer_intent": call.get('customer_intent'),
                "urgency_level": call.get('urgency_level'),
                "key_topics": call.get('key_topics', []),
                "action_items": call.get('action_items'),
                "objections_raised": call.get('objections_raised', []),
                "buying_signals": call.get('buying_signals', [])
            },
            "segments": []  # We store full transcript, not segments in this simplified version
        }
        
        return transcript
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error fetching transcript: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@api_router.get("/calls/{call_id}/segments")
async def get_transcript_segments(call_id: str):
    """Get transcript segments for a call."""
    try:
        # In the simplified version, we return the full transcript as one segment
        response = supabase.table('ai_call_logs').select('transcript, timestamp').eq('id', call_id).execute()
        
        if not response.data or len(response.data) == 0:
            return []
        
        call = response.data[0]
        
        # Return as a single segment
        if call.get('transcript'):
            return [{
                "id": str(uuid.uuid4()),
                "call_id": call_id,
                "start_offset": 0.0,
                "end_offset": 0.0,
                "speaker": "unknown",
                "content": call['transcript'],
                "timestamp": call['timestamp']
            }]
        
        return []
    except Exception as e:
        logger.error(f"Error fetching segments: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ==================== SEARCH ENDPOINTS ====================

@api_router.get("/search/calls")
async def search_calls(
    query: str = Query(..., min_length=2),
    limit: int = Query(20, le=50)
):
    """Search calls by transcript content or company name."""
    try:
        # Supabase full-text search on transcript and company_name
        response = supabase.table('ai_call_logs')\
            .select('*')\
            .or_(f"transcript.ilike.%{query}%,company_name.ilike.%{query}%,phone_number.ilike.%{query}%")\
            .order('timestamp', desc=True)\
            .limit(limit)\
            .execute()
        
        return response.data if response.data else []
    except Exception as e:
        logger.error(f"Error searching calls: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ==================== ANALYTICS ENDPOINTS ====================

@api_router.get("/analytics/summary")
async def get_analytics_summary():
    """Get overall analytics summary."""
    try:
        # Get total calls
        total_response = supabase.table('ai_call_logs').select('id', count='exact').execute()
        total_calls = total_response.count if total_response.count else 0
        
        # Get calls by outcome
        active_response = supabase.table('ai_call_logs').select('id', count='exact').ilike('outcome', '%active%').execute()
        active_calls = active_response.count if active_response.count else 0
        
        completed_response = supabase.table('ai_call_logs').select('id', count='exact').in_('outcome', ['Completed', 'Positive', 'Interested']).execute()
        completed_calls = completed_response.count if completed_response.count else 0
        
        # Get average sentiment
        sentiment_response = supabase.table('ai_call_logs').select('sentiment_score').not_.is_('sentiment_score', 'null').execute()
        
        avg_sentiment = 0.0
        if sentiment_response.data:
            sentiments = [row['sentiment_score'] for row in sentiment_response.data if row['sentiment_score'] is not None]
            if sentiments:
                avg_sentiment = sum(sentiments) / len(sentiments)
        
        return {
            "total_calls": total_calls,
            "active_calls": active_calls,
            "completed_calls": completed_calls,
            "average_sentiment": round(avg_sentiment, 2)
        }
    except Exception as e:
        logger.error(f"Error fetching analytics: {e}")
        return {
            "total_calls": 0,
            "active_calls": 0,
            "completed_calls": 0,
            "average_sentiment": 0.0
        }


# ==================== LEGACY ENDPOINTS ====================

@api_router.get("/")
async def root():
    return {
        "message": "Call Intelligence API",
        "version": "1.0.0",
        "database": "Supabase (PostgreSQL)",
        "endpoints": {
            "calls": "/api/calls",
            "websocket": "/ws",
            "analytics": "/api/analytics/summary",
            "search": "/api/search/calls"
        }
    }

@api_router.post("/status", response_model=StatusCheck)
async def create_status_check(input: StatusCheckCreate):
    """Legacy status check endpoint."""
    status_obj = StatusCheck(**input.model_dump())
    return status_obj

@api_router.get("/status", response_model=List[StatusCheck])
async def get_status_checks():
    """Legacy status check endpoint."""
    return []


# Include the router in the main app
app.include_router(api_router)

# ==================== WEBSOCKET ENDPOINT ====================

@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket, call_id: Optional[str] = None):
    """WebSocket endpoint for real-time updates."""
    await websocket_manager.connect(websocket)
    
    if call_id:
        websocket_manager.subscribe_to_call(websocket, call_id)
    
    try:
        while True:
            # Receive messages from client (e.g., subscribe/unsubscribe)
            data = await websocket.receive_json()
            
            action = data.get("action")
            
            if action == "subscribe":
                target_call_id = data.get("call_id")
                if target_call_id:
                    websocket_manager.subscribe_to_call(websocket, target_call_id)
                    await websocket.send_json({"status": "subscribed", "call_id": target_call_id})
            
            elif action == "unsubscribe":
                target_call_id = data.get("call_id")
                if target_call_id:
                    websocket_manager.unsubscribe_from_call(websocket, target_call_id)
                    await websocket.send_json({"status": "unsubscribed", "call_id": target_call_id})
            
            elif action == "ping":
                await websocket.send_json({"status": "pong"})
    
    except WebSocketDisconnect:
        websocket_manager.disconnect(websocket)
    except Exception as e:
        logger.error(f"WebSocket error: {e}")
        websocket_manager.disconnect(websocket)


# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8001)
