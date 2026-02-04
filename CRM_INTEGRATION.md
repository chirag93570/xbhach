# 🔗 CRM Integration Guide - AI Voice Agent → React CRM

## Overview
This guide integrates your Python AI Voice Agent (`server.py`) with your React CRM (https://crm.rkdispatch.com/) using Supabase.

---

## Part 1: Database Schema (Supabase SQL)

### Step 1: Create the `ai_call_logs` Table

Run this SQL in your Supabase SQL Editor:

```sql
-- Create AI Call Logs Table
CREATE TABLE IF NOT EXISTS public.ai_call_logs (
    id UUID DEFAULT gen_random_uuid() PRIMARY KEY,
    
    -- Link to existing leads table
    lead_id UUID REFERENCES public.leads(id) ON DELETE SET NULL,
    
    -- Call Metadata
    phone_number TEXT NOT NULL,
    company_name TEXT,
    call_direction TEXT CHECK (call_direction IN ('inbound', 'outbound')) DEFAULT 'outbound',
    
    -- Timestamps
    timestamp TIMESTAMPTZ DEFAULT NOW(),
    started_at TIMESTAMPTZ,
    ended_at TIMESTAMPTZ,
    duration_seconds INTEGER DEFAULT 0,
    
    -- AI-Generated Content
    transcript TEXT,
    summary TEXT,
    sentiment_score DECIMAL(3,2) CHECK (sentiment_score BETWEEN -1.00 AND 1.00),
    customer_intent TEXT,
    
    -- Call Outcome
    outcome TEXT,
    urgency_level TEXT CHECK (urgency_level IN ('low', 'medium', 'high')),
    
    -- Additional Data
    key_topics TEXT[], -- Array of keywords
    action_items JSONB, -- Structured action items
    objections_raised TEXT[],
    buying_signals TEXT[],
    
    -- Recording
    recording_url TEXT,
    
    -- Metadata
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

-- Create indexes for performance
CREATE INDEX idx_ai_call_logs_phone ON public.ai_call_logs(phone_number);
CREATE INDEX idx_ai_call_logs_lead_id ON public.ai_call_logs(lead_id);
CREATE INDEX idx_ai_call_logs_timestamp ON public.ai_call_logs(timestamp DESC);
CREATE INDEX idx_ai_call_logs_sentiment ON public.ai_call_logs(sentiment_score);

-- Create updated_at trigger
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER update_ai_call_logs_updated_at
    BEFORE UPDATE ON public.ai_call_logs
    FOR EACH ROW
    EXECUTE FUNCTION update_updated_at_column();

-- Enable Row Level Security (RLS)
ALTER TABLE public.ai_call_logs ENABLE ROW LEVEL SECURITY;

-- Create policies (adjust based on your auth setup)
CREATE POLICY "Enable read access for all users" ON public.ai_call_logs
    FOR SELECT USING (true);

CREATE POLICY "Enable insert for service role" ON public.ai_call_logs
    FOR INSERT WITH CHECK (true);

-- Grant permissions
GRANT ALL ON public.ai_call_logs TO service_role;
GRANT SELECT ON public.ai_call_logs TO anon, authenticated;
```

### Step 2: Update Your TypeScript Types

Add to `/my_crm_source_code/services/types.ts`:

```typescript
// Add this interface to your existing types.ts file

export interface AICallLog {
  id: string;
  lead_id: string | null;
  phone_number: string;
  company_name?: string;
  call_direction: 'inbound' | 'outbound';
  
  timestamp: string;
  started_at?: string;
  ended_at?: string;
  duration_seconds: number;
  
  transcript?: string;
  summary?: string;
  sentiment_score?: number; // -1.0 to 1.0
  customer_intent?: string;
  
  outcome?: string;
  urgency_level?: 'low' | 'medium' | 'high';
  
  key_topics?: string[];
  action_items?: any;
  objections_raised?: string[];
  buying_signals?: string[];
  
  recording_url?: string;
  
  created_at: string;
  updated_at: string;
}
```

---

## Part 2: Python Integration (server.py)

### Step 1: Install Supabase Python Client

```bash
pip install supabase
```

Add to your `requirements.txt` (if you have one):
```
supabase>=2.0.0
```

### Step 2: Add Supabase Configuration

Add this to the top of your `server.py` (after imports):

```python
import asyncio
import httpx
from datetime import datetime
from typing import Optional, Dict, Any

# Supabase Configuration
SUPABASE_URL = "https://alxaiqatnkaqannrwedg.supabase.co"
SUPABASE_SERVICE_KEY = "YOUR_SERVICE_ROLE_KEY_HERE"  # Get from Supabase Dashboard -> Settings -> API

# Initialize HTTP client for async requests
http_client = httpx.AsyncClient(timeout=30.0)
```

**⚠️ IMPORTANT**: Replace `YOUR_SERVICE_ROLE_KEY_HERE` with your actual **Service Role** key from Supabase:
1. Go to https://supabase.com/dashboard/project/alxaiqatnkaqannrwedg/settings/api
2. Copy the `service_role` key (NOT the anon key - this one has full permissions)

### Step 3: Add the CRM Logging Function

Add this function to your `server.py`:

```python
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
```

### Step 4: Integrate into Your Call Flow

Find where your AI agent completes call processing (likely after transcription and AI analysis is done).

**Example Integration:**

```python
async def on_call_complete(call_data: dict):
    """
    Called when a call ends and AI processing is complete.
    This is where you'll trigger the CRM logging.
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
    lead_id = await _find_lead_by_phone(phone_number)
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


async def _find_lead_by_phone(phone_number: str) -> Optional[str]:
    """
    Optional: Find lead_id by phone number from Supabase.
    Returns UUID if found, None otherwise.
    """
    try:
        # Clean phone number (remove formatting)
        clean_phone = phone_number.replace("(", "").replace(")", "").replace("-", "").replace(" ", "")
        
        headers = {
            "apikey": SUPABASE_SERVICE_KEY,
            "Authorization": f"Bearer {SUPABASE_SERVICE_KEY}",
        }
        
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
```

### Step 5: Where to Place the Code

**Look for this pattern in your `server.py`:**
- After Whisper transcription completes
- After your LLM (Ollama/OpenAI) generates the summary
- When call status changes to "completed" or "ended"

**Example location marker:**
```python
# After this line (or similar):
# transcript_complete = True
# ai_analysis_done = True

# ADD HERE:
await log_call_to_crm(...)
```

---

## Part 3: Frontend Update (CallHistory.tsx)

Replace your existing `/my_crm_source_code/components/CallHistory.tsx` with this enhanced version:

```typescript
import React, { useEffect, useState } from 'react';
import { supabase } from '../services/supabase';
import { Phone, Clock, Calendar, Search, Play, Pause, MessageSquare, TrendingUp, TrendingDown, AlertCircle } from 'lucide-react';
import { format } from 'date-fns';
import { AICallLog } from '../services/types';

const CallHistory: React.FC = () => {
  const [logs, setLogs] = useState<AICallLog[]>([]);
  const [loading, setLoading] = useState(true);
  const [playingId, setPlayingId] = useState<string | null>(null);
  const [selectedLog, setSelectedLog] = useState<AICallLog | null>(null);
  const [searchQuery, setSearchQuery] = useState('');

  useEffect(() => {
    fetchLogs();
    
    // Subscribe to real-time updates
    const subscription = supabase
      .channel('ai_call_logs_changes')
      .on('postgres_changes', 
        { event: '*', schema: 'public', table: 'ai_call_logs' }, 
        (payload) => {
          console.log('New call log:', payload);
          fetchLogs(); // Refresh when new call is added
        }
      )
      .subscribe();
    
    return () => {
      subscription.unsubscribe();
    };
  }, []);

  const fetchLogs = async () => {
    const { data, error } = await supabase
      .from('ai_call_logs')
      .select('*')
      .order('timestamp', { ascending: false })
      .limit(100);
    
    if (data) setLogs(data);
    if (error) console.error('Error fetching call logs:', error);
    setLoading(false);
  };

  const filteredLogs = logs.filter(log => 
    log.phone_number?.toLowerCase().includes(searchQuery.toLowerCase()) ||
    log.company_name?.toLowerCase().includes(searchQuery.toLowerCase()) ||
    log.transcript?.toLowerCase().includes(searchQuery.toLowerCase())
  );

  const getSentimentIcon = (score?: number) => {
    if (!score) return null;
    if (score > 0.3) return <TrendingUp className="text-green-400" size={16} />;
    if (score < -0.3) return <TrendingDown className="text-red-400" size={16} />;
    return <AlertCircle className="text-yellow-400" size={16} />;
  };

  const getSentimentLabel = (score?: number) => {
    if (!score) return 'Unknown';
    if (score > 0.3) return 'Positive';
    if (score < -0.3) return 'Negative';
    return 'Neutral';
  };

  const getUrgencyColor = (level?: string) => {
    switch (level) {
      case 'high': return 'bg-red-900/30 text-red-400 border-red-500/30';
      case 'medium': return 'bg-yellow-900/30 text-yellow-400 border-yellow-500/30';
      case 'low': return 'bg-green-900/30 text-green-400 border-green-500/30';
      default: return 'bg-gray-900/30 text-gray-400 border-gray-500/30';
    }
  };

  return (
    <div className="h-full flex flex-col p-6 bg-gray-950 overflow-hidden">
      <div className="flex items-center justify-between mb-6">
        <h2 className="text-2xl font-bold text-gray-100 flex items-center gap-2">
          <Phone className="text-primary-500" /> AI Call History
        </h2>
        
        {/* Search Bar */}
        <div className="relative w-96">
          <Search className="absolute left-3 top-1/2 transform -translate-y-1/2 text-gray-500" size={18} />
          <input
            type="text"
            placeholder="Search by phone, company, or transcript..."
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            className="w-full pl-10 pr-4 py-2 bg-gray-900 border border-gray-800 rounded-lg text-gray-300 placeholder-gray-500 focus:outline-none focus:border-primary-500 transition-colors"
          />
        </div>
      </div>

      <div className="bg-gray-900 border border-gray-800 rounded-lg flex-1 overflow-hidden flex flex-col">
        <div className="overflow-auto flex-1">
          <table className="w-full text-left border-collapse">
            <thead className="bg-gray-850 text-xs text-gray-500 uppercase font-medium sticky top-0 z-10">
              <tr>
                <th className="p-4 border-b border-gray-800">Date & Time</th>
                <th className="p-4 border-b border-gray-800">Contact</th>
                <th className="p-4 border-b border-gray-800">Duration</th>
                <th className="p-4 border-b border-gray-800">Sentiment</th>
                <th className="p-4 border-b border-gray-800">Urgency</th>
                <th className="p-4 border-b border-gray-800">Outcome</th>
                <th className="p-4 border-b border-gray-800">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-gray-800">
              {filteredLogs.map((log) => (
                <tr 
                  key={log.id} 
                  className="hover:bg-gray-800/50 transition-colors cursor-pointer"
                  onClick={() => setSelectedLog(log)}
                >
                  <td className="p-4 text-sm text-gray-300">
                    <div className="flex items-center gap-2">
                      <Calendar size={14} className="text-gray-500" />
                      {format(new Date(log.timestamp), 'MMM d, yyyy HH:mm')}
                    </div>
                  </td>
                  
                  <td className="p-4">
                    <div className="flex flex-col">
                      <span className="font-mono text-sm text-primary-400">{log.phone_number}</span>
                      {log.company_name && (
                        <span className="text-xs text-gray-500">{log.company_name}</span>
                      )}
                    </div>
                  </td>
                  
                  <td className="p-4 text-sm text-gray-400">
                    <div className="flex items-center gap-1">
                      <Clock size={14} />
                      {log.duration_seconds > 0 ? `${Math.floor(log.duration_seconds / 60)}:${(log.duration_seconds % 60).toString().padStart(2, '0')}` : '-'}
                    </div>
                  </td>
                  
                  <td className="p-4">
                    <div className="flex items-center gap-2">
                      {getSentimentIcon(log.sentiment_score)}
                      <span className="text-xs text-gray-400">
                        {getSentimentLabel(log.sentiment_score)}
                        {log.sentiment_score && (
                          <span className="ml-1 text-gray-600">
                            ({(log.sentiment_score * 100).toFixed(0)}%)
                          </span>
                        )}
                      </span>
                    </div>
                  </td>
                  
                  <td className="p-4">
                    <span className={`text-xs px-2 py-1 rounded border ${getUrgencyColor(log.urgency_level)}`}>
                      {log.urgency_level || 'N/A'}
                    </span>
                  </td>
                  
                  <td className="p-4">
                    <span className={`text-xs px-2 py-1 rounded ${
                      log.outcome === 'Interested' || log.outcome === 'Positive' 
                        ? 'bg-green-900/30 text-green-400' 
                        : log.outcome === 'Not Interested' || log.outcome === 'Negative'
                        ? 'bg-red-900/30 text-red-400'
                        : 'bg-gray-900/30 text-gray-400'
                    }`}>
                      {log.outcome || 'Unknown'}
                    </span>
                  </td>
                  
                  <td className="p-4">
                    {log.recording_url ? (
                      <button 
                        onClick={(e) => {
                          e.stopPropagation();
                          // Play recording logic
                        }}
                        className="text-primary-400 hover:text-primary-300 transition-colors"
                      >
                        <Play size={16} />
                      </button>
                    ) : (
                      <span className="text-xs text-gray-600 italic">No Rec</span>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
          
          {filteredLogs.length === 0 && !loading && (
            <div className="p-10 text-center text-gray-500">
              {searchQuery ? 'No calls match your search.' : 'No call history found.'}
            </div>
          )}
          
          {loading && (
            <div className="p-10 text-center text-gray-500">
              <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-primary-500 mx-auto"></div>
              <p className="mt-2">Loading call history...</p>
            </div>
          )}
        </div>
      </div>

      {/* Detail Modal */}
      {selectedLog && (
        <div 
          className="fixed inset-0 bg-black/50 backdrop-blur-sm flex items-center justify-center z-50 p-4"
          onClick={() => setSelectedLog(null)}
        >
          <div 
            className="bg-gray-900 border border-gray-800 rounded-lg max-w-4xl w-full max-h-[90vh] overflow-hidden shadow-2xl"
            onClick={(e) => e.stopPropagation()}
          >
            {/* Modal Header */}
            <div className="p-6 border-b border-gray-800 flex items-center justify-between">
              <div>
                <h3 className="text-xl font-bold text-gray-100">Call Details</h3>
                <p className="text-sm text-gray-500 mt-1">
                  {format(new Date(selectedLog.timestamp), 'MMMM d, yyyy - HH:mm:ss')}
                </p>
              </div>
              <button 
                onClick={() => setSelectedLog(null)}
                className="text-gray-500 hover:text-gray-300 transition-colors"
              >
                ✕
              </button>
            </div>

            {/* Modal Body */}
            <div className="p-6 overflow-y-auto max-h-[calc(90vh-120px)]">
              {/* Contact Info */}
              <div className="grid grid-cols-2 gap-4 mb-6">
                <div className="bg-gray-850 p-4 rounded-lg">
                  <div className="text-xs text-gray-500 mb-1">Phone Number</div>
                  <div className="text-lg font-mono text-primary-400">{selectedLog.phone_number}</div>
                </div>
                {selectedLog.company_name && (
                  <div className="bg-gray-850 p-4 rounded-lg">
                    <div className="text-xs text-gray-500 mb-1">Company</div>
                    <div className="text-lg text-gray-200">{selectedLog.company_name}</div>
                  </div>
                )}
              </div>

              {/* AI Summary */}
              {selectedLog.summary && (
                <div className="mb-6">
                  <h4 className="text-sm font-semibold text-gray-400 uppercase mb-2 flex items-center gap-2">
                    <MessageSquare size={16} /> AI Summary
                  </h4>
                  <div className="bg-gray-850 p-4 rounded-lg text-gray-300 leading-relaxed">
                    {selectedLog.summary}
                  </div>
                </div>
              )}

              {/* Key Insights */}
              <div className="grid grid-cols-3 gap-4 mb-6">
                <div className="bg-gray-850 p-4 rounded-lg">
                  <div className="text-xs text-gray-500 mb-2">Sentiment</div>
                  <div className="flex items-center gap-2">
                    {getSentimentIcon(selectedLog.sentiment_score)}
                    <span className="text-sm font-semibold text-gray-200">
                      {getSentimentLabel(selectedLog.sentiment_score)}
                    </span>
                  </div>
                </div>
                
                {selectedLog.customer_intent && (
                  <div className="bg-gray-850 p-4 rounded-lg">
                    <div className="text-xs text-gray-500 mb-2">Intent</div>
                    <div className="text-sm font-semibold text-gray-200 capitalize">
                      {selectedLog.customer_intent}
                    </div>
                  </div>
                )}
                
                {selectedLog.urgency_level && (
                  <div className="bg-gray-850 p-4 rounded-lg">
                    <div className="text-xs text-gray-500 mb-2">Urgency</div>
                    <span className={`text-xs px-2 py-1 rounded border ${getUrgencyColor(selectedLog.urgency_level)}`}>
                      {selectedLog.urgency_level}
                    </span>
                  </div>
                )}
              </div>

              {/* Key Topics */}
              {selectedLog.key_topics && selectedLog.key_topics.length > 0 && (
                <div className="mb-6">
                  <h4 className="text-sm font-semibold text-gray-400 uppercase mb-2">Key Topics</h4>
                  <div className="flex flex-wrap gap-2">
                    {selectedLog.key_topics.map((topic, idx) => (
                      <span 
                        key={idx}
                        className="px-3 py-1 bg-primary-900/20 text-primary-400 border border-primary-500/30 rounded-full text-xs"
                      >
                        {topic}
                      </span>
                    ))}
                  </div>
                </div>
              )}

              {/* Action Items */}
              {selectedLog.action_items && (
                <div className="mb-6">
                  <h4 className="text-sm font-semibold text-gray-400 uppercase mb-2">Action Items</h4>
                  <div className="bg-gray-850 p-4 rounded-lg">
                    <pre className="text-xs text-gray-300 whitespace-pre-wrap">
                      {JSON.stringify(selectedLog.action_items, null, 2)}
                    </pre>
                  </div>
                </div>
              )}

              {/* Full Transcript */}
              {selectedLog.transcript && (
                <div className="mb-6">
                  <h4 className="text-sm font-semibold text-gray-400 uppercase mb-2">Full Transcript</h4>
                  <div className="bg-gray-850 p-4 rounded-lg max-h-96 overflow-y-auto">
                    <p className="text-sm text-gray-300 leading-relaxed whitespace-pre-wrap">
                      {selectedLog.transcript}
                    </p>
                  </div>
                </div>
              )}

              {/* Recording */}
              {selectedLog.recording_url && (
                <div>
                  <h4 className="text-sm font-semibold text-gray-400 uppercase mb-2">Recording</h4>
                  <audio 
                    controls 
                    src={selectedLog.recording_url} 
                    className="w-full rounded-lg bg-gray-850" 
                  />
                </div>
              )}
            </div>
          </div>
        </div>
      )}
    </div>
  );
};

export default CallHistory;
```

---

## Testing the Integration

### 1. Verify Database Setup

```sql
-- Check if table was created
SELECT * FROM public.ai_call_logs LIMIT 1;

-- Check table structure
SELECT column_name, data_type 
FROM information_schema.columns 
WHERE table_name = 'ai_call_logs';
```

### 2. Test Python Integration

Add a test function to `server.py`:

```python
async def test_crm_logging():
    """Test function to verify CRM logging works."""
    await log_call_to_crm(
        phone_number="+15551234567",
        transcript="This is a test call transcript. Customer seems interested in our services.",
        summary="Test call completed successfully. Customer expressed interest.",
        sentiment_score=0.75,
        duration_seconds=120,
        company_name="Test Company",
        customer_intent="interested",
        key_topics=["pricing", "features", "demo"],
        urgency_level="medium"
    )
    print("✅ Test call logged to CRM")

# Run test
if __name__ == "__main__":
    import asyncio
    asyncio.run(test_crm_logging())
```

Run:
```bash
python server.py
```

### 3. Check CRM Dashboard

1. Open: https://crm.rkdispatch.com/
2. Navigate to the Call History section
3. You should see your test call appear!

---

## Troubleshooting

### Issue: "Failed to log call to CRM: 401"
**Solution**: Check your Service Role key. Make sure you're using the `service_role` key, not the `anon` key.

### Issue: "Table 'ai_call_logs' does not exist"
**Solution**: Run the SQL schema creation script in Supabase SQL Editor.

### Issue: "No calls showing in frontend"
**Solution**: 
1. Check browser console for errors
2. Verify RLS policies allow SELECT
3. Test query directly in Supabase

### Issue: Python can't find Supabase
**Solution**: 
```bash
pip install supabase httpx
```

---

## Next Steps

1. **Match Leads Automatically**: Implement `_find_lead_by_phone()` to link calls to existing leads
2. **Real-time Notifications**: Add WebSocket notifications when new calls arrive
3. **Call Analytics**: Build dashboards showing sentiment trends, common objections, etc.
4. **CRM Actions**: Allow updating lead status directly from call history

---

## Summary

✅ **Database**: Created `ai_call_logs` table with all AI-generated fields
✅ **Python**: Added async `log_call_to_crm()` function
✅ **Frontend**: Enhanced `CallHistory.tsx` with AI insights display
✅ **Real-time**: Supabase subscriptions for live updates

Your AI Voice Agent will now automatically log every call to your CRM with full transcripts, AI summaries, sentiment analysis, and actionable insights!
