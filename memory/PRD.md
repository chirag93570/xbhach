# Call Intelligence System - Product Requirements Document

## Original Problem Statement
Build a real-time "Call Intelligence" system using existing infrastructure to avoid paid services:
- **Telephony:** FreePBX server on Hetzner
- **Audio Processing:** Stream audio via AudioSocket protocol
- **AI Processing:** Local PC with RTX 3060 running:
  - Whisper (faster-whisper) for Speech-to-Text
  - Llama 3.1 8B via Ollama for analysis
- **Database:** Supabase (PostgreSQL) integrated with existing React CRM
- **Architecture:** Split-stack with Tailscale VPN connection

## Architecture

```
Hetzner FreePBX → (Tailscale VPN) → Local PC (AI Server) → Supabase → CRM/Dashboard
```

### Key Components
1. **FreePBX/Asterisk** - Telephony system on Hetzner
2. **AudioSocket Server** - Python TCP server receiving audio streams
3. **Whisper Service** - GPU-accelerated speech-to-text (large-v3)
4. **Ollama Service** - LLM analysis using Llama 3.1 8B
5. **Supabase** - Cloud PostgreSQL database
6. **Dashboard Frontend** - React app for call visualization

## User Configuration
- **Supabase URL:** https://alxaiqatnkaqannrwedg.supabase.co
- **Tailscale IP:** 100.125.151.106
- **CRM:** crm.rkdispatch.com

---

## What's Been Implemented (February 2025)

### Backend (Python/FastAPI)
- [x] AudioSocket TCP server for receiving Asterisk audio
- [x] Whisper integration for real-time transcription
- [x] Ollama integration for AI analysis
- [x] WebSocket manager for real-time frontend updates
- [x] Supabase integration (migrated from MongoDB)
- [x] REST API endpoints for calls, transcripts, analytics

### Frontend (React)
- [x] Live Dashboard - Shows active calls with status indicators
- [x] Call History - Browse/search past calls
- [x] Call Detail - Full transcript with AI analysis sidebar
- [x] Analytics Dashboard - Metrics overview

### Database
- [x] Supabase schema for `ai_call_logs` table
- [x] Row Level Security policies
- [x] Performance indexes

### Configuration Files
- [x] FreePBX dialplan (extensions_custom.conf) with Tailscale IP
- [x] Backend .env with Supabase credentials
- [x] FINAL_SETUP_GUIDE.md - Complete deployment guide

---

## Prioritized Backlog

### P0 - Critical (User Must Complete)
1. **Create ai_call_logs table in Supabase** - Run the SQL from FINAL_SETUP_GUIDE.md
2. **Set up local Python AI server** - Copy files to local PC, install dependencies
3. **Configure FreePBX** - Apply extensions_custom.conf on Hetzner server
4. **Test end-to-end flow** - Make a test call

### P1 - High Priority (Future)
1. **Stereo audio diarization** - Separate agent/customer audio channels for accurate speaker labels
2. **PII redaction** - Scrub sensitive data before logging
3. **Real-time coaching** - Generate suggestions during calls

### P2 - Medium Priority (Enhancements)
1. **Charts visualization** - Add Recharts for analytics
2. **Recording storage** - Store audio files in Supabase storage
3. **Lead linking** - Auto-match calls to CRM leads by phone number
4. **Export functionality** - Export call reports as PDF/CSV

---

## File Structure

```
/app/
├── backend/
│   ├── audiosocket_server.py   # TCP server for FreePBX audio
│   ├── server_supabase.py      # FastAPI REST API
│   ├── whisper_service.py      # Speech-to-text
│   ├── ollama_service.py       # AI analysis
│   ├── websocket_manager.py    # Real-time updates
│   ├── models.py               # Data models
│   ├── requirements.txt        # Python dependencies
│   └── .env                    # Supabase credentials
├── frontend/src/
│   ├── components/
│   │   ├── CallDashboard.js    # Live calls view
│   │   ├── CallHistory.js      # Past calls list
│   │   ├── CallDetail.js       # Individual call view
│   │   ├── Analytics.js        # Metrics dashboard
│   │   ├── Navigation.js       # Nav bar
│   │   └── LiveCall.js         # Active call component
│   └── App.js                  # Router
├── freepbx_config/
│   └── extensions_custom.conf  # Asterisk dialplan
├── crm_integration/
│   ├── 01_supabase_schema.sql  # Database schema
│   └── QUICK_REFERENCE.md      # Integration guide
├── FINAL_SETUP_GUIDE.md        # Complete setup instructions
└── memory/
    └── PRD.md                  # This file
```

---

## API Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/` | GET | API info and health check |
| `/api/calls` | GET | List all calls (with filters) |
| `/api/calls/{id}` | GET | Get single call |
| `/api/calls` | POST | Create new call |
| `/api/calls/{id}` | PATCH | Update call |
| `/api/calls/{id}/transcript` | GET | Get full transcript with analysis |
| `/api/search/calls` | GET | Search calls by content |
| `/api/analytics/summary` | GET | Get aggregate metrics |
| `/ws` | WebSocket | Real-time updates |

---

## Database Schema

**Table: ai_call_logs**
- `id` UUID (PK)
- `phone_number` TEXT
- `company_name` TEXT
- `call_direction` TEXT (inbound/outbound)
- `timestamp` TIMESTAMPTZ
- `started_at` TIMESTAMPTZ
- `ended_at` TIMESTAMPTZ
- `duration_seconds` INTEGER
- `transcript` TEXT
- `summary` TEXT
- `sentiment_score` DECIMAL(-1 to 1)
- `customer_intent` TEXT
- `outcome` TEXT
- `urgency_level` TEXT (low/medium/high)
- `key_topics` TEXT[]
- `action_items` JSONB
- `objections_raised` TEXT[]
- `buying_signals` TEXT[]

---

## Next Steps for User

1. Follow `FINAL_SETUP_GUIDE.md` to complete the deployment
2. Create the `ai_call_logs` table in Supabase
3. Set up the Python AI server on local PC
4. Update FreePBX configuration
5. Test with a real phone call
