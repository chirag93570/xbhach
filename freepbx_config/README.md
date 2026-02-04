# FreePBX Configuration for Call Intelligence

This directory contains the necessary configuration files to integrate FreePBX with the Call Intelligence system.

## Files

### `extensions_custom.conf`
The main dialplan configuration that defines how Asterisk routes audio to the AudioSocket server.

**Key Contexts:**
- `[ai-stream-tap]` - Receives audio streams and forwards to AudioSocket
- `[ai-tap-inbound]` - Macro to tap inbound calls
- `[ai-tap-outbound]` - Macro to tap outbound calls
- `[ai-dynamic-tap]` - AMI/ARI triggered tapping (recommended for production)

### `setup_instructions.txt`
Comprehensive step-by-step guide for:
1. Installing AudioSocket module
2. Configuring dialplan
3. Setting up VPN tunnels (Tailscale/WireGuard)
4. Firewall rules
5. Testing
6. Production deployment strategies
7. Troubleshooting

## Quick Start

1. **Install AudioSocket** on your FreePBX server
2. **Copy** `extensions_custom.conf` to `/etc/asterisk/`
3. **Edit** the file to replace `YOUR_PC_IP` with your actual PC's VPN IP
4. **Setup** Tailscale or WireGuard tunnel between FreePBX and your PC
5. **Start** the AudioSocket server on your PC: `python /app/backend/audiosocket_server.py`
6. **Test** by making a call

## Architecture

```
[Desk Phone] 
     |
     | SIP/RTP
     v
[FreePBX/Asterisk]
     |
     | ChanSpy (fork audio)
     v
[AudioSocket Context]
     |
     | TCP (AudioSocket protocol)
     | (over VPN tunnel)
     v
[Your PC:9092]
     |
     v
[Python AudioSocket Server]
     |
     +---> [Whisper (GPU)] ---> Transcription
     |
     +---> [Ollama (GPU)] ---> AI Analysis
     |
     v
[MongoDB] <---> [FastAPI] <---> [React Dashboard]
```

## Network Requirements

- **FreePBX Server** (Hetzner): Public IP for SIP, VPN IP for AudioSocket
- **Your PC** (Local): VPN IP accessible from FreePBX
- **VPN Tunnel**: Tailscale (recommended) or WireGuard
- **Firewall**: Port 9092/TCP must be open on your PC

## Important Notes

⚠️ **Security**: Never expose port 9092 directly to the internet. Always use a VPN tunnel.

⚠️ **GPU**: The AudioSocket server must run on the machine with the RTX 3060 GPU.

⚠️ **VRAM**: Monitor GPU memory usage. RTX 3060 12GB can handle:
- 1-2 concurrent calls with large-v3 + llama3.1:8b
- 3-4 concurrent calls with medium + llama3.1:7b

## Testing

After setup, test with:

```bash
# On your PC
cd /app/backend
python audiosocket_server.py

# On FreePBX (via SSH)
asterisk -rvvv
core set verbose 10

# Make a test call from your desk phone
# You should see in Asterisk CLI:
#   -- Executing [s@ai-stream-tap:1] AudioSocket(...)
#   -- AudioSocket connected to YOUR_PC_IP:9092

# On your PC logs:
#   New AudioSocket connection from ('192.168.1.50', 54321)
#   Received UUID: 1234567890.123
#   Initializing Whisper model: large-v3 on cuda
#   Transcription: Hello, this is a test call...
```

## See Also

- [AudioSocket Protocol Spec](https://github.com/CyCoreSystems/audiosocket)
- [Asterisk ChanSpy Documentation](https://docs.asterisk.org/Asterisk_18_Documentation/API_Documentation/Dialplan_Applications/ChanSpy/)
- [FreePBX Custom Extensions](https://wiki.freepbx.org/display/FPG/Custom+Extensions)
