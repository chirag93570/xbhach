# Call Intelligence System - Complete Setup Guide

## Your System Architecture

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                          HETZNER SERVER (Cloud)                              │
│                                                                              │
│   ┌─────────────────────────────────────────────────────────────────────┐   │
│   │                         FreePBX/Asterisk                             │   │
│   │                                                                      │   │
│   │  1. Receives phone calls                                            │   │
│   │  2. Uses AudioSocket to stream audio to your local PC               │   │
│   │                                                                      │   │
│   └───────────────────────────────┬─────────────────────────────────────┘   │
│                                   │                                          │
│                                   │ AudioSocket TCP                          │
│                                   │ (Tailscale VPN)                          │
└───────────────────────────────────┼──────────────────────────────────────────┘
                                    │
                                    ▼
┌───────────────────────────────────┴──────────────────────────────────────────┐
│                      YOUR LOCAL PC (RTX 3060)                                │
│                      Tailscale IP: 100.125.151.106                           │
│                                                                              │
│   ┌─────────────────────┐   ┌─────────────────────┐   ┌────────────────────┐│
│   │  AudioSocket Server │   │   Whisper (GPU)     │   │   Ollama (Llama)   ││
│   │  Port: 9092         │──▶│   Speech-to-Text    │──▶│   AI Analysis      ││
│   │                     │   │   large-v3 model    │   │   llama3.1:8b      ││
│   └─────────────────────┘   └─────────────────────┘   └─────────┬──────────┘│
│                                                                  │           │
└──────────────────────────────────────────────────────────────────┼───────────┘
                                                                   │
                                                                   │ HTTPS API
                                                                   ▼
┌──────────────────────────────────────────────────────────────────┴───────────┐
│                              SUPABASE (Cloud)                                 │
│                                                                               │
│   URL: https://alxaiqatnkaqannrwedg.supabase.co                              │
│                                                                               │
│   ┌─────────────────────────────────────────────────────────────────────┐    │
│   │  ai_call_logs table                                                  │    │
│   │  - id, transcript, summary, sentiment_score, key_topics, etc.        │    │
│   └─────────────────────────────────────────────────────────────────────┘    │
│                                                                               │
└───────────────────────────────────────────────────────────────────────────────┘
                                    │
                                    │ Read/Write
                                    ▼
┌───────────────────────────────────┴───────────────────────────────────────────┐
│                          YOUR EXISTING CRM                                     │
│                          (crm.rkdispatch.com)                                  │
│                                                                                │
│   Your CRM can read from ai_call_logs table to display call intelligence      │
│                                                                                │
└────────────────────────────────────────────────────────────────────────────────┘
```

---

## STEP 1: Supabase Database Setup (5 minutes)

### 1.1 Create the `ai_call_logs` Table

Go to your Supabase Dashboard → **SQL Editor** → Run this SQL:

```sql
-- ================================================
-- AI Call Logs Table for Supabase
-- ================================================

-- Create AI Call Logs Table
CREATE TABLE IF NOT EXISTS public.ai_call_logs (
    id UUID DEFAULT gen_random_uuid() PRIMARY KEY,
    
    -- Link to existing leads table (optional)
    lead_id UUID REFERENCES public.leads(id) ON DELETE SET NULL,
    
    -- Call Metadata
    phone_number TEXT NOT NULL DEFAULT 'unknown',
    company_name TEXT,
    call_direction TEXT CHECK (call_direction IN ('inbound', 'outbound')) DEFAULT 'inbound',
    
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
    outcome TEXT DEFAULT 'Active',
    urgency_level TEXT CHECK (urgency_level IN ('low', 'medium', 'high')),
    
    -- Additional AI Data
    key_topics TEXT[],
    action_items JSONB,
    objections_raised TEXT[],
    buying_signals TEXT[],
    
    -- Recording (optional)
    recording_url TEXT,
    
    -- Metadata
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

-- Create indexes for performance
CREATE INDEX IF NOT EXISTS idx_ai_call_logs_phone ON public.ai_call_logs(phone_number);
CREATE INDEX IF NOT EXISTS idx_ai_call_logs_lead_id ON public.ai_call_logs(lead_id);
CREATE INDEX IF NOT EXISTS idx_ai_call_logs_timestamp ON public.ai_call_logs(timestamp DESC);
CREATE INDEX IF NOT EXISTS idx_ai_call_logs_sentiment ON public.ai_call_logs(sentiment_score);

-- Create updated_at trigger
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS update_ai_call_logs_updated_at ON public.ai_call_logs;
CREATE TRIGGER update_ai_call_logs_updated_at
    BEFORE UPDATE ON public.ai_call_logs
    FOR EACH ROW
    EXECUTE FUNCTION update_updated_at_column();

-- Enable Row Level Security (RLS)
ALTER TABLE public.ai_call_logs ENABLE ROW LEVEL SECURITY;

-- Create policies
DROP POLICY IF EXISTS "Enable read access for all users" ON public.ai_call_logs;
CREATE POLICY "Enable read access for all users" ON public.ai_call_logs
    FOR SELECT USING (true);

DROP POLICY IF EXISTS "Enable insert for service role" ON public.ai_call_logs;
CREATE POLICY "Enable insert for service role" ON public.ai_call_logs
    FOR INSERT WITH CHECK (true);

DROP POLICY IF EXISTS "Enable update for service role" ON public.ai_call_logs;
CREATE POLICY "Enable update for service role" ON public.ai_call_logs
    FOR UPDATE USING (true);

-- Grant permissions
GRANT ALL ON public.ai_call_logs TO service_role;
GRANT SELECT ON public.ai_call_logs TO anon, authenticated;

-- Verify table creation
SELECT 'ai_call_logs table created successfully!' AS status;
```

**Expected Output:** `ai_call_logs table created successfully!`

### 1.2 Verify Table Creation

In Supabase Dashboard → **Table Editor** → You should see the `ai_call_logs` table.

---

## STEP 2: Your Local PC Setup (RTX 3060)

### 2.1 Prerequisites

On your Windows/Linux PC with RTX 3060, you need:

1. **Python 3.10+** installed
2. **CUDA 11.8+** installed (for GPU acceleration)
3. **Ollama** installed for LLM inference
4. **Tailscale** connected (you already have this: `100.125.151.106`)

### 2.2 Install Ollama

**Windows:**
Download and install from: https://ollama.com/download/windows

**Linux:**
```bash
curl -fsSL https://ollama.com/install.sh | sh
```

After installing, pull the Llama model:
```bash
ollama pull llama3.1:8b
```

### 2.3 Create Project Folder

Create a folder on your PC, e.g., `C:\CallIntelligence` or `~/call-intelligence/`

### 2.4 Copy These Files to Your PC

Copy the following files from this project to your local PC:

| File to Copy | Put it Here (on your PC) |
|--------------|-------------------------|
| `backend/audiosocket_server.py` | `C:\CallIntelligence\audiosocket_server.py` |
| `backend/whisper_service.py` | `C:\CallIntelligence\whisper_service.py` |
| `backend/ollama_service.py` | `C:\CallIntelligence\ollama_service.py` |
| `backend/websocket_manager.py` | `C:\CallIntelligence\websocket_manager.py` |
| `backend/models.py` | `C:\CallIntelligence\models.py` |
| `backend/requirements.txt` | `C:\CallIntelligence\requirements.txt` |

### 2.5 Create `.env` File on Your PC

Create a file `C:\CallIntelligence\.env` with:

```env
SUPABASE_URL=https://alxaiqatnkaqannrwedg.supabase.co
SUPABASE_SERVICE_KEY=eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6ImFseGFpcWF0bmthcWFubnJ3ZWRnIiwicm9sZSI6InNlcnZpY2Vfcm9sZSIsImlhdCI6MTc2NzgwMjUwOCwiZXhwIjoyMDgzMzc4NTA4fQ.228gkW05LAhGYebwkmxMySRZt-QRmZZDVCS9ZaZy6TY
CORS_ORIGINS=https://crm.rkdispatch.com,http://localhost:3000,*
```

### 2.6 Install Python Dependencies

Open Command Prompt/Terminal in `C:\CallIntelligence\`:

```bash
# Create virtual environment
python -m venv venv

# Activate it
# Windows:
venv\Scripts\activate
# Linux/Mac:
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

### 2.7 Start the AudioSocket Server

```bash
# Make sure you're in the CallIntelligence folder
# With virtual environment activated

python audiosocket_server.py
```

**Expected Output:**
```
2024-XX-XX INFO AudioSocket server listening on ('0.0.0.0', 9092)
INFO Whisper model: large-v3 on cuda
INFO Ollama model: llama3.1:8b
```

**Keep this terminal running!** This is your AI server.

---

## STEP 3: FreePBX Configuration (Hetzner Server)

### 3.1 SSH into Your Hetzner Server

```bash
ssh root@your-hetzner-server
```

### 3.2 Edit extensions_custom.conf

Open the file:
```bash
nano /etc/asterisk/extensions_custom.conf
```

**Copy and paste this entire configuration:**

```ini
; ============================================
; Call Intelligence AudioSocket Configuration
; Your Tailscale IP: 100.125.151.106
; ============================================

[ai-stream-tap]
exten => s,1,NoOp(=== Starting AI Call Intelligence Stream ===)
 same => n,Answer()
 same => n,Set(CALL_UUID=${CHANNEL(uniqueid)})
 same => n,NoOp(Call UUID: ${CALL_UUID})
 same => n,AudioSocket(${CALL_UUID},100.125.151.106:9092)
 same => n,NoOp(AudioSocket connection ended)
 same => n,Hangup()

[ai-tap-inbound]
exten => s,1,NoOp(=== Tapping Inbound Call for AI ===)
 same => n,Set(TARGET_CHANNEL=${ARG1})
 same => n,NoOp(Target Channel: ${TARGET_CHANNEL})
 same => n,ChanSpy(${TARGET_CHANNEL},Wb(ai-stream-tap^s^1))
 same => n,Return()

[ai-tap-outbound]
exten => s,1,NoOp(=== Tapping Outbound Call for AI ===)
 same => n,Set(TARGET_CHANNEL=${ARG1})
 same => n,NoOp(Target Channel: ${TARGET_CHANNEL})
 same => n,ChanSpy(${TARGET_CHANNEL},Wb(ai-stream-tap^s^1))
 same => n,Return()

[ai-dynamic-tap]
exten => spy,1,NoOp(=== Dynamic AI Tap via AMI ===)
 same => n,Set(TARGET=${TARGET_CHANNEL})
 same => n,ChanSpy(${TARGET},Wb(ai-stream-tap^s^1))
 same => n,Hangup()
```

Save and exit (`Ctrl+X`, then `Y`, then `Enter`).

### 3.3 Reload Asterisk

```bash
asterisk -rx "dialplan reload"
```

**Verify the configuration:**
```bash
asterisk -rx "dialplan show ai-stream-tap"
```

**Expected Output:** Should show the dialplan you just created.

---

## STEP 4: Testing the Connection

### 4.1 Test Tailscale Connectivity

From your Hetzner server, ping your local PC:
```bash
ping 100.125.151.106
```

**Expected:** You should get ping responses. If not, check your Tailscale configuration.

### 4.2 Test TCP Port

From Hetzner, test if the AudioSocket port is reachable:
```bash
nc -zv 100.125.151.106 9092
```

**Expected:** `Connection to 100.125.151.106 9092 port [tcp/*] succeeded!`

If this fails:
1. Make sure `audiosocket_server.py` is running on your PC
2. Check Windows Firewall / Linux firewall - allow port 9092
3. On Windows: `netsh advfirewall firewall add rule name="AudioSocket" dir=in action=allow protocol=TCP localport=9092`

### 4.3 Test with a Phone Call

1. Make sure your AudioSocket server is running on your PC
2. Make a test call through your FreePBX system
3. Watch the terminal on your PC - you should see:
   ```
   INFO New AudioSocket connection from ('HETZNER_IP', XXXXX)
   INFO Received UUID: 1234567890.123
   INFO Created call record: abc-def-ghi-jkl
   ```

---

## STEP 5: View Call Data in Supabase

After a call completes:

1. Go to Supabase Dashboard → **Table Editor** → `ai_call_logs`
2. You should see a new row with:
   - `transcript` - Full call transcript
   - `summary` - AI-generated summary
   - `sentiment_score` - Sentiment analysis
   - `key_topics` - Extracted topics
   - `action_items` - Follow-up actions

---

## STEP 6: Integrate with Your Existing CRM

Your existing CRM at `crm.rkdispatch.com` can now read from the `ai_call_logs` table.

### Option A: Direct Database Query

In your CRM's backend (Laravel/Node.js), query:

```sql
SELECT * FROM ai_call_logs ORDER BY timestamp DESC LIMIT 50;
```

### Option B: Use Supabase Client

```javascript
// In your CRM frontend
import { createClient } from '@supabase/supabase-js'

const supabase = createClient(
  'https://alxaiqatnkaqannrwedg.supabase.co',
  'YOUR_ANON_KEY'  // Use anon key for frontend
)

// Fetch recent call logs
const { data, error } = await supabase
  .from('ai_call_logs')
  .select('*')
  .order('timestamp', { ascending: false })
  .limit(50)
```

### Option C: Use This Project's Dashboard

This project includes a standalone dashboard at:
- **Preview URL:** https://ai-call-analyzer.preview.emergentagent.com

This dashboard is separate from your CRM and shows real-time call data.

---

## Troubleshooting

### Problem: AudioSocket server won't start

**Error:** `CUDA out of memory`
**Solution:** Reduce Whisper model size in `audiosocket_server.py`:
```python
self.whisper_service = WhisperService(
    model_size="medium",  # Changed from "large-v3"
    device="cuda",
    compute_type="float16"
)
```

### Problem: No connection from FreePBX

**Check 1:** Is Tailscale connected on both ends?
```bash
# On Hetzner
tailscale status

# On your PC
tailscale status
```

**Check 2:** Is the AudioSocket server listening?
```bash
# On your PC (Linux)
netstat -tlnp | grep 9092

# On your PC (Windows PowerShell)
netstat -an | findstr 9092
```

### Problem: Supabase write fails

**Error:** `Failed to create call: 404`
**Solution:** Make sure you created the `ai_call_logs` table (Step 1.1)

**Error:** `unauthorized`
**Solution:** Check that your Service Key is correct in `.env`

### Problem: Whisper transcription is slow

**Check:** Is GPU being used?
```python
# Add this to debug
import torch
print(f"CUDA available: {torch.cuda.is_available()}")
print(f"GPU: {torch.cuda.get_device_name(0)}")
```

If CUDA is not available, reinstall PyTorch with CUDA:
```bash
pip uninstall torch
pip install torch --index-url https://download.pytorch.org/whl/cu118
```

---

## Files Summary

| File | Location | Purpose |
|------|----------|---------|
| `audiosocket_server.py` | Your PC | Receives audio from FreePBX |
| `whisper_service.py` | Your PC | Speech-to-text using Whisper |
| `ollama_service.py` | Your PC | AI analysis using Llama 3.1 |
| `websocket_manager.py` | Your PC | Real-time updates to dashboard |
| `models.py` | Your PC | Data models |
| `.env` | Your PC | Supabase credentials |
| `extensions_custom.conf` | Hetzner/FreePBX | Asterisk dialplan |
| `01_supabase_schema.sql` | Supabase | Database schema |

---

## Quick Start Checklist

- [ ] Created `ai_call_logs` table in Supabase
- [ ] Installed Ollama and pulled `llama3.1:8b`
- [ ] Copied Python files to your PC
- [ ] Created `.env` with Supabase credentials
- [ ] Installed Python dependencies
- [ ] Started `audiosocket_server.py`
- [ ] Updated FreePBX `extensions_custom.conf`
- [ ] Reloaded Asterisk dialplan
- [ ] Tested Tailscale connectivity
- [ ] Made a test call

---

## Support

If you need help with:
- **FreePBX dialplan issues:** Check `/var/log/asterisk/full` for errors
- **Python errors:** Check the terminal where `audiosocket_server.py` is running
- **Supabase issues:** Check the Supabase logs in the Dashboard

For additional assistance, share the specific error messages you're seeing.
