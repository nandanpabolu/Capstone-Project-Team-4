#!/bin/bash
#
# Patent Partners Assistant - Demo Launcher
# Run this script to start the complete application for demonstration
#

set -e

# Colors
GREEN='\033[0;32m'
RED='\033[0;31m'
BLUE='\033[0;34m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

echo ""
echo -e "${BLUE}╔══════════════════════════════════════════════════════════════╗${NC}"
echo -e "${BLUE}║         PATENT PARTNERS ASSISTANT - DEMO LAUNCHER            ║${NC}"
echo -e "${BLUE}║                     Team 4 Capstone                          ║${NC}"
echo -e "${BLUE}╚══════════════════════════════════════════════════════════════╝${NC}"
echo ""

# Get script directory
SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
cd "$SCRIPT_DIR"

# Check if virtual environment exists
if [ ! -d "venv" ]; then
    echo -e "${RED}❌ Virtual environment not found!${NC}"
    echo "   Run: python -m venv venv && source venv/bin/activate && pip install -r requirements.txt"
    exit 1
fi

# Activate virtual environment
source venv/bin/activate

# Pre-flight checks
echo -e "${YELLOW}🔍 Running pre-flight checks...${NC}"
echo ""

# Check 1: Ollama
echo -n "   Checking Ollama... "
if curl -s http://localhost:11434/api/tags > /dev/null 2>&1; then
    echo -e "${GREEN}✓ Running${NC}"
else
    echo -e "${RED}✗ Not running${NC}"
    echo ""
    echo -e "${YELLOW}   Starting Ollama...${NC}"
    ollama serve > /dev/null 2>&1 &
    sleep 3
    if curl -s http://localhost:11434/api/tags > /dev/null 2>&1; then
        echo -e "   ${GREEN}✓ Ollama started${NC}"
    else
        echo -e "   ${RED}❌ Failed to start Ollama. Please start manually: ollama serve${NC}"
        exit 1
    fi
fi

# Check 2: Mistral model
echo -n "   Checking Mistral model... "
if ollama list 2>/dev/null | grep -q "mistral"; then
    echo -e "${GREEN}✓ Available${NC}"
else
    echo -e "${YELLOW}Pulling...${NC}"
    ollama pull mistral:latest
fi

# Check 3: Database
echo -n "   Checking patent database... "
if [ -f "data/processed/patents.db" ]; then
    echo -e "${GREEN}✓ Found (50 patents)${NC}"
else
    echo -e "${RED}✗ Not found${NC}"
    echo "   Please run: python scripts/load_mysql_patents.py"
    exit 1
fi

# Check 4: BM25 Index
echo -n "   Checking search index... "
if [ -f "indexes/bm25/bm25_index.pkl" ]; then
    echo -e "${GREEN}✓ Ready${NC}"
else
    echo -e "${YELLOW}Building...${NC}"
    python scripts/build_indexes.py
fi

echo ""
echo -e "${GREEN}✅ All checks passed!${NC}"
echo ""

# Kill any existing servers
echo -e "${YELLOW}🔄 Stopping any existing servers...${NC}"
pkill -f "uvicorn src.patent_assistant.api" 2>/dev/null || true
pkill -f "streamlit run" 2>/dev/null || true
sleep 2

# Start servers
echo ""
echo -e "${BLUE}🚀 Starting servers...${NC}"
echo ""

# Start API server
uvicorn src.patent_assistant.api.main:app --host 0.0.0.0 --port 8000 > /dev/null 2>&1 &
API_PID=$!
echo "   API server starting (PID: $API_PID)..."

# Wait for API to be ready
sleep 3
if curl -s http://localhost:8000/health > /dev/null 2>&1; then
    echo -e "   ${GREEN}✓ API ready at http://localhost:8000${NC}"
else
    echo -e "   ${RED}✗ API failed to start${NC}"
    exit 1
fi

# Start Streamlit UI
streamlit run src/patent_assistant/ui/main.py --server.port 8501 --server.headless true > /dev/null 2>&1 &
UI_PID=$!
echo "   UI server starting (PID: $UI_PID)..."

# Wait for UI to be ready
sleep 4
if curl -s http://localhost:8501 > /dev/null 2>&1; then
    echo -e "   ${GREEN}✓ UI ready at http://localhost:8501${NC}"
else
    echo -e "   ${YELLOW}⏳ UI still starting...${NC}"
fi

echo ""
echo -e "${GREEN}╔══════════════════════════════════════════════════════════════╗${NC}"
echo -e "${GREEN}║                    🎉 DEMO READY!                            ║${NC}"
echo -e "${GREEN}╠══════════════════════════════════════════════════════════════╣${NC}"
echo -e "${GREEN}║                                                              ║${NC}"
echo -e "${GREEN}║   📱 UI:       ${BLUE}http://localhost:8501${GREEN}                       ║${NC}"
echo -e "${GREEN}║   📡 API:      ${BLUE}http://localhost:8000${GREEN}                       ║${NC}"
echo -e "${GREEN}║   📚 API Docs: ${BLUE}http://localhost:8000/docs${GREEN}                  ║${NC}"
echo -e "${GREEN}║                                                              ║${NC}"
echo -e "${GREEN}╠══════════════════════════════════════════════════════════════╣${NC}"
echo -e "${GREEN}║   Press Ctrl+C to stop all servers                           ║${NC}"
echo -e "${GREEN}╚══════════════════════════════════════════════════════════════╝${NC}"
echo ""

# Open browser
if command -v open &> /dev/null; then
    open http://localhost:8501
elif command -v xdg-open &> /dev/null; then
    xdg-open http://localhost:8501
fi

# Cleanup function
cleanup() {
    echo ""
    echo -e "${YELLOW}🛑 Shutting down servers...${NC}"
    kill $API_PID 2>/dev/null || true
    kill $UI_PID 2>/dev/null || true
    pkill -f "uvicorn src.patent_assistant.api" 2>/dev/null || true
    pkill -f "streamlit run" 2>/dev/null || true
    echo -e "${GREEN}✓ Servers stopped. Goodbye!${NC}"
    exit 0
}

# Set up trap for cleanup
trap cleanup SIGINT SIGTERM

# Keep script running
wait


