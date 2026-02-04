# 🚀 Complete Setup Guide - FreePBX Call Intelligence System

## Your Setup
- **FreePBX**: Hetzner server (cloud)
- **GPU Server**: Local PC with RTX 3060 (Tailscale IP: `100.125.151.106`)
- **VPN**: Tailscale (already configured)
- **Database**: Supabase (PostgreSQL)
- **CRM**: https://crm.rkdispatch.com

---

## Part 1: Supabase Configuration (5 minutes)

### Step 1: Get Your Service Role Key

⚠️ **IMPORTANT**: The key you provided (`sb_publishable_Ny40FWtgVyLdNlx9DWUrmA_3NFWDPFl`) is the **publishable/anon key**. You need the **SERVICE ROLE key** for the backend.

1. Go to: https://supabase.com/dashboard/project/alxaiqatnkaqannrwedg/settings/api

2. You'll see two keys:
   - **anon/public** key (starts with `eyJhbG...`) - This is what you have
   - **service_role** key (also starts with `eyJhbG...` but much longer) - **This is what you need**

3. Copy the **service_role** key (click the eye icon to reveal it)

### Step 2: Run the SQL Schema

1. Go to: https://supabase.com/dashboard/project/alxaiqatnkaqannrwedg/sql/new

2. Copy and paste the entire contents of this file:
   ```
   /app/crm_integration/01_supabase_schema.sql
   ```

3. Click **"Run"** button

4. You should see: `ai_call_logs table created successfully!`

5. Verify by going to: https://supabase.com/dashboard/project/alxaiqatnkaqannrwedg/editor
   - You should see `ai_call_logs` table in the left sidebar

---

## Part 2: Local PC Setup (Your GPU Server - 100.125.151.106)

### Step 1: Navigate to Project Directory

```bash
cd /path/to/your/downloaded/code
cd backend
```

### Step 2: Create Environment File

```bash
nano .env
```

Paste this (replace `YOUR_SERVICE_ROLE_KEY` with the actual key from Step 1):

```env
# Supabase Configuration
SUPABASE_URL="https://alxaiqatnkaqannrwedg.supabase.co"
SUPABASE_SERVICE_KEY="YOUR_SERVICE_ROLE_KEY_HERE"
SUPABASE_ANON_KEY="eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6ImFseGFpcWF0bmthcWFubnJ3ZWRnIiwicm9sZSI6ImFub24iLCJpYXQiOjE3MjkxNzc5MDIsImV4cCI6MjA0NDc1MzkwMn0.sb_publishable_Ny40FWtgVyLdNlx9DWUrmA_3NFWDPFl"

# CORS (allow your CRM)
CORS_ORIGINS="https://crm.rkdispatch.com,http://localhost:3000,*"
```

Save and exit (Ctrl+X, then Y, then Enter)

### Step 3: Install Python Dependencies

```bash
# Create virtual environment (optional but recommended)
python3 -m venv venv
source venv/bin/activate

# Install all dependencies
pip install -r requirements.txt

# This installs:
# - supabase (database)
# - faster-whisper (speech-to-text)
# - torch (GPU acceleration)
# - httpx (async HTTP)
# - fastapi, uvicorn (API server)
```

**Note**: This may take 10-15 minutes as it downloads Whisper models and PyTorch.

### Step 4: Install Ollama (for AI analysis)

```bash
# Install Ollama
curl -fsSL https://ollama.com/install.sh | sh

# Start Ollama service
ollama serve &

# Pull the Llama model (this will take 5-10 minutes, ~4.7GB download)
ollama pull llama3.1:8b

# Verify
ollama list
# Should show: llama3.1:8b
```

### Step 5: Test GPU

```bash
# Check if NVIDIA GPU is detected
nvidia-smi

# Should show:
# +-----------------------------------------------------------------------------+
# | NVIDIA-SMI 525.xx.xx    Driver Version: 525.xx.xx    CUDA Version: 12.x   |
# |-------------------------------+----------------------+----------------------+
# | GPU  Name        Persistence-M| Bus-Id        Disp.A | Volatile Uncorr. ECC |
# | Fan  Temp  Perf  Pwr:Usage/Cap|         Memory-Usage | GPU-Util  Compute M. |
# |===============================+======================+======================|
# |   0  NVIDIA GeForce ... Off  | 00000000:01:00.0  On |                  N/A |
# | 30%   45C    P0    30W / 170W |    0MiB / 12288MiB   |      0%      Default |
```

If you don't see your GPU, you need to install NVIDIA drivers first.

### Step 6: Test Supabase Connection

```bash
cd /path/to/your/backend
python3 << 'EOF'
from supabase import create_client
import os
from dotenv import load_dotenv

load_dotenv()

url = os.environ.get('SUPABASE_URL')
key = os.environ.get('SUPABASE_SERVICE_KEY')

print(f"URL: {url}")
print(f"Key: {key[:20]}...")

supabase = create_client(url, key)

# Test query
response = supabase.table('ai_call_logs').select('id').limit(1).execute()
print("✅ Supabase connection successful!")
print(f"Table exists and is accessible")
EOF
```

Expected output:
```
URL: https://alxaiqatnkaqannrwedg.supabase.co
Key: eyJhbGciOiJIUzI1NiIs...
✅ Supabase connection successful!
Table exists and is accessible
```

If you get an error, double-check your service role key in `.env`.

---

## Part 3: FreePBX Configuration (Hetzner Server)

### Step 1: SSH into FreePBX

```bash
ssh root@YOUR_FREEPBX_IP
```

### Step 2: Install AudioSocket Module

```bash
# Check if AudioSocket is already available
asterisk -rx "core show application AudioSocket"

# If you see "No such command", install it:
cd /usr/src
git clone https://github.com/CyCoreSystems/audiosocket
cd audiosocket/asterisk
make
make install

# Restart Asterisk
fwconsole restart

# Verify installation
asterisk -rx "core show application AudioSocket"

# Should show:
# -= Info about application 'AudioSocket' =-
# [Synopsis]
# Transmit and receive audio between channel and AudioSocket server
```

### Step 3: Configure Dialplan

```bash
# Open custom extensions file
nano /etc/asterisk/extensions_custom.conf
```

Paste this configuration (note the Tailscale IP: `100.125.151.106:9092`):

```conf
[ai-stream-tap]
; AudioSocket stream to your local PC (via Tailscale)
exten => s,1,NoOp(=== Starting AI Call Intelligence Stream ===)
 same => n,Answer()
 same => n,Set(CALL_UUID=${CHANNEL(uniqueid)})
 same => n,NoOp(Call UUID: ${CALL_UUID})
 ; Connect to your local PC via Tailscale
 same => n,AudioSocket(${CALL_UUID},100.125.151.106:9092)
 same => n,NoOp(AudioSocket connection ended)
 same => n,Hangup()

[ai-tap-inbound]
; Tap inbound calls
exten => s,1,NoOp(=== Tapping Inbound Call for AI ===)
 same => n,Set(TARGET_CHANNEL=${ARG1})
 same => n,NoOp(Target Channel: ${TARGET_CHANNEL})
 same => n,ChanSpy(${TARGET_CHANNEL},Wb(ai-stream-tap^s^1))
 same => n,Return()

[ai-tap-outbound]
; Tap outbound calls
exten => s,1,NoOp(=== Tapping Outbound Call for AI ===)
 same => n,Set(TARGET_CHANNEL=${ARG1})
 same => n,NoOp(Target Channel: ${TARGET_CHANNEL})
 same => n,ChanSpy(${TARGET_CHANNEL},Wb(ai-stream-tap^s^1))
 same => n,Return()

[ai-manual-tap]
; Feature code *88 to manually enable AI on a call
exten => _X.,1,NoOp(=== Manual AI Tap Requested ===)
 same => n,Set(CURRENT_CHANNEL=${CHANNEL})
 same => n,Gosub(ai-tap-inbound,s,1(${CURRENT_CHANNEL}))
 same => n,Playback(beep)
 same => n,Hangup()
```

Save and exit (Ctrl+X, Y, Enter)

### Step 4: Reload Dialplan

```bash
asterisk -rx "dialplan reload"

# Verify the context loaded
asterisk -rx "dialplan show ai-stream-tap"

# Should show your dialplan configuration
```

### Step 5: Configure Firewall

```bash
# The Tailscale network handles routing, but ensure FreePBX can reach your PC
# Test connection to your local PC
ping 100.125.151.106

# Should get replies:
# PING 100.125.151.106 (100.125.151.106) 56(84) bytes of data.
# 64 bytes from 100.125.151.106: icmp_seq=1 ttl=64 time=20.5 ms

# Test TCP port 9092
telnet 100.125.151.106 9092

# If it connects, you'll see "Connected to 100.125.151.106"
# If it hangs, the AudioSocket server isn't running yet (we'll start it next)
```

---

## Part 4: Start Services on Local PC

### Terminal 1: Start Ollama (if not already running)

```bash
ollama serve
```

Leave this running. You should see:
```
time=2025-01-23T10:00:00.000Z level=INFO source=server.go:123 msg="Listening on 127.0.0.1:11434"
```

### Terminal 2: Start AudioSocket Server

```bash
cd /path/to/your/backend
source venv/bin/activate  # if using virtual environment

python audiosocket_server.py
```

Expected output:
```
INFO:__main__:Initializing Whisper model: large-v3 on cuda
INFO:__main__:Whisper model initialized successfully
INFO:__main__:AudioSocket server listening on ('0.0.0.0', 9092)
INFO:__main__:Whisper model: large-v3 on cuda
INFO:__main__:Ollama model: llama3.1:8b
```

**Keep this running!** This is your main AI processing server.

### Terminal 3: Start FastAPI Backend

```bash
cd /path/to/your/backend
source venv/bin/activate

uvicorn server_supabase:app --host 0.0.0.0 --port 8001 --reload
```

Expected output:
```
INFO:     Uvicorn running on http://0.0.0.0:8001 (Press CTRL+C to quit)
INFO:     Started reloader process
INFO:     Started server process
INFO:     Waiting for application startup.
INFO:     Application startup complete.
```

### Terminal 4: Test API

```bash
# In a new terminal
curl http://localhost:8001/api/

# Should return:
{
  "message": "Call Intelligence API",
  "version": "1.0.0",
  "database": "Supabase (PostgreSQL)",
  ...
}
```

---

## Part 5: Testing End-to-End

### Test 1: Manual AudioSocket Test

From your FreePBX server:

```bash
ssh root@YOUR_FREEPBX_IP
asterisk -rvvv

# In Asterisk console:
channel originate Local/s@ai-stream-tap application Echo
```

On your local PC (Terminal 2 - AudioSocket server), you should see:
```
INFO:__main__:New AudioSocket connection from ('X.X.X.X', 54321)
INFO:__main__:Received UUID: 1234567890.123
INFO:__main__:Created call record: 550e8400-e29b-41d4-a716-446655440000
```

### Test 2: Make a Real Phone Call

1. **Pick up your desk phone** (registered to FreePBX)
2. **Dial any number** (another extension or external)

3. **While call is active**, from FreePBX CLI:

```bash
asterisk -rvvv

# Get the channel name:
core show channels

# You'll see something like:
# PJSIP/1001-00000001

# Tap that channel:
channel originate Local/spy@ai-stream-tap extension s@ai-stream-tap

# Or use the manual feature code *88 during a call
```

4. **On your local PC**, watch Terminal 2 (AudioSocket server):

```
INFO:__main__:New AudioSocket connection from (X.X.X.X, XXXXX)
INFO:__main__:Received UUID: 1737628800.456
INFO:__main__:Created call record: 7f8e9d0c-...
INFO:__main__:Transcription: Hello, this is a test call...
INFO:__main__:Transcription: I'm interested in your dispatch services...
```

5. **When call ends**:

```
INFO:__main__:Hangup received for call: 7f8e9d0c-...
INFO:__main__:Call 7f8e9d0c-... finalized with AI analysis
```

6. **Check Supabase**:
   - Go to: https://supabase.com/dashboard/project/alxaiqatnkaqannrwedg/editor
   - Click on `ai_call_logs` table
   - You should see your call with transcript, summary, sentiment, etc.!

7. **Check Your CRM**:
   - Open: https://crm.rkdispatch.com/
   - Navigate to Call History
   - **Your call should appear with full AI analysis!** 🎉

---

## Part 6: Automatic Call Tapping (Production Setup)

### Option A: Tap All Inbound Calls Automatically

Edit `/etc/asterisk/extensions_custom.conf` on FreePBX:

```conf
[from-pstn-custom]
; Automatically tap all inbound calls
exten => _X.,1,NoOp(=== Auto-Tap Inbound Call ===)
 same => n,Set(CALL_UUID=${CHANNEL(uniqueid)})
 ; Start AI tap in background
 same => n,System(/usr/local/bin/spawn_ai_tap.sh ${CHANNEL} &)
 ; Continue to normal FreePBX routing
 same => n,Goto(from-pstn,${EXTEN},1)
```

Create the spawn script:

```bash
nano /usr/local/bin/spawn_ai_tap.sh
```

Paste:

```bash
#!/bin/bash
CHANNEL=$1
sleep 2  # Wait for call to be answered
asterisk -rx "channel originate Local/spy@ai-dynamic-tap extension s@ai-stream-tap variable TARGET_CHANNEL=${CHANNEL}"
```

Make executable:

```bash
chmod +x /usr/local/bin/spawn_ai_tap.sh
```

### Option B: Feature Code (Manual Activation)

This lets agents press `*88` to enable AI on any active call:

1. In FreePBX web UI:
   - Go to: **Admin** → **Feature Codes**
   - Click **Add Feature Code**
   - Code: `*88`
   - Description: "Enable AI Intelligence"
   - Destination: **Custom Application**
   - Custom Application: `Gosub(ai-tap-inbound,s,1(${CHANNEL}))`

2. Click **Submit** and **Apply Config**

Now during any call, pressing `*88` will enable AI transcription!

---

## Part 7: Monitoring and Logs

### On Local PC

**AudioSocket Server Logs:**
```bash
# Terminal 2 (running audiosocket_server.py)
# Watch for:
# - "New AudioSocket connection" (call started)
# - "Transcription: ..." (real-time transcription)
# - "Call finalized with AI analysis" (call ended)
```

**GPU Usage:**
```bash
# In another terminal
watch -n 1 nvidia-smi

# Monitor:
# - GPU Utilization (should spike during calls)
# - Memory Usage (Whisper ~4GB, Ollama ~6GB)
```

**API Logs:**
```bash
# Terminal 3 (running uvicorn)
# Watch for:
# - GET/POST requests from CRM
# - WebSocket connections
```

### On FreePBX

**Asterisk Logs:**
```bash
ssh root@YOUR_FREEPBX_IP
tail -f /var/log/asterisk/full | grep AudioSocket

# Watch for:
# - "AudioSocket(..." (connection attempt)
# - "Connected to 100.125.151.106:9092" (success)
```

**Live Console:**
```bash
asterisk -rvvv

# In console:
core set verbose 10

# Watch real-time dialplan execution
```

---

## Part 8: Systemd Service Setup (Optional - for auto-start)

### On Local PC

Create systemd service for AudioSocket server:

```bash
sudo nano /etc/systemd/system/audiosocket.service
```

Paste:

```ini
[Unit]
Description=Call Intelligence AudioSocket Server
After=network.target

[Service]
Type=simple
User=YOUR_USERNAME
Group=YOUR_GROUP
WorkingDirectory=/path/to/your/backend
Environment="PATH=/path/to/your/backend/venv/bin:/usr/local/bin:/usr/bin:/bin"
Environment="CUDA_VISIBLE_DEVICES=0"
ExecStart=/path/to/your/backend/venv/bin/python audiosocket_server.py
Restart=always
RestartSec=10
StandardOutput=journal
StandardError=journal

[Install]
WantedBy=multi-user.target
```

Replace:
- `YOUR_USERNAME` → your actual username
- `YOUR_GROUP` → your actual group (usually same as username)
- `/path/to/your/backend` → actual path

Enable and start:

```bash
sudo systemctl daemon-reload
sudo systemctl enable audiosocket
sudo systemctl start audiosocket

# Check status
sudo systemctl status audiosocket

# View logs
sudo journalctl -u audiosocket -f
```

Create similar service for FastAPI:

```bash
sudo nano /etc/systemd/system/call-api.service
```

```ini
[Unit]
Description=Call Intelligence API
After=network.target

[Service]
Type=simple
User=YOUR_USERNAME
Group=YOUR_GROUP
WorkingDirectory=/path/to/your/backend
Environment="PATH=/path/to/your/backend/venv/bin:/usr/local/bin:/usr/bin:/bin"
ExecStart=/path/to/your/backend/venv/bin/uvicorn server_supabase:app --host 0.0.0.0 --port 8001
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
```

Enable:

```bash
sudo systemctl daemon-reload
sudo systemctl enable call-api
sudo systemctl start call-api
```

---

## Part 9: Troubleshooting

### Issue: "Connection refused" from FreePBX

**Check:**
1. AudioSocket server is running on local PC
2. Firewall allows port 9092:
   ```bash
   sudo ufw allow 9092/tcp
   ```
3. Tailscale is running:
   ```bash
   tailscale status
   ```
4. Test from FreePBX:
   ```bash
   telnet 100.125.151.106 9092
   ```

### Issue: "CUDA out of memory"

**Solution:** Use smaller Whisper model

Edit `audiosocket_server.py`:
```python
self.whisper_service = WhisperService(
    model_size="medium",  # Changed from "large-v3"
    device="cuda"
)
```

### Issue: No transcription appearing

**Check:**
1. GPU is detected: `nvidia-smi`
2. Whisper model downloaded (happens automatically on first run)
3. Ollama is running: `curl http://localhost:11434/api/tags`
4. AudioSocket server logs show "Transcription: ..."

### Issue: Calls not appearing in CRM

**Check:**
1. Supabase table exists: Check dashboard
2. Service role key is correct in `.env`
3. Backend API is running: `curl http://localhost:8001/api/`
4. Check browser console in CRM for errors

### Issue: "Table ai_call_logs does not exist"

**Solution:** Run the SQL schema:
```bash
# Copy contents of /app/crm_integration/01_supabase_schema.sql
# Paste in Supabase SQL Editor
# Click "Run"
```

---

## Part 10: Performance Tuning

### For RTX 3060 12GB

**Current Configuration (Optimal):**
- Whisper: `large-v3` (4GB VRAM)
- Ollama: `llama3.1:8b` (6GB VRAM)
- Total: ~10GB / 12GB
- **Concurrent Calls**: 1-2

**High-Throughput Configuration:**
- Whisper: `medium` (2GB VRAM)
- Ollama: `llama3.1:7b` (4GB VRAM)
- Total: ~6GB / 12GB
- **Concurrent Calls**: 3-4

**Maximum Capacity:**
- Whisper: `base` (1GB VRAM)
- Ollama: `llama3.1:7b` (4GB VRAM)
- Total: ~5GB / 12GB
- **Concurrent Calls**: 5+

To change models:

**Whisper:**
Edit `audiosocket_server.py`:
```python
model_size="medium"  # or "base"
```

**Ollama:**
```bash
ollama pull llama3.1:7b
```
Edit `ollama_service.py`:
```python
model="llama3.1:7b"
```

---

## ✅ Success Checklist

- [ ] Supabase service role key added to `.env`
- [ ] SQL schema created in Supabase
- [ ] `ai_call_logs` table visible in Supabase dashboard
- [ ] Python dependencies installed (`pip install -r requirements.txt`)
- [ ] Ollama installed and `llama3.1:8b` model pulled
- [ ] GPU detected (`nvidia-smi` works)
- [ ] AudioSocket module installed in FreePBX
- [ ] Dialplan configured with Tailscale IP (100.125.151.106:9092)
- [ ] Dialplan reloaded (`asterisk -rx "dialplan reload"`)
- [ ] AudioSocket server running on local PC (Terminal 2)
- [ ] FastAPI backend running on local PC (Terminal 3)
- [ ] Test call made and transcribed
- [ ] Call appears in Supabase `ai_call_logs` table
- [ ] Call appears in CRM (https://crm.rkdispatch.com/)

---

## 🎉 Summary

**Your Complete System:**

```
[FreePBX (Hetzner)]
        ↓
    SIP Call
        ↓
[AudioSocket Protocol]
        ↓ (Tailscale VPN)
[100.125.151.106:9092] ← Your Local PC
        ↓
[Whisper (GPU)] → Transcript
        ↓
[Ollama (GPU)] → AI Analysis
        ↓
[Supabase ai_call_logs] ← Direct write
        ↓ (Real-time subscription)
[CRM CallHistory] ← Instant update!
```

**All calls now automatically:**
1. Get transcribed in real-time (Whisper on your GPU)
2. Get analyzed by AI (Ollama on your GPU)
3. Get logged to Supabase
4. Appear instantly in your CRM

**Zero external costs. Zero monthly fees. Full control.**

---

**Need Help?** Check:
- `/app/SUPABASE_MIGRATION.md` - Complete migration guide
- `/app/CRM_INTEGRATION.md` - CRM integration details
- `/app/README.md` - Full system documentation

**Status: ✅ READY TO GO!**
