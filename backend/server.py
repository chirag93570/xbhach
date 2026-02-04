from fastapi import FastAPI, APIRouter, WebSocket, WebSocketDisconnect, Query, HTTPException
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
from bson import ObjectId
import os
import logging
from pathlib import Path
from pydantic import BaseModel, Field, ConfigDict
from typing import List, Optional, Dict, Any
import uuid
from datetime import datetime, timezone

from models import Call, CallCreate, CallUpdate, Transcript, TranscriptSegment
from websocket_manager import websocket_manager

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# MongoDB connection
mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ.get('DB_NAME', 'call_intelligence')]

# Create the main app without a prefix
app = FastAPI(title="Call Intelligence API")

# Create a router with the /api prefix
api_router = APIRouter(prefix="/api")


# Define Models
class StatusCheck(BaseModel):
    model_config = ConfigDict(extra="ignore")  # Ignore MongoDB's _id field
    
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    client_name: str
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class StatusCheckCreate(BaseModel):
    client_name: str

# ==================== CALL ENDPOINTS ====================

@api_router.post("/calls", response_model=Call)
async def create_call(call_input: CallCreate):
    """Create a new call record."""
    call_dict = call_input.model_dump()
    call_obj = Call(**call_dict)
    
    doc = call_obj.model_dump()
    doc['started_at'] = doc['started_at'].isoformat()
    
    result = await db.calls.insert_one(doc)
    call_obj.id = str(result.inserted_id)
    
    return call_obj

@api_router.get("/calls", response_model=List[Dict[str, Any]])
async def get_calls(
    limit: int = Query(50, le=100),
    skip: int = Query(0, ge=0),
    status: Optional[str] = None
):
    """Get list of calls with optional filtering."""
    query = {}
    if status:
        query['status'] = status
    
    calls = await db.calls.find(query).sort("started_at", -1).skip(skip).limit(limit).to_list(limit)
    
    # Convert ObjectId to string
    for call in calls:
        call['id'] = str(call.pop('_id'))
        # Parse ISO dates
        if isinstance(call.get('started_at'), str):
            call['started_at'] = datetime.fromisoformat(call['started_at'])
        if isinstance(call.get('ended_at'), str):
            call['ended_at'] = datetime.fromisoformat(call['ended_at'])
    
    return calls

@api_router.get("/calls/{call_id}")
async def get_call(call_id: str):
    """Get a specific call by ID."""
    try:
        call = await db.calls.find_one({"_id": ObjectId(call_id)})
        if not call:
            raise HTTPException(status_code=404, detail="Call not found")
        
        call['id'] = str(call.pop('_id'))
        
        # Get transcript
        transcript = await db.transcripts.find_one({"call_id": call_id})
        if transcript:
            transcript['id'] = str(transcript.pop('_id'))
            call['transcript'] = transcript
        
        return call
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@api_router.patch("/calls/{call_id}")
async def update_call(call_id: str, update_data: CallUpdate):
    """Update a call record."""
    update_dict = {k: v for k, v in update_data.model_dump().items() if v is not None}
    
    if 'ended_at' in update_dict and isinstance(update_dict['ended_at'], datetime):
        update_dict['ended_at'] = update_dict['ended_at'].isoformat()
    
    result = await db.calls.update_one(
        {"_id": ObjectId(call_id)},
        {"$set": update_dict}
    )
    
    if result.matched_count == 0:
        raise HTTPException(status_code=404, detail="Call not found")
    
    return {"success": True, "updated": result.modified_count > 0}

# ==================== TRANSCRIPT ENDPOINTS ====================

@api_router.get("/calls/{call_id}/transcript")
async def get_transcript(call_id: str):
    """Get the full transcript for a call."""
    transcript = await db.transcripts.find_one({"call_id": call_id})
    
    if not transcript:
        raise HTTPException(status_code=404, detail="Transcript not found")
    
    transcript['id'] = str(transcript.pop('_id'))
    
    # Get all segments
    segments = await db.transcript_segments.find({"call_id": call_id}).sort("start_offset", 1).to_list(1000)
    for seg in segments:
        seg['id'] = str(seg.pop('_id'))
    
    transcript['segments'] = segments
    
    return transcript

@api_router.get("/calls/{call_id}/segments")
async def get_transcript_segments(call_id: str):
    """Get transcript segments for a call."""
    segments = await db.transcript_segments.find({"call_id": call_id}).sort("start_offset", 1).to_list(1000)
    
    for seg in segments:
        seg['id'] = str(seg.pop('_id'))
    
    return segments

# ==================== SEARCH ENDPOINTS ====================

@api_router.get("/search/calls")
async def search_calls(
    query: str = Query(..., min_length=2),
    limit: int = Query(20, le=50)
):
    """Search calls by transcript content."""
    # Simple text search - can be enhanced with Meilisearch later
    pipeline = [
        {
            "$lookup": {
                "from": "transcripts",
                "localField": "_id",
                "foreignField": "call_id",
                "as": "transcript"
            }
        },
        {
            "$match": {
                "transcript.full_text": {"$regex": query, "$options": "i"}
            }
        },
        {
            "$limit": limit
        }
    ]
    
    results = await db.calls.aggregate(pipeline).to_list(limit)
    
    for result in results:
        result['id'] = str(result.pop('_id'))
    
    return results

# ==================== ANALYTICS ENDPOINTS ====================

@api_router.get("/analytics/summary")
async def get_analytics_summary():
    """Get overall analytics summary."""
    total_calls = await db.calls.count_documents({})
    active_calls = await db.calls.count_documents({"status": "active"})
    completed_calls = await db.calls.count_documents({"status": "completed"})
    
    # Average sentiment (from AI analysis)
    pipeline = [
        {
            "$match": {
                "json_analysis.sentiment_score": {"$exists": True}
            }
        },
        {
            "$group": {
                "_id": None,
                "avg_sentiment": {"$avg": "$json_analysis.sentiment_score"}
            }
        }
    ]
    
    sentiment_result = await db.transcripts.aggregate(pipeline).to_list(1)
    avg_sentiment = sentiment_result[0]['avg_sentiment'] if sentiment_result else 0.0
    
    return {
        "total_calls": total_calls,
        "active_calls": active_calls,
        "completed_calls": completed_calls,
        "average_sentiment": round(avg_sentiment, 2)
    }

# ==================== LEGACY ENDPOINTS ====================

@api_router.get("/")
async def root():
    return {
        "message": "Call Intelligence API",
        "version": "1.0.0",
        "endpoints": {
            "calls": "/api/calls",
            "websocket": "/ws",
            "analytics": "/api/analytics/summary"
        }
    }

@api_router.post("/status", response_model=StatusCheck)
async def create_status_check(input: StatusCheckCreate):
    status_dict = input.model_dump()
    status_obj = StatusCheck(**status_dict)
    
    doc = status_obj.model_dump()
    doc['timestamp'] = doc['timestamp'].isoformat()
    
    _ = await db.status_checks.insert_one(doc)
    return status_obj

@api_router.get("/status", response_model=List[StatusCheck])
async def get_status_checks():
    status_checks = await db.status_checks.find({}, {"_id": 0}).to_list(1000)
    
    for check in status_checks:
        if isinstance(check['timestamp'], str):
            check['timestamp'] = datetime.fromisoformat(check['timestamp'])
    
    return status_checks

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

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=os.environ.get('CORS_ORIGINS', '*').split(','),
    allow_methods=["*"],
    allow_headers=["*"],
)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()