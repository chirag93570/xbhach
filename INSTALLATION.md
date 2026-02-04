# Call Intelligence System - Installation Guide

## 📋 Prerequisites

Before you begin, ensure you have:

### Hardware
- ✅ **PC with NVIDIA RTX 3060 12GB GPU** (or equivalent)
- ✅ **16GB RAM minimum** (32GB recommended)
- ✅ **50GB+ free disk space**
- ✅ **Stable internet connection** (for model downloads)

### Software
- ✅ **Linux OS** (Ubuntu 20.04/22.04 recommended)
- ✅ **NVIDIA Drivers** (525+ with CUDA 11.8+)
- ✅ **FreePBX server** on Hetzner (or any VPS)
- ✅ **Desk phone** registered to FreePBX

### Network
- ✅ **VPN capability** (Tailscale or WireGuard)
- ✅ **Access to both FreePBX server and local PC**

---

## 🚀 Part 1: Local PC Setup (Where GPU is located)

### Step 1: Install System Dependencies

```bash
# Update system
sudo apt update && sudo apt upgrade -y

# Install build essentials
sudo apt install -y build-essential python3 python3-pip python3-venv nodejs npm git curl wget

# Install MongoDB
sudo apt install -y mongodb
sudo systemctl start mongodb
sudo systemctl enable mongodb

# Verify MongoDB
mongosh --eval "db.version()"
```

### Step 2: Verify GPU and CUDA

```bash
# Check NVIDIA driver
nvidia-smi

# Expected output: GPU info with driver version 525+
# If not installed, visit: https://docs.nvidia.com/cuda/cuda-installation-guide-linux/

# Check CUDA version
nvcc --version

# Should show CUDA 11.8 or higher
```

### Step 3: Clone or Setup Project

```bash
# If you have the project already in /app
cd /app

# Make setup script executable
chmod +x /app/scripts/setup.sh

# Run automated setup (recommended)
./scripts/setup.sh
```

**OR Manual Setup:**

```bash
cd /app

# Backend setup
cd backend
python3 -m venv venv
source venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt

# Frontend setup
cd ../frontend
npm install -g yarn
yarn install

cd ..
```

### Step 4: Install Ollama

```bash
# Install Ollama
curl -fsSL https://ollama.com/install.sh | sh

# Start Ollama service
ollama serve &

# Wait a few seconds for it to start
sleep 5

# Pull Llama 3.1 8B model (this will take 5-10 minutes)
ollama pull llama3.1:8b

# Verify
ollama list
```

You should see `llama3.1:8b` in the list.

### Step 5: Configure Environment

```bash
cd /app/backend

# Edit .env file if needed
nano .env
```

Ensure these settings:
```env
MONGO_URL=mongodb://localhost:27017
DB_NAME=call_intelligence
CORS_ORIGINS=*
```

### Step 6: Test Components

**Test 1: Whisper (will download model on first run)**

```bash
cd /app/backend
source venv/bin/activate
python3 << EOF
from whisper_service import WhisperService
import asyncio

async def test():
    ws = WhisperService(model_size="base", device="cuda")
    await ws.initialize()
    print("✓ Whisper initialized successfully")

asyncio.run(test())
EOF
```

**Test 2: Ollama**

```bash
curl http://localhost:11434/api/generate -d '{
  "model": "llama3.1:8b",
  "prompt": "Say hello in one word",
  "stream": false
}'
```

**Test 3: FastAPI Backend**

```bash
cd /app/backend
source venv/bin/activate
uvicorn server:app --host 0.0.0.0 --port 8001 &

# Test
curl http://localhost:8001/api/

# Should return: {"message": "Call Intelligence API", ...}

# Stop test server
pkill -f uvicorn
```

---

## 🌐 Part 2: Network Setup (VPN Tunnel)

### Option A: Tailscale (Recommended - Easiest)

**On your Local PC:**

```bash
# Install Tailscale
curl -fsSL https://tailscale.com/install.sh | sh

# Start and authenticate
sudo tailscale up

# Get your Tailscale IP
tailscale ip -4
```

**Example output:** `100.64.1.5`

**On your FreePBX Server (Hetzner):**

```bash
# SSH into FreePBX
ssh root@YOUR_FREEPBX_IP

# Install Tailscale
curl -fsSL https://tailscale.com/install.sh | sh

# Start and authenticate
tailscale up

# Get FreePBX Tailscale IP
tailscale ip -4
```

**Example output:** `100.64.1.2`

**Test Connection:**

```bash
# From FreePBX, ping your PC
ping 100.64.1.5

# From your PC, ping FreePBX
ping 100.64.1.2
```

### Option B: WireGuard (Advanced Users)

Follow WireGuard setup guide: https://www.wireguard.com/quickstart/

Assign static IPs:
- FreePBX: `10.0.0.1`
- Your PC: `10.0.0.100`

---

## 📞 Part 3: FreePBX Configuration

### Step 1: Install AudioSocket Module

SSH into your FreePBX server:

```bash
ssh root@YOUR_FREEPBX_IP

# Check if AudioSocket exists
asterisk -rx "core show application AudioSocket"

# If not found, compile from source:
cd /usr/src
git clone https://github.com/CyCoreSystems/audiosocket
cd audiosocket/asterisk
make
make install

# Restart Asterisk
fwconsole restart

# Verify
asterisk -rx "core show application AudioSocket"
```

### Step 2: Configure Dialplan

```bash
# Copy the provided configuration
# From your PC, scp the file:
scp /app/freepbx_config/extensions_custom.conf root@YOUR_FREEPBX_IP:/tmp/

# On FreePBX server:
ssh root@YOUR_FREEPBX_IP

# Edit the configuration
nano /tmp/extensions_custom.conf

# Find this line:
#   same => n,AudioSocket(${CALL_UUID},YOUR_PC_IP:9092)
#
# Replace YOUR_PC_IP with your Tailscale IP (e.g., 100.64.1.5:9092)

# Copy to asterisk config directory
cp /tmp/extensions_custom.conf /etc/asterisk/

# Reload dialplan
asterisk -rx "dialplan reload"

# Verify it loaded
asterisk -rx "dialplan show ai-stream-tap"
```

### Step 3: Configure Firewall

```bash
# On FreePBX (allow outbound to your PC)
firewall-cmd --permanent --add-rich-rule='rule family="ipv4" destination address="100.64.1.5" port port="9092" protocol="tcp" accept'
firewall-cmd --reload

# On your PC (allow inbound on port 9092)
sudo ufw allow 9092/tcp comment 'AudioSocket'
sudo ufw reload
```

---

## 🎬 Part 4: Start the System

### Start Services (In Separate Terminals)

**Terminal 1: Ollama**

```bash
ollama serve
```

**Terminal 2: AudioSocket Server**

```bash
cd /app/backend
source venv/bin/activate
python audiosocket_server.py
```

You should see:
```
AudioSocket server listening on ('0.0.0.0', 9092)
Whisper model: large-v3 on cuda
Ollama model: llama3.1:8b
```

**Terminal 3: FastAPI Backend**

```bash
cd /app/backend
source venv/bin/activate
uvicorn server:app --host 0.0.0.0 --port 8001 --reload
```

**Terminal 4: React Frontend**

```bash
cd /app/frontend
yarn start
```

Browser should open automatically at: http://localhost:3000

---

## ✅ Part 5: Testing End-to-End

### Test 1: Make a Test Call

1. **Pick up your desk phone** registered to FreePBX
2. **Dial any number** (e.g., another extension or external number)

### Test 2: Trigger AI Tap

From FreePBX CLI:

```bash
ssh root@YOUR_FREEPBX_IP
asterisk -rvvv

# While call is active, get the channel name:
core show channels

# Example output: PJSIP/1001-00000001

# Tap that channel:
channel originate Local/spy@ai-dynamic-tap extension s@ai-stream-tap
```

### Test 3: Watch the Magic

**On AudioSocket Server Terminal:**
```
New AudioSocket connection from ('100.64.1.2', 54321)
Received UUID: 1234567890.123
Created call record: 507f1f77bcf86cd799439011
Transcription: Hello, this is a test call
```

**On React Dashboard (http://localhost:3000):**
- You should see the call appear in "Live Calls"
- Watch real-time transcription appear
- See AI suggestions pop up
- After call ends, view full AI analysis

### Test 4: Verify in Dashboard

1. Go to **History** tab
2. Find your test call
3. Click to view details
4. Check:
   - ✅ Full transcript
   - ✅ AI summary
   - ✅ Sentiment score
   - ✅ Customer intent
   - ✅ Action items

---

## 🔄 Part 6: Production Setup (Optional)

### Create Systemd Services

```bash
# Copy service files
sudo cp /app/scripts/ollama.service /etc/systemd/system/
sudo cp /app/scripts/audiosocket.service /etc/systemd/system/

# Edit to replace YOUR_USER with your actual username
sudo nano /etc/systemd/system/ollama.service
sudo nano /etc/systemd/system/audiosocket.service

# Enable and start services
sudo systemctl daemon-reload
sudo systemctl enable ollama audiosocket
sudo systemctl start ollama audiosocket

# Check status
sudo systemctl status ollama
sudo systemctl status audiosocket
```

### Setup Automatic Call Tapping

Edit FreePBX to automatically tap certain calls:

```bash
ssh root@YOUR_FREEPBX_IP
nano /etc/asterisk/extensions_custom.conf
```

Add at the bottom:

```conf
[from-internal-custom]
; Auto-tap all outbound calls to sales queue
exten => _9XXXXXXXXXX,1,NoOp(Outbound call - Auto AI Tap)
 same => n,AGI(auto_tap_ai.sh,${CHANNEL})
 same => n,Dial(${EXTEN})
```

---

## 📊 Part 7: Monitoring

### Monitor GPU Usage

```bash
# Real-time monitoring
watch -n 1 nvidia-smi

# Log to file
nvidia-smi --query-gpu=timestamp,utilization.gpu,memory.used,memory.total --format=csv -l 1 > /var/log/gpu_usage.log
```

### Monitor AudioSocket Logs

```bash
# If running as service:
sudo journalctl -u audiosocket -f

# If running manually:
tail -f /app/backend/audiosocket.log
```

### Monitor Call Volume

```bash
# Check active calls
curl http://localhost:8001/api/calls?status=active | python3 -m json.tool

# Get analytics
curl http://localhost:8001/api/analytics/summary | python3 -m json.tool
```

---

## 🛠️ Troubleshooting

### Issue: "CUDA out of memory"

**Solution:** Use smaller models

```python
# Edit /app/backend/audiosocket_server.py
# Change line:
self.whisper_service = WhisperService(
    model_size="medium",  # Changed from "large-v3"
    device="cuda"
)
```

### Issue: "Connection timeout to AudioSocket"

**Check list:**
1. VPN tunnel is up: `tailscale status`
2. AudioSocket server is running: `ps aux | grep audiosocket`
3. Firewall allows port 9092: `sudo ufw status | grep 9092`
4. Test connection: `telnet 100.64.1.5 9092` (from FreePBX)

### Issue: "No transcription appearing"

**Check:**
1. Audio is being received: Check AudioSocket logs
2. Whisper model is loaded: Should see "Initializing Whisper model..." in logs
3. GPU is working: `nvidia-smi` should show GPU activity

### Issue: "Ollama not responding"

```bash
# Check if Ollama is running
ps aux | grep ollama

# Restart Ollama
pkill ollama
ollama serve &

# Test
curl http://localhost:11434/api/tags
```

---

## 🎉 Success Checklist

- [ ] Ollama running and model pulled
- [ ] AudioSocket server listening on port 9092
- [ ] FastAPI backend running on port 8001
- [ ] React frontend accessible at http://localhost:3000
- [ ] VPN tunnel established between FreePBX and PC
- [ ] FreePBX AudioSocket module installed
- [ ] Dialplan configured and loaded
- [ ] Test call successfully transcribed
- [ ] AI analysis appearing in dashboard

---

## 📚 Additional Resources

- **Full Documentation**: `/app/README.md`
- **FreePBX Setup**: `/app/freepbx_config/setup_instructions.txt`
- **Architecture Details**: See architectural document provided
- **API Documentation**: http://localhost:8001/docs (when backend is running)

---

## 🆘 Getting Help

If you encounter issues not covered here:

1. Check logs in `/var/log/supervisor/` for backend/frontend
2. Check AudioSocket logs (journalctl or console output)
3. Review FreePBX Asterisk logs: `/var/log/asterisk/full`
4. GPU issues: `nvidia-smi` for diagnostics

**Common Issues Document**: `/app/TROUBLESHOOTING.md` (if available)

---

**Congratulations! Your Call Intelligence System is now operational!** 🚀

Make a test call and watch AI-powered transcription in real-time.
