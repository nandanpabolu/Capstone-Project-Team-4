# Getting Started - Patent Partners Assistant

**Quick guide to running the Patent Partners Assistant for demos and development.**

---

## Table of Contents

1. [Prerequisites](#prerequisites)
2. [Quick Start (One Command)](#quick-start-one-command)
3. [Manual Setup](#manual-setup)
4. [Verification](#verification)
5. [Demo Walkthrough](#demo-walkthrough)
6. [Troubleshooting](#troubleshooting)
7. [Stopping the Application](#stopping-the-application)

---

## Prerequisites

Before running the application, ensure you have:

| Requirement | Version | Check Command |
|-------------|---------|---------------|
| Python | 3.12+ | `python --version` |
| Ollama | Latest | `ollama --version` |
| Git | Any | `git --version` |

### Install Ollama

```bash
# macOS
brew install ollama

# Or download from
# https://ollama.ai/download
```

### Pull Required Model

```bash
ollama pull mistral:latest
```

---

## Quick Start (One Command)

The fastest way to start the application:

```bash
# Navigate to project directory
cd /path/to/qbx

# Run the demo launcher
./demo.sh
```

This script will:
1. ✅ Check all prerequisites
2. ✅ Start Ollama if needed
3. ✅ Verify the Mistral model
4. ✅ Check the patent database
5. ✅ Build search index if needed
6. ✅ Start API server (port 8000)
7. ✅ Start UI server (port 8501)
8. ✅ Open browser automatically

### Expected Output

```
╔══════════════════════════════════════════════════════════════╗
║         PATENT PARTNERS ASSISTANT - DEMO LAUNCHER            ║
║                     Team 4 Capstone                          ║
╚══════════════════════════════════════════════════════════════╝

🔍 Running pre-flight checks...

   Checking Ollama... ✓ Running
   Checking Mistral model... ✓ Available
   Checking patent database... ✓ Found (50 patents)
   Checking search index... ✓ Ready

✅ All checks passed!

🚀 Starting servers...

   API server starting (PID: 12345)...
   ✓ API ready at http://localhost:8000
   UI server starting (PID: 12346)...
   ✓ UI ready at http://localhost:8501

╔══════════════════════════════════════════════════════════════╗
║                    🎉 DEMO READY!                            ║
╠══════════════════════════════════════════════════════════════╣
║                                                              ║
║   📱 UI:       http://localhost:8501                        ║
║   📡 API:      http://localhost:8000                        ║
║   📚 API Docs: http://localhost:8000/docs                   ║
║                                                              ║
║   Press Ctrl+C to stop all servers                          ║
╚══════════════════════════════════════════════════════════════╝
```

---

## Manual Setup

If you prefer to start components individually:

### Step 1: Clone and Setup

```bash
# Clone repository
git clone https://github.com/nandanpabolu/Capstone-Project-Team-4.git
cd qbx

# Create virtual environment
python -m venv venv

# Activate virtual environment
source venv/bin/activate  # macOS/Linux
# or
venv\Scripts\activate     # Windows

# Install dependencies
pip install -r requirements.txt
```

### Step 2: Start Ollama

```bash
# In a separate terminal
ollama serve
```

### Step 3: Build Search Index (First Time Only)

```bash
make index-bm25
```

### Step 4: Start API Server

```bash
# Terminal 1
source venv/bin/activate
make api
```

Expected output:
```
🚀 Starting FastAPI server on http://localhost:8000
📚 API docs: http://localhost:8000/docs

INFO:     Uvicorn running on http://0.0.0.0:8000
```

### Step 5: Start UI Server

```bash
# Terminal 2
source venv/bin/activate
make ui
```

Expected output:
```
🚀 Starting Streamlit UI on http://localhost:8501

  You can now view your Streamlit app in your browser.
  Local URL: http://localhost:8501
```

---

## Verification

### Check System Status

```bash
make status
```

### Test API Health

```bash
curl http://localhost:8000/health
```

Expected response:
```json
{
  "status": "healthy",
  "version": "0.1.0",
  "offline_mode": true
}
```

### Test Search

```bash
curl -X POST http://localhost:8000/search \
  -H "Content-Type: application/json" \
  -d '{"query": "machine learning", "top_k": 3}'
```

### Run Full Test Suite

```bash
python run_tests.py
```

---

## Demo Walkthrough

### 1. Generate Invention Memo (RAG Demo)

1. Open http://localhost:8501
2. Click **"Invention Memo"** in sidebar
3. Enter this sample invention:

```
A federated machine learning system that enables multiple edge devices 
to collaboratively train a shared neural network model without sharing 
raw data. The system uses differential privacy techniques to add 
calibrated noise to gradient updates, preventing reconstruction of 
individual training samples.
```

4. Ensure **"Enable Prior Art Search"** is checked
5. Set references to **5**
6. Click **"🚀 Generate Invention Memo"**

**What to show:**
- Watch Step 1: "Retrieving similar patents..."
- Show the retrieved patents panel
- Watch Step 2: "Generating memo..."
- Review the generated memo with citations
- Show the Patent Citations section

### 2. Prior Art Search Demo

1. Click **"Prior Art Search"** in sidebar
2. Try these queries:
   - `federated learning privacy`
   - `transformer attention mechanism`
   - `augmented reality occlusion`
3. Click on a result to expand
4. Click **"View Full Patent Details"**

### 3. Patent Draft Demo

1. Click **"Patent Draft"** in sidebar
2. Use the same invention description
3. Enable prior art search
4. Select **"Detailed & Comprehensive"** mode
5. Click **"Generate Patent Draft"**
6. Show the generated USPTO-format sections

---

## Troubleshooting

### Problem: Ollama not running

```bash
# Check if Ollama is running
curl http://localhost:11434/api/tags

# Start Ollama
ollama serve
```

### Problem: Mistral model not found

```bash
# Pull the model
ollama pull mistral:latest

# Verify
ollama list
```

### Problem: Search returns no results

```bash
# Rebuild the search index
make index-bm25

# Verify database
python scripts/inspect_database.py
```

### Problem: Port already in use

```bash
# Kill existing processes
pkill -f "uvicorn src.patent_assistant.api"
pkill -f "streamlit run"

# Or use different ports
uvicorn src.patent_assistant.api.main:app --port 8001
streamlit run src/patent_assistant/ui/main.py --server.port 8502
```

### Problem: Generation timeout

- Try **"Fast & Concise"** mode instead of detailed
- Reduce max tokens to 1000
- Ensure Ollama has enough memory (8GB+ recommended)

---

## Stopping the Application

### If using demo.sh

Press **Ctrl+C** - it will cleanly shut down all servers.

### If started manually

```bash
# Stop all servers
pkill -f "uvicorn src.patent_assistant.api"
pkill -f "streamlit run"

# Or use Ctrl+C in each terminal
```

### Using Makefile

```bash
# There's no built-in stop command, use pkill
pkill -f uvicorn
pkill -f streamlit
```

---

## Quick Reference

| Action | Command |
|--------|---------|
| Start everything | `./demo.sh` |
| Start API only | `make api` |
| Start UI only | `make ui` |
| Start both | `make start` |
| Build search index | `make index-bm25` |
| Check status | `make status` |
| Run tests | `python run_tests.py` |
| View help | `make help` |

---

## URLs

| Service | URL |
|---------|-----|
| **User Interface** | http://localhost:8501 |
| **API** | http://localhost:8000 |
| **API Documentation** | http://localhost:8000/docs |
| **API (ReDoc)** | http://localhost:8000/redoc |

---

## System Requirements

| Requirement | Minimum | Recommended |
|-------------|---------|-------------|
| RAM | 8 GB | 16 GB |
| Disk Space | 5 GB | 10 GB |
| CPU Cores | 4 | 8 |
| OS | macOS, Linux, Windows | macOS, Linux |

---

## Need Help?

- Check the [ARCHITECTURE.md](./ARCHITECTURE.md) for system design
- Check the [API.md](./API.md) for API documentation
- Open an issue on GitHub

---

**Team 4 - Patent Partners**  
*Capstone Project - December 2024*


