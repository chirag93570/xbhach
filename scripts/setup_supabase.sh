#!/bin/bash

# Supabase Migration Setup Script
# Run this after updating .env with your Supabase keys

set -e

echo "================================================"
echo "  Call Intelligence → Supabase Migration"
echo "================================================"
echo ""

# Colors
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m' # No Color

# Check if .env exists
if [ ! -f "/app/backend/.env" ]; then
    echo -e "${RED}❌ Error: /app/backend/.env not found${NC}"
    echo "Please create it with your Supabase credentials"
    exit 1
fi

# Check if SUPABASE_URL is set
if ! grep -q "SUPABASE_URL=" /app/backend/.env; then
    echo -e "${RED}❌ Error: SUPABASE_URL not found in .env${NC}"
    echo "Please add: SUPABASE_URL=https://alxaiqatnkaqannrwedg.supabase.co"
    exit 1
fi

# Check if SUPABASE_SERVICE_KEY is set
if grep -q "YOUR_SERVICE_ROLE_KEY_HERE" /app/backend/.env; then
    echo -e "${YELLOW}⚠️  Warning: SUPABASE_SERVICE_KEY not configured${NC}"
    echo "Please update .env with your actual service role key"
    echo "Get it from: https://supabase.com/dashboard/project/alxaiqatnkaqannrwedg/settings/api"
    echo ""
    read -p "Press Enter to continue anyway, or Ctrl+C to exit..."
fi

echo -e "${GREEN}✓ Environment variables found${NC}"
echo ""

# Install Python dependencies
echo "Installing Python dependencies..."
cd /app/backend

pip install --quiet supabase postgrest httpx

echo -e "${GREEN}✓ Dependencies installed${NC}"
echo ""

# Test Supabase connection
echo "Testing Supabase connection..."

python3 << EOF
import os
from dotenv import load_dotenv
from supabase import create_client

load_dotenv()

supabase_url = os.environ.get('SUPABASE_URL')
supabase_key = os.environ.get('SUPABASE_SERVICE_KEY')

if not supabase_url or not supabase_key or 'YOUR_SERVICE_ROLE_KEY_HERE' in supabase_key:
    print("❌ Supabase credentials not configured")
    exit(1)

try:
    supabase = create_client(supabase_url, supabase_key)
    
    # Test query
    response = supabase.table('ai_call_logs').select('id').limit(1).execute()
    
    print("✓ Supabase connection successful")
    exit(0)
except Exception as e:
    print(f"❌ Supabase connection failed: {e}")
    print("\nPossible issues:")
    print("1. Wrong service role key")
    print("2. Table 'ai_call_logs' doesn't exist - run the SQL schema")
    print("3. Internet connection issue")
    exit(1)
EOF

if [ $? -eq 0 ]; then
    echo -e "${GREEN}✓ Supabase connection successful${NC}"
else
    echo -e "${RED}❌ Supabase connection failed${NC}"
    echo "Please check the error messages above"
    exit 1
fi

echo ""
echo "================================================"
echo -e "${GREEN}✅ Migration Setup Complete!${NC}"
echo "================================================"
echo ""
echo "Next steps:"
echo ""
echo "1. Start FastAPI backend:"
echo "   cd /app/backend"
echo "   uvicorn server_supabase:app --host 0.0.0.0 --port 8001"
echo ""
echo "2. Start AudioSocket server:"
echo "   cd /app/backend"
echo "   python audiosocket_server.py"
echo ""
echo "3. Make a test call and watch it appear in your CRM!"
echo "   https://crm.rkdispatch.com/"
echo ""
echo "================================================"
