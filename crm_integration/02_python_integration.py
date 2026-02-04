#!/usr/bin/env python3
"""
Python Integration for CRM Call Logging
Add this code to your server.py file

Dependencies:
    pip install supabase httpx
"""

import asyncio
import httpx
from datetime import datetime
from typing import Optional, Dict, Any

# ================================================
# CONFIGURATION - UPDATE THESE VALUES
# ================================================

SUPABASE_URL = "https://alxaiqatnkaqannrwedg.supabase.co"
SUPABASE_SERVICE_KEY = "YOUR_SERVICE_ROLE_KEY_HERE"  # Get from Supabase Dashboard -> Settings -> API

# Initialize HTTP client for async requests
http_client = httpx.AsyncClient(timeout=30.0)


# ================================================
# MAIN CRM LOGGING FUNCTION
# ================================================

async def log_call_to_crm(
    phone_number: str,
    transcript: str,
    summary: str,
    sentiment_score: float,
    duration_seconds: int = 0,
    lead_id: Optional[str] = None,
    company_name: Optional[str] = None,
    customer_intent: Optional[str] = None,
    key_topics: Optional[list] = None,
    action_items: Optional[Dict[str, Any]] = None,
    urgency_level: str = "medium",
    recording_url: Optional[str] = None
):
    """
    Asynchronously log call data to Supabase (CRM).
    This runs in the background and won't block audio processing.
    
    Args:
        phone_number: The phone number called
        transcript: Full call transcript
        summary: AI-generated summary
        sentiment_score: -1.0 (negative) to 1.0 (positive)
        duration_seconds: Call duration in seconds
        lead_id: Optional UUID of the lead (if matched)
        company_name: Company name (if known)
        customer_intent: Detected intent (e.g., "interested", "not_interested")
        key_topics: List of key topics discussed
        action_items: Structured action items
        urgency_level: "low", "medium", or "high"
        recording_url: URL to call recording (if available)
    
    Example Usage:
        await log_call_to_crm(
            phone_number="+15551234567",
            transcript="Hello, I'm interested in your services...",
            summary="Customer expressed strong interest in dispatch services.",
            sentiment_score=0.85,
            duration_seconds=180,
            customer_intent="interested",
            key_topics=["pricing", "contract terms", "demo"],
            urgency_level="high"
        )
    """
    
    try:
        # Prepare the call log data
        call_log_data = {
            "phone_number": phone_number,
            "transcript": transcript,
            "summary": summary,
            "sentiment_score": sentiment_score,
            "duration_seconds": duration_seconds,
            "call_direction": "outbound",  # Adjust based on your logic
            "timestamp": datetime.utcnow().isoformat(),
            "outcome": _determine_outcome(sentiment_score, customer_intent),
            "urgency_level": urgency_level,
        }
        
        # Add optional fields if provided
        if lead_id:
            call_log_data["lead_id"] = lead_id
        if company_name:
            call_log_data["company_name"] = company_name
        if customer_intent:
            call_log_data["customer_intent"] = customer_intent
        if key_topics:
            call_log_data["key_topics"] = key_topics
        if action_items:
            call_log_data["action_items"] = action_items
        if recording_url:
            call_log_data["recording_url"] = recording_url
        
        # Make async POST request to Supabase
        headers = {
            "apikey": SUPABASE_SERVICE_KEY,
            "Authorization": f"Bearer {SUPABASE_SERVICE_KEY}",
            "Content-Type": "application/json",
            "Prefer": "return=minimal"
        }
        
        response = await http_client.post(
            f"{SUPABASE_URL}/rest/v1/ai_call_logs",
            json=call_log_data,
            headers=headers
        )
        
        if response.status_code in (200, 201):
            print(f"✅ Call logged to CRM: {phone_number}")
        else:
            print(f"❌ Failed to log call to CRM: {response.status_code} - {response.text}")
            
    except Exception as e:
        print(f"⚠️ Error logging call to CRM: {e}")
        # Don't raise - we don't want CRM logging to crash the AI agent


def _determine_outcome(sentiment_score: float, customer_intent: Optional[str]) -> str:
    """Helper function to determine call outcome based on AI analysis."""
    if customer_intent:
        intent_lower = customer_intent.lower()
        if "interested" in intent_lower or "sales" in intent_lower:
            return "Interested"
        elif "not_interested" in intent_lower or "complaint" in intent_lower:
            return "Not Interested"
        elif "support" in intent_lower:
            return "Support Request"
    
    # Fallback to sentiment
    if sentiment_score > 0.3:
        return "Positive"
    elif sentiment_score < -0.3:
        return "Negative"
    else:
        return "Neutral"


async def find_lead_by_phone(phone_number: str) -> Optional[str]:
    """
    Optional: Find lead_id by phone number from Supabase.
    Returns UUID if found, None otherwise.
    
    Example Usage:
        lead_id = await find_lead_by_phone("+15551234567")
        if lead_id:
            print(f"Found lead: {lead_id}")
    """
    try:
        # Clean phone number (remove formatting)
        clean_phone = phone_number.replace("(", "").replace(")", "").replace("-", "").replace(" ", "")
        
        headers = {
            "apikey": SUPABASE_SERVICE_KEY,
            "Authorization": f"Bearer {SUPABASE_SERVICE_KEY}",
        }
        
        # Query leads table
        response = await http_client.get(
            f"{SUPABASE_URL}/rest/v1/leads?phone_number=eq.{clean_phone}&select=id",
            headers=headers
        )
        
        if response.status_code == 200:
            data = response.json()
            if data and len(data) > 0:
                return data[0]["id"]
    except Exception as e:
        print(f"⚠️ Error finding lead: {e}")
    
    return None


# ================================================
# INTEGRATION EXAMPLE
# ================================================

async def on_call_complete(call_data: dict):
    """
    Called when a call ends and AI processing is complete.
    This is where you'll trigger the CRM logging.
    
    Example call_data structure:
    {
        "phone_number": "+15551234567",
        "transcript": "Full conversation text...",
        "ai_analysis": {
            "summary": "Customer interested in services",
            "sentiment_score": 0.75,
            "customer_intent": "interested",
            "key_topics": ["pricing", "features"],
            "action_items": [{"task": "Send quote", "assignee": "agent"}],
            "urgency_level": "high"
        },
        "duration_seconds": 180,
        "recording_url": "https://...",
        "company_name": "ABC Trucking"
    }
    """
    
    # Extract data from your call processing
    phone_number = call_data.get("phone_number")
    transcript = call_data.get("transcript", "")
    
    # Assuming you have AI analysis results like this:
    ai_analysis = call_data.get("ai_analysis", {})
    summary = ai_analysis.get("summary", "")
    sentiment_score = ai_analysis.get("sentiment_score", 0.0)
    customer_intent = ai_analysis.get("customer_intent", "")
    key_topics = ai_analysis.get("key_topics", [])
    action_items = ai_analysis.get("action_items", None)
    urgency_level = ai_analysis.get("urgency_level", "medium")
    
    duration = call_data.get("duration_seconds", 0)
    recording_url = call_data.get("recording_url", None)
    
    # Optional: Try to match lead_id from your CRM
    lead_id = await find_lead_by_phone(phone_number)
    company_name = call_data.get("company_name", None)
    
    # 🔥 Log to CRM asynchronously (non-blocking)
    asyncio.create_task(
        log_call_to_crm(
            phone_number=phone_number,
            transcript=transcript,
            summary=summary,
            sentiment_score=sentiment_score,
            duration_seconds=duration,
            lead_id=lead_id,
            company_name=company_name,
            customer_intent=customer_intent,
            key_topics=key_topics,
            action_items=action_items,
            urgency_level=urgency_level,
            recording_url=recording_url
        )
    )
    
    print(f"📞 Call complete: {phone_number} - Logged to CRM")


# ================================================
# TEST FUNCTION
# ================================================

async def test_crm_logging():
    """Test function to verify CRM logging works."""
    print("\n🧪 Testing CRM Integration...\n")
    
    await log_call_to_crm(
        phone_number="+15551234567",
        transcript="This is a test call transcript. Customer seems very interested in our dispatch services. They asked about pricing and wanted to schedule a demo.",
        summary="Test call completed successfully. Customer expressed strong interest in dispatch services and requested pricing information and demo scheduling.",
        sentiment_score=0.85,
        duration_seconds=180,
        company_name="Test Trucking LLC",
        customer_intent="interested",
        key_topics=["pricing", "features", "demo scheduling"],
        action_items={
            "tasks": [
                {"task": "Send pricing sheet", "assignee": "agent", "priority": "high"},
                {"task": "Schedule demo call", "assignee": "agent", "priority": "high"}
            ]
        },
        urgency_level="high"
    )
    
    print("\n✅ Test completed! Check your CRM at https://crm.rkdispatch.com/")


if __name__ == "__main__":
    # Run test
    asyncio.run(test_crm_logging())
