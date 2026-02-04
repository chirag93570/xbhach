# 🎯 CRM Integration - Quick Reference Guide

## 📁 Files Created

All integration files are in `/app/crm_integration/`:

1. **`01_supabase_schema.sql`** - Database schema for Supabase
2. **`02_python_integration.py`** - Python code for server.py
3. **`03_typescript_types.ts`** - TypeScript types to add
4. **`04_CallHistory.tsx`** - Complete React component
5. **`CRM_INTEGRATION.md`** - Full detailed guide

---

## ⚡ 5-Minute Setup

### Step 1: Database (2 minutes)

1. Go to https://supabase.com/dashboard/project/alxaiqatnkaqannrwedg/sql
2. Copy contents of `01_supabase_schema.sql`
3. Paste and click "Run"
4. ✅ Done! Table `ai_call_logs` created

### Step 2: Python (2 minutes)

1. Open your `server.py` file
2. Add at the top:
   ```python
   import httpx
   from datetime import datetime
   
   SUPABASE_URL = "https://alxaiqatnkaqannrwedg.supabase.co"
   SUPABASE_SERVICE_KEY = "YOUR_SERVICE_KEY_HERE"  # Get from Supabase
   
   http_client = httpx.AsyncClient(timeout=30.0)
   ```

3. Copy the `log_call_to_crm()` function from `02_python_integration.py`
4. Paste it anywhere in your `server.py`
5. Find where your AI completes call processing
6. Add this line:
   ```python
   asyncio.create_task(log_call_to_crm(
       phone_number="+15551234567",
       transcript=transcript_text,
       summary=ai_summary,
       sentiment_score=0.85,
       duration_seconds=180
   ))
   ```

### Step 3: Frontend (1 minute)

1. Add `AICallLog` type to `/my_crm_source_code/services/types.ts` (from `03_typescript_types.ts`)
2. Replace `/my_crm_source_code/components/CallHistory.tsx` with `04_CallHistory.tsx`
3. ✅ Done!

---

## 🧪 Testing

### Test Python Integration

```bash
cd /app/crm_integration
python 02_python_integration.py
```

You should see:
```
🧪 Testing CRM Integration...
✅ Call logged to CRM: +15551234567
✅ Test completed! Check your CRM at https://crm.rkdispatch.com/
```

### Test Frontend

1. Open: https://crm.rkdispatch.com/
2. Navigate to Call History
3. You should see the test call!

---

## 🔑 Getting Your Service Key

1. Go to: https://supabase.com/dashboard/project/alxaiqatnkaqannrwedg/settings/api
2. Look for **"Project API keys"**
3. Copy the **`service_role`** key (NOT the `anon` key)
4. Paste it in `server.py`:
   ```python
   SUPABASE_SERVICE_KEY = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9..."
   ```

**⚠️ Important**: Keep this key secret! Don't commit it to git.

---

## 📊 What Gets Logged

Every time a call completes, your CRM will store:

✅ **Call Metadata**: Phone, company, duration, timestamp
✅ **AI Analysis**: Summary, sentiment score (-1 to 1), customer intent
✅ **Insights**: Key topics, action items, urgency level
✅ **Conversation**: Full transcript
✅ **Recording**: Audio URL (if available)
✅ **Objections & Signals**: What the customer said

---

## 🎨 UI Features

The new CallHistory component includes:

- 🔍 **Search**: Filter by phone, company, transcript
- 📊 **Sentiment Icons**: Visual indicators (↑ positive, ↓ negative)
- 🚨 **Urgency Badges**: High/medium/low color-coded
- 💬 **Detailed Modal**: Click any call to see full details
- 🔴 **Real-time Updates**: New calls appear automatically
- 🎵 **Audio Player**: Play recordings inline

---

## 🔧 Common Integration Points

### Where to Add the Logging Call

Look for these patterns in your `server.py`:

**Pattern 1: After transcription completes**
```python
def on_transcription_complete(transcript):
    # Your existing code...
    
    # ADD HERE:
    asyncio.create_task(log_call_to_crm(...))
```

**Pattern 2: When call status changes**
```python
if call_status == "completed":
    # Your existing code...
    
    # ADD HERE:
    asyncio.create_task(log_call_to_crm(...))
```

**Pattern 3: After AI analysis**
```python
ai_analysis = analyze_with_ollama(transcript)

# ADD HERE:
asyncio.create_task(log_call_to_crm(
    phone_number=phone,
    transcript=transcript,
    summary=ai_analysis["summary"],
    sentiment_score=ai_analysis["sentiment"],
    # ... other fields
))
```

---

## 🎯 Example: Complete Integration

Here's a complete example of how it looks in `server.py`:

```python
import asyncio
import httpx
from datetime import datetime

# Configuration
SUPABASE_URL = "https://alxaiqatnkaqannrwedg.supabase.co"
SUPABASE_SERVICE_KEY = "your_key_here"
http_client = httpx.AsyncClient(timeout=30.0)

# ... (paste log_call_to_crm function here)

# Your existing call handling code
async def handle_call_completion(call_data):
    phone = call_data["phone"]
    transcript = call_data["transcript"]
    
    # Your AI analysis
    analysis = await analyze_with_ai(transcript)
    
    # 🔥 Log to CRM (non-blocking)
    asyncio.create_task(log_call_to_crm(
        phone_number=phone,
        transcript=transcript,
        summary=analysis["summary"],
        sentiment_score=analysis["sentiment"],
        customer_intent=analysis["intent"],
        key_topics=analysis["topics"],
        duration_seconds=call_data["duration"],
        urgency_level="high" if analysis["urgent"] else "medium"
    ))
    
    print(f"✅ Call {phone} logged to CRM")
```

---

## 🐛 Troubleshooting

### "401 Unauthorized"
- ❌ Wrong: Using `anon` key
- ✅ Right: Using `service_role` key

### "Table does not exist"
- Run the SQL schema in Supabase SQL Editor

### "Module not found: httpx"
```bash
pip install httpx supabase
```

### Frontend shows no calls
1. Check browser console (F12) for errors
2. Verify table has data: `SELECT * FROM ai_call_logs;` in Supabase
3. Check RLS policies allow SELECT

### Python error: "Connection refused"
- Make sure you're using the correct `SUPABASE_URL`
- Check internet connection

---

## 📈 Next Steps

Once basic integration works:

1. **Auto-match Leads**: Implement `find_lead_by_phone()` to link calls to existing leads
2. **Real-time Dashboard**: Show "Call in Progress" with live transcription
3. **Analytics**: Build charts for sentiment trends, common objections
4. **Alerts**: Send notifications for high-urgency calls
5. **CRM Updates**: Auto-update lead status based on call outcome

---

## 📞 Support

- **Full Guide**: `/app/CRM_INTEGRATION.md`
- **Python Reference**: `/app/crm_integration/02_python_integration.py`
- **React Component**: `/app/crm_integration/04_CallHistory.tsx`

---

## ✅ Checklist

- [ ] SQL schema created in Supabase
- [ ] Service role key obtained and added to `server.py`
- [ ] `log_call_to_crm()` function added to `server.py`
- [ ] Function called after call completion
- [ ] TypeScript types added to `types.ts`
- [ ] `CallHistory.tsx` updated
- [ ] Test call logged successfully
- [ ] CRM dashboard shows test call

---

**Status: Ready to integrate!** 🚀
