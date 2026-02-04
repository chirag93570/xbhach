#!/bin/bash

# Call Intelligence System - Setup Script
# This script sets up the complete Call Intelligence system on your local PC

set -e  # Exit on error

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

echo -e "${GREEN}"
echo "============================================"
echo "  Call Intelligence System Setup"
echo "============================================"
echo -e "${NC}"

# Check if running as root
if [ "$EUID" -eq 0 ]; then
  echo -e "${RED}Please do not run this script as root${NC}"
  exit 1
fi

# Function to check if a command exists
command_exists() {
    command -v "$1" >/dev/null 2>&1
}

# Check system requirements
echo -e "${YELLOW}Checking system requirements...${NC}"

# Check Python
if ! command_exists python3; then
    echo -e "${RED}Python 3 is not installed${NC}"
    exit 1
fi

PYTHON_VERSION=$(python3 --version | cut -d' ' -f2 | cut -d'.' -f1-2)
echo -e "${GREEN}✓ Python $PYTHON_VERSION found${NC}"

# Check Node.js
if ! command_exists node; then
    echo -e "${RED}Node.js is not installed${NC}"
    exit 1
fi

NODE_VERSION=$(node --version)
echo -e "${GREEN}✓ Node.js $NODE_VERSION found${NC}"

# Check NVIDIA GPU
if ! command_exists nvidia-smi; then
    echo -e "${YELLOW}⚠ nvidia-smi not found. GPU acceleration may not work${NC}"
else
    GPU_NAME=$(nvidia-smi --query-gpu=name --format=csv,noheader | head -1)
    GPU_MEMORY=$(nvidia-smi --query-gpu=memory.total --format=csv,noheader,nounits | head -1)
    echo -e "${GREEN}✓ GPU: $GPU_NAME ($GPU_MEMORY MB)${NC}"
fi

# Check MongoDB
if ! command_exists mongod; then
    echo -e "${YELLOW}⚠ MongoDB not found. Installing...${NC}"
    sudo apt update
    sudo apt install -y mongodb
    sudo systemctl start mongodb
    sudo systemctl enable mongodb
else
    echo -e "${GREEN}✓ MongoDB found${NC}"
fi

echo ""
echo -e "${YELLOW}Installing Python dependencies...${NC}"
cd /app/backend

# Create virtual environment if it doesn't exist
if [ ! -d "venv" ]; then
    python3 -m venv venv
fi

source venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt

echo -e "${GREEN}✓ Python dependencies installed${NC}"

echo ""
echo -e "${YELLOW}Installing Node.js dependencies...${NC}"
cd /app/frontend

if ! command_exists yarn; then
    npm install -g yarn
fi

yarn install

echo -e "${GREEN}✓ Node.js dependencies installed${NC}"

echo ""
echo -e "${YELLOW}Installing Ollama...${NC}"

if ! command_exists ollama; then
    curl -fsSL https://ollama.com/install.sh | sh
    echo -e "${GREEN}✓ Ollama installed${NC}"
else
    echo -e "${GREEN}✓ Ollama already installed${NC}"
fi

# Start Ollama service
if ! pgrep -x "ollama" > /dev/null; then
    echo -e "${YELLOW}Starting Ollama service...${NC}"
    ollama serve &
    sleep 5
fi

# Pull Llama model
echo -e "${YELLOW}Pulling Llama 3.1 8B model (this may take a while)...${NC}"
ollama pull llama3.1:8b

echo -e "${GREEN}✓ Ollama configured${NC}"

echo ""
echo -e "${YELLOW}Setting up MongoDB database...${NC}"

mongosh call_intelligence --eval 'db.createCollection("calls")' 2>/dev/null || true
mongosh call_intelligence --eval 'db.createCollection("transcripts")' 2>/dev/null || true
mongosh call_intelligence --eval 'db.createCollection("transcript_segments")' 2>/dev/null || true

echo -e "${GREEN}✓ MongoDB database created${NC}"

echo ""
echo -e "${YELLOW}Configuring firewall...${NC}"

if command_exists ufw; then
    sudo ufw allow 9092/tcp comment 'AudioSocket'
    echo -e "${GREEN}✓ Firewall rule added (port 9092)${NC}"
fi

echo ""
echo -e "${GREEN}"
echo "============================================"
echo "  Setup Complete!"
echo "============================================"
echo -e "${NC}"

echo ""
echo "Next steps:"
echo ""
echo "1. Install Tailscale for VPN:"
echo "   curl -fsSL https://tailscale.com/install.sh | sh"
echo "   tailscale up"
echo "   tailscale ip -4  # Note this IP"
echo ""
echo "2. Configure FreePBX:"
echo "   See: /app/freepbx_config/setup_instructions.txt"
echo ""
echo "3. Start the system:"
echo "   Terminal 1: ollama serve"
echo "   Terminal 2: cd /app/backend && python audiosocket_server.py"
echo "   Terminal 3: cd /app/backend && uvicorn server:app --host 0.0.0.0 --port 8001"
echo "   Terminal 4: cd /app/frontend && yarn start"
echo ""
echo "4. Open dashboard:"
echo "   http://localhost:3000"
echo ""

echo -e "${YELLOW}For detailed instructions, see: /app/README.md${NC}"
