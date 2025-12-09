# Patent Partners Assistant 🔬

[![Python 3.12](https://img.shields.io/badge/Python-3.12-blue.svg)](https://www.python.org/downloads/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.100+-green.svg)](https://fastapi.tiangolo.com/)
[![Streamlit](https://img.shields.io/badge/Streamlit-1.28+-red.svg)](https://streamlit.io/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

> **An offline-first, AI-powered patent analysis assistant using RAG (Retrieval-Augmented Generation)**

Patent Partners Assistant helps patent attorneys and inventors analyze inventions, search prior art, and generate professional patent documents—all while keeping sensitive invention data completely private on your local machine.

---

## ✨ Key Features

| Feature | Description |
|---------|-------------|
| 🔍 **RAG-Powered Generation** | Automatically retrieves relevant prior art patents before generation |
| 📝 **Invention Memos** | Generate comprehensive disclosure memos with prior art analysis |
| 📄 **Patent Drafts** | Create USPTO-compliant patent application drafts |
| 🔎 **Prior Art Search** | Search 50+ patents using keyword matching |
| 🔒 **Complete Privacy** | 100% offline - no cloud APIs, no data leaves your machine |
| 📊 **Professional Output** | Export to PDF with citations and references |

---

## 🏗️ System Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                        RAG PIPELINE                             │
│                                                                 │
│   📝 Invention     🔍 Retrieve      🤖 Generate     📄 Output   │
│   Description  →  Prior Art    →   with Context →  + Citations │
│                   (BM25 Search)    (Mistral-7B)                 │
└─────────────────────────────────────────────────────────────────┘
```

### Technology Stack

| Component | Technology |
|-----------|------------|
| **Frontend** | Streamlit |
| **Backend** | FastAPI |
| **LLM** | Ollama + Mistral-7B |
| **Search** | BM25 (rank-bm25) |
| **Database** | SQLite |
| **Export** | python-docx, reportlab |

---

## 🚀 Quick Start

### Prerequisites

- Python 3.12+
- [Ollama](https://ollama.ai/download) installed
- 8GB+ RAM recommended

### Installation

```bash
# 1. Clone the repository
git clone https://github.com/nandanpabolu/Capstone-Project-Team-4.git
cd qbx

# 2. Create virtual environment
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Pull Ollama model
ollama pull mistral:latest

# 5. Build search index
make index-bm25

# 6. Start the application
make start
```

### Access the Application

- **UI**: http://localhost:8501
- **API Docs**: http://localhost:8000/docs

---

## 📖 Usage Guide

### 1. Generate Invention Memo (RAG-Powered)

1. Navigate to **"Invention Memo"** in the sidebar
2. Enter your invention description
3. Configure RAG settings:
   - ✅ Enable Prior Art Search
   - Set number of references (1-10)
4. Choose generation mode:
   - **Fast**: ~60-90s, 800-1200 words
   - **Detailed**: ~120-180s, 1500-2500 words
5. Click **"Generate Invention Memo"**

The system will:
1. **Search** your patent database for similar inventions
2. **Display** retrieved prior art references
3. **Generate** a memo comparing your invention to prior art
4. **Include** patent citations with relevance scores

### 2. Generate Patent Draft

1. Navigate to **"Patent Draft"** in the sidebar
2. Enter your invention description
3. Enable prior art search for better context
4. Click **"Generate Patent Draft"**

Output includes:
- Title of the Invention
- Abstract
- Background of the Invention
- Summary of the Invention
- Detailed Description
- Claims (Independent + Dependent)

### 3. Search Prior Art

1. Navigate to **"Prior Art Search"** in the sidebar
2. Enter search terms (e.g., "federated learning privacy")
3. View results with relevance scores
4. Click **"View Full Patent Details"** for complete information

---

## 🔧 Commands

```bash
# Start both servers
make start

# Start API only
make api

# Start UI only
make ui

# Build search index
make index-bm25

# Build vector index (optional)
make index-vector

# Check system status
make status

# Run tests
python run_tests.py

# View help
make help
```

---

## 📁 Project Structure

```
qbx/
├── config/
│   └── settings.py              # Configuration management
├── data/
│   └── processed/
│       └── patents.db           # Patent database (50 patents)
├── docs/
│   ├── ARCHITECTURE.md          # System architecture
│   └── API.md                   # API documentation
├── indexes/
│   └── bm25/
│       └── bm25_index.pkl       # Search index
├── scripts/
│   ├── build_indexes.py         # Build BM25 index
│   ├── build_vector_index.py    # Build vector index
│   ├── inspect_database.py      # Database inspector
│   └── load_mysql_patents.py    # Load patent data
├── src/patent_assistant/
│   ├── api/
│   │   └── main.py              # FastAPI application
│   ├── database/
│   │   └── schema.py            # Database schema
│   ├── generation/
│   │   ├── draft_generator.py   # Patent draft generation
│   │   ├── export.py            # Document export
│   │   ├── llm_client.py        # Ollama client
│   │   ├── memo_generator.py    # Memo generation
│   │   ├── prompts.py           # Detailed prompts
│   │   └── prompts_fast.py      # Fast mode prompts
│   ├── models/
│   │   └── core.py              # Pydantic models
│   ├── retrieval/
│   │   ├── bm25_search.py       # BM25 search
│   │   ├── hybrid_search.py     # Hybrid search
│   │   └── vector_search.py     # Vector search
│   └── ui/
│       └── main.py              # Streamlit application
├── tests/
│   └── test_system.py           # System tests
├── Makefile                     # Build automation
├── requirements.txt             # Python dependencies
├── run_tests.py                 # Test runner
└── start_servers.sh             # Server startup script
```

---

## 🔌 API Reference

### Health Check
```http
GET /health
```

### Search Patents
```http
POST /search
Content-Type: application/json

{
  "query": "machine learning privacy",
  "top_k": 10
}
```

### Get RAG Context
```http
POST /rag/context
Content-Type: application/json

{
  "query": "federated learning system",
  "top_k": 5
}
```

### Generate Memo
```http
POST /generate/memo
Content-Type: application/json

{
  "invention_description": "A system for...",
  "context_chunks": [...],
  "mode": "detailed",
  "max_tokens": 2000
}
```

### Generate Draft
```http
POST /generate/draft
Content-Type: application/json

{
  "invention_description": "A method for...",
  "context_chunks": [...],
  "mode": "fast"
}
```

Full API documentation: http://localhost:8000/docs

---

## ⚙️ Configuration

Configuration is managed via `config/settings.py` and environment variables:

```bash
# Database
DATABASE_PATH=data/processed/patents.db

# LLM
LLM_MODEL=mistral:latest
OLLAMA_HOST=http://localhost:11434

# API
API_HOST=0.0.0.0
API_PORT=8000

# UI
UI_PORT=8501

# Search
BM25_INDEX_PATH=indexes/bm25
```

---

## 🧪 Testing

```bash
# Run comprehensive tests
python run_tests.py

# Expected output:
# ✓ API Health Check
# ✓ Memo Generation
# ✓ Draft Generation
# ✓ Export Functionality
# 🎉 ALL TESTS PASSED!
```

---

## 📊 Database

The system includes 50 pre-loaded patents covering:

- Federated Learning & Privacy
- Machine Learning & AI
- Computer Vision
- Natural Language Processing
- Distributed Systems
- Edge Computing
- And more...

### Database Statistics
- **Patents**: 50
- **Document Sections**: 150
- **Search Chunks**: 377

---

## 🔒 Privacy & Security

Patent Partners Assistant is designed with privacy as a core principle:

| Aspect | Implementation |
|--------|---------------|
| **Data Storage** | All data stored locally in SQLite |
| **LLM Processing** | Local Ollama instance (no cloud) |
| **API Calls** | Zero external API calls |
| **Air-Gap Ready** | Works without internet connection |

Your invention descriptions and generated documents never leave your machine.

---

## 👥 Team

**Team 4 - Patent Partners**

| Role | Name |
|------|------|
| Team Lead | Arya Koirala |
| Data Engineer | Devika Amalkar |
| Backend Engineer | Nandan P |
| Frontend Engineer | Rachel Mathew |
| DevOps/QA | Nicholas Joseph |

---

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

---

## 🙏 Acknowledgments

- [Ollama](https://ollama.ai/) for local LLM inference
- [Mistral AI](https://mistral.ai/) for the Mistral-7B model
- [FastAPI](https://fastapi.tiangolo.com/) for the backend framework
- [Streamlit](https://streamlit.io/) for the UI framework

---

## ⚠️ Disclaimer

This tool is for educational and research purposes only. It is not a substitute for professional legal counsel. Always consult with a qualified patent attorney for actual patent filings.

---

**Made with ❤️ by Team 4 - Patent Partners**
