from pydantic import BaseModel, Field, ConfigDict
from typing import List, Optional, Dict, Any
from datetime import datetime
import uuid
from enum import Enum

class CallDirection(str, Enum):
    INBOUND = "inbound"
    OUTBOUND = "outbound"

class CallStatus(str, Enum):
    ACTIVE = "active"
    COMPLETED = "completed"
    FAILED = "failed"

class SpeakerType(str, Enum):
    AGENT = "agent"
    CUSTOMER = "customer"
    UNKNOWN = "unknown"

class TranscriptSegment(BaseModel):
    model_config = ConfigDict(extra="ignore")
    
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    transcript_id: str
    start_offset: float  # seconds from call start
    end_offset: float
    speaker: SpeakerType
    content: str
    confidence: Optional[float] = None
    timestamp: datetime = Field(default_factory=datetime.utcnow)

class TranscriptSegmentCreate(BaseModel):
    transcript_id: str
    start_offset: float
    end_offset: float
    speaker: SpeakerType
    content: str
    confidence: Optional[float] = None

class AIAnalysis(BaseModel):
    summary: str
    sentiment_score: float = Field(ge=-1.0, le=1.0)  # -1 to 1
    customer_intent: str
    action_items: List[Dict[str, str]]
    key_topics: List[str]
    urgency_level: str  # low, medium, high
    
class Transcript(BaseModel):
    model_config = ConfigDict(extra="ignore")
    
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    call_id: str
    full_text: str = ""
    json_analysis: Optional[Dict[str, Any]] = None
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)

class TranscriptCreate(BaseModel):
    call_id: str

class Call(BaseModel):
    model_config = ConfigDict(extra="ignore")
    
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    asterisk_uniqueid: Optional[str] = None
    agent_id: Optional[str] = None
    direction: CallDirection
    caller_id: str
    callee_id: Optional[str] = None
    started_at: datetime = Field(default_factory=datetime.utcnow)
    ended_at: Optional[datetime] = None
    duration: Optional[int] = None  # seconds
    status: CallStatus = CallStatus.ACTIVE
    recording_url: Optional[str] = None
    
class CallCreate(BaseModel):
    asterisk_uniqueid: Optional[str] = None
    agent_id: Optional[str] = None
    direction: CallDirection
    caller_id: str
    callee_id: Optional[str] = None

class CallUpdate(BaseModel):
    ended_at: Optional[datetime] = None
    duration: Optional[int] = None
    status: Optional[CallStatus] = None
    recording_url: Optional[str] = None

class RealtimeEvent(BaseModel):
    """WebSocket event for real-time updates"""
    event_type: str  # "segment", "analysis", "call_status"
    call_id: str
    data: Dict[str, Any]
    timestamp: datetime = Field(default_factory=datetime.utcnow)
