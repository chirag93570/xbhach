# Call Intelligence System

<div align="center">
  <img src="https://img.shields.io/badge/Python-3.10+-blue.svg" alt="Python">
  <img src="https://img.shields.io/badge/React-19.0+-61DAFB.svg" alt="React">
  <img src="https://img.shields.io/badge/FastAPI-0.110+-009688.svg" alt="FastAPI">
  <img src="https://img.shields.io/badge/License-MIT-green.svg" alt="License">
</div>

## 🌟 Overview

A high-performance, AI-powered Call Intelligence system that provides **real-time transcription** and **AI analysis** of phone calls. Built specifically for self-hosted infrastructure with GPU acceleration.

### Key Features

- 🎯 **Real-Time Transcription**: Whisper Large-v3 on GPU (RTX 3060 12GB)
- 🧠 **AI Analysis**: Llama 3.1 8B via Ollama (sentiment, intent, action items)
- 📞 **FreePBX Integration**: AudioSocket protocol for audio streaming
- ⚡ **Live Dashboard**: React + WebSockets for real-time updates
- 🔒 **Self-Hosted**: Zero dependency on external paid services
- 📊 **Analytics**: Call history, search, and insights

## 🏛️ Architecture

```
[Desk Phone] → [FreePBX] → [AudioSocket/TCP] → [Python Server:9092]
                                                    │
                                        +-----------+-----------+
                                        │           │           │
                                   [Whisper]   [Ollama]   [MongoDB]
                                     (GPU)       (GPU)
                                        │
                                        v
                              [FastAPI + WebSocket]
                                        │
                                        v
                                [React Dashboard]
```

## 💻 System Requirements

### Hardware
- **GPU**: NVIDIA RTX 3060 12GB (or equivalent)
- **RAM**: 16GB minimum, 32GB recommended
- **Storage**: 50GB+ for models
- **CPU**: 4+ cores

### Software
- **Python**: 3.10+
- **Node.js**: 18+
- **CUDA**: 11.8+ (for GPU acceleration)
- **MongoDB**: 5.0+
- **FreePBX**: 16+ with Asterisk 18+

## 🚀 Quick Start

### 1. Install Dependencies

```bash
# Backend
cd /app/backend
pip install -r requirements.txt

# Frontend
cd /app/frontend
yarn install
```

### 2. Install AI Models

```bash
# Install Ollama
curl -fsSL https://ollama.com/install.sh | sh

# Pull Llama 3.1 8B model
ollama pull llama3.1:8b

# Start Ollama service
ollama serve

# Whisper model will auto-download on first run
```

### 3. Setup MongoDB

```bash
# Install MongoDB
sudo apt install mongodb

# Start MongoDB
sudo systemctl start mongodb
sudo systemctl enable mongodb

# Create database (optional)
mongosh
> use call_intelligence
> exit
```

### 4. Configure FreePBX

See detailed instructions in `/app/freepbx_config/setup_instructions.txt`

**Quick steps:**
1. Install AudioSocket module in Asterisk
2. Copy `extensions_custom.conf` to `/etc/asterisk/`
3. Edit file to add your PC's VPN IP
4. Reload dialplan: `asterisk -rx "dialplan reload"`

### 5. Setup VPN Tunnel

**Option A: Tailscale (Recommended)**
```bash
# On both FreePBX server and your PC:
curl -fsSL https://tailscale.com/install.sh | sh
tailscale up

# Get your PC's IP:
tailscale ip -4
# Use this IP in FreePBX configuration
```

**Option B: WireGuard**
See documentation at https://www.wireguard.com/quickstart/

## 🎮 Running the System

### Start All Services

```bash
# Terminal 1: Start Ollama (if not running as service)
ollama serve

# Terminal 2: Start AudioSocket Server
cd /app/backend
python audiosocket_server.py

# Terminal 3: Start FastAPI Backend
cd /app/backend
sudo supervisorctl restart backend
# Or manually: uvicorn server:app --host 0.0.0.0 --port 8001 --reload

# Terminal 4: Start React Frontend
cd /app/frontend
sudo supervisorctl restart frontend
# Or manually: yarn start
```

### Verify System Status

```bash
# Check GPU
nvidia-smi

# Check Ollama
curl http://localhost:11434/api/tags

# Check Backend API
curl http://localhost:8001/api/

# Check Frontend
# Open browser: http://localhost:3000
```

## 📝 Configuration

### Backend (.env)
```bash
cp /app/backend/.env.example /app/backend/.env
```

Edit `/app/backend/.env`:
```env
MONGO_URL=mongodb://localhost:27017
DB_NAME=call_intelligence
CORS_ORIGINS=*
```

### Frontend (.env)
```bash
cp /app/frontend/.env.example /app/frontend/.env
```

Edit `/app/frontend/.env`:
```env
REACT_APP_BACKEND_URL=https://your-domain.com
WDS_SOCKET_PORT=443
ENABLE_HEALTH_CHECK=false
```

### AudioSocket Server

Edit `/app/backend/audiosocket_server.py`:
- Change `host` and `port` if needed (default: 0.0.0.0:9092)
- Adjust Whisper model size based on GPU capacity:
  - `large-v3`: Best accuracy, 4GB VRAM
  - `medium`: Good accuracy, 2GB VRAM
  - `base`: Fast, 1GB VRAM

## 🧪 Testing

### Test 1: Backend API
```bash
curl http://localhost:8001/api/
# Expected: {"message": "Call Intelligence API", ...}
```

### Test 2: AudioSocket Server
```bash
# On FreePBX:
asterisk -rvvv
core set verbose 10

# Make a test call from your desk phone
# Check logs on your PC for:
#   "New AudioSocket connection from ..."
#   "Received UUID: ..."
#   "Transcription: ..."
```

### Test 3: End-to-End
1. Open dashboard: http://localhost:3000
2. Make a phone call
3. Watch live transcription appear in real-time
4. See AI analysis after call ends

## 📁 Project Structure

```
/app/
├── backend/
│   ├── server.py                 # FastAPI main app
│   ├── audiosocket_server.py     # AudioSocket TCP server
│   ├── whisper_service.py        # Whisper STT integration
│   ├── ollama_service.py         # Ollama AI integration
│   ├── websocket_manager.py      # WebSocket connections
│   ├── models.py                 # Pydantic models
│   └── requirements.txt          # Python dependencies
│
├── frontend/
│   ├── src/
│   │   ├── App.js                # Main React app
│   │   └── components/
│   │       ├── CallDashboard.js  # Live calls view
│   │       ├── LiveCall.js       # Real-time call card
│   │       ├── CallHistory.js    # Past calls
│   │       ├── CallDetail.js     # Call details page
│   │       ├── Analytics.js      # Analytics dashboard
│   │       └── Navigation.js     # Top nav bar
│   └── package.json
│
├── freepbx_config/
│   ├── extensions_custom.conf    # FreePBX dialplan
│   ├── setup_instructions.txt    # Detailed FreePBX setup
│   └── README.md                 # FreePBX documentation
│
└── README.md (this file)
```

## 🔧 Troubleshooting

### Issue: "CUDA out of memory"
**Solution**: Use smaller Whisper model
```python
# In audiosocket_server.py
self.whisper_service = WhisperService(
    model_size="medium",  # Changed from "large-v3"
    device="cuda"
)
```

### Issue: "Ollama connection refused"
**Solution**: Start Ollama service
```bash
ollama serve
# Or check if running:
curl http://localhost:11434/api/tags
```

### Issue: "AudioSocket connection timeout"
**Solution**: Check VPN tunnel and firewall
```bash
# Verify VPN is up
tailscale status

# Test connection
telnet YOUR_PC_IP 9092

# Check firewall
sudo ufw allow 9092/tcp
```

### Issue: "No transcription appearing"
**Solution**: Check logs
```bash
# AudioSocket server logs
cd /app/backend
python audiosocket_server.py 2>&1 | tee audiosocket.log

# FreePBX Asterisk logs
tail -f /var/log/asterisk/full | grep AudioSocket
```

## 📊 Performance Tuning

### For RTX 3060 12GB:

**Optimal Configuration:**
- Whisper: `large-v3` (4GB VRAM)
- Ollama: `llama3.1:8b` quantized to Q4 (5-6GB VRAM)
- **Concurrent calls**: 1-2 calls

**High-Throughput Configuration:**
- Whisper: `medium` (2GB VRAM)
- Ollama: `llama3.1:7b` (4GB VRAM)
- **Concurrent calls**: 3-4 calls

**Maximum Capacity:**
- Whisper: `base` (1GB VRAM)
- Ollama: `llama3.1:7b` (4GB VRAM)
- **Concurrent calls**: 5+ calls

### Monitoring GPU Usage

```bash
# Watch GPU in real-time
watch -n 1 nvidia-smi

# Log GPU usage
nvidia-smi --query-gpu=timestamp,utilization.gpu,utilization.memory,memory.used,memory.total --format=csv -l 1 > gpu_usage.log
```

## 🔒 Security Considerations

1. **VPN Tunnel**: Always use Tailscale/WireGuard, never expose port 9092 publicly
2. **Firewall**: Restrict AudioSocket to VPN interface only
3. **MongoDB**: Enable authentication in production
4. **API Keys**: Store in .env files, never commit to git
5. **HTTPS**: Use SSL certificates for production deployment

## 📚 API Documentation

### REST API Endpoints

Base URL: `http://localhost:8001/api`

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/` | GET | API info |
| `/calls` | GET | List calls |
| `/calls` | POST | Create call |
| `/calls/{id}` | GET | Get call details |
| `/calls/{id}/transcript` | GET | Get transcript |
| `/calls/{id}/segments` | GET | Get transcript segments |
| `/search/calls?query=...` | GET | Search calls |
| `/analytics/summary` | GET | Analytics summary |

### WebSocket API

URL: `ws://localhost:8001/ws`

**Subscribe to call:**
```json
{
  "action": "subscribe",
  "call_id": "123"
}
```

**Events received:**
- `transcript_segment`: New transcription
- `ai_analysis`: AI analysis complete
- `realtime_suggestion`: Real-time coaching
- `call_status`: Call status change

## 🤝 Contributing

Contributions are welcome! Areas for improvement:

- [ ] Speaker diarization (stereo channel separation)
- [ ] Integration with CRM systems
- [ ] Call recording storage (S3/MinIO)
- [ ] Advanced analytics dashboards
- [ ] Multi-language support
- [ ] Mobile app

## 📜 License

MIT License - see LICENSE file

## 🚀 What's Next?

1. **Speaker Diarization**: Implement stereo separation for accurate speaker identification
2. **Call Recording**: Integrate with S3 for audio storage
3. **Advanced Search**: Add Meilisearch for semantic search
4. **Real-time Coaching**: Expand AI suggestions for sales calls
5. **Quality Assurance**: Automated QA scoring and feedback

## 💬 Support

For issues and questions:
- GitHub Issues: [Create an issue]
- Documentation: `/app/freepbx_config/setup_instructions.txt`
- Community: [Your forum/Discord]

---

Built with ❤️ using Python, React, Whisper, and Llama 3.1
