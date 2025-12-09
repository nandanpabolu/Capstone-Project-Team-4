# Patent Partners Assistant - System Architecture

**Version**: 1.0.0  
**Last Updated**: December 9, 2024  
**Team**: Team 4 - Patent Partners

---

## Table of Contents

1. [Overview](#overview)
2. [System Architecture](#system-architecture)
3. [RAG Pipeline](#rag-pipeline)
4. [Component Details](#component-details)
5. [Data Flow](#data-flow)
6. [Database Schema](#database-schema)
7. [API Specification](#api-specification)
8. [Technology Stack](#technology-stack)
9. [Security & Privacy](#security--privacy)
10. [Deployment](#deployment)

---

## Overview

Patent Partners Assistant is an **offline-first, AI-powered patent analysis system** that uses **Retrieval-Augmented Generation (RAG)** to help patent attorneys and inventors:

- Search existing patents for prior art
- Generate invention disclosure memos with prior art analysis
- Draft USPTO-compliant patent applications
- Export professional documents (PDF/DOCX)

### Key Features

| Feature | Description |
|---------|-------------|
| **RAG Pipeline** | Automatically retrieves relevant patents before generation |
| **Hybrid Search** | BM25 keyword + optional vector semantic search |
| **Local LLM** | Mistral-7B via Ollama - complete privacy |
| **Offline Operation** | No internet required after setup |
| **Professional Output** | USPTO-format documents with citations |

---

## System Architecture

### High-Level Architecture

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                           PATENT PARTNERS ASSISTANT                         │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                             │
│  ┌─────────────────────────────────────────────────────────────────────┐   │
│  │                     PRESENTATION LAYER                               │   │
│  │  ┌─────────────────────────────────────────────────────────────┐    │   │
│  │  │                    Streamlit UI (Port 8501)                  │    │   │
│  │  │  • Invention Memo Page    • Patent Draft Page               │    │   │
│  │  │  • Prior Art Search       • About/Help                      │    │   │
│  │  └─────────────────────────────────────────────────────────────┘    │   │
│  └─────────────────────────────────────────────────────────────────────┘   │
│                                     │                                       │
│                                     ▼                                       │
│  ┌─────────────────────────────────────────────────────────────────────┐   │
│  │                      APPLICATION LAYER                               │   │
│  │  ┌─────────────────────────────────────────────────────────────┐    │   │
│  │  │                  FastAPI Backend (Port 8000)                 │    │   │
│  │  │  • /health          • /search           • /patents/{id}     │    │   │
│  │  │  • /rag/context     • /generate/memo    • /generate/draft   │    │   │
│  │  │  • /export/docx     • /stats                                │    │   │
│  │  └─────────────────────────────────────────────────────────────┘    │   │
│  └─────────────────────────────────────────────────────────────────────┘   │
│                                     │                                       │
│                    ┌────────────────┼────────────────┐                      │
│                    ▼                ▼                ▼                      │
│  ┌──────────────────────┐  ┌──────────────┐  ┌──────────────────────┐      │
│  │   RETRIEVAL LAYER    │  │  GENERATION  │  │    DATA LAYER        │      │
│  │  ┌────────────────┐  │  │    LAYER     │  │  ┌────────────────┐  │      │
│  │  │  BM25 Search   │  │  │  ┌────────┐  │  │  │   SQLite DB    │  │      │
│  │  │  (rank-bm25)   │  │  │  │ Ollama │  │  │  │  • patents     │  │      │
│  │  ├────────────────┤  │  │  │Mistral │  │  │  │  • doc_text    │  │      │
│  │  │ Vector Search  │  │  │  │  7B    │  │  │  │  • chunks      │  │      │
│  │  │  (Optional)    │  │  │  └────────┘  │  │  └────────────────┘  │      │
│  │  ├────────────────┤  │  │      │       │  │          │           │      │
│  │  │ Hybrid Fusion  │  │  │      ▼       │  │          ▼           │      │
│  │  │  (z-score)     │  │  │  ┌────────┐  │  │  ┌────────────────┐  │      │
│  │  └────────────────┘  │  │  │Prompts │  │  │  │  BM25 Index    │  │      │
│  └──────────────────────┘  │  │ (Fast/ │  │  │  │  (indexes/)    │  │      │
│                            │  │Detailed│  │  │  └────────────────┘  │      │
│                            │  └────────┘  │  │                      │      │
│                            └──────────────┘  └──────────────────────┘      │
│                                                                             │
└─────────────────────────────────────────────────────────────────────────────┘
```

### Component Interaction

```
┌──────────┐     ┌──────────┐     ┌──────────┐     ┌──────────┐
│   User   │────▶│ Streamlit│────▶│ FastAPI  │────▶│  Ollama  │
│          │     │    UI    │     │   API    │     │   LLM    │
└──────────┘     └──────────┘     └──────────┘     └──────────┘
                                        │
                      ┌─────────────────┼─────────────────┐
                      ▼                 ▼                 ▼
                ┌──────────┐     ┌──────────┐     ┌──────────┐
                │  Search  │     │  SQLite  │     │  Export  │
                │  Index   │     │ Database │     │  Engine  │
                └──────────┘     └──────────┘     └──────────┘
```

---

## RAG Pipeline

### Overview

The RAG (Retrieval-Augmented Generation) pipeline is the core innovation of this system. It ensures that generated content is grounded in actual prior art from the patent database.

### Pipeline Flow

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                           RAG PIPELINE FLOW                                 │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                             │
│  STEP 1: INPUT                                                              │
│  ┌─────────────────────────────────────────────────────────────────────┐   │
│  │  User provides invention description                                 │   │
│  │  "A federated ML system for privacy-preserving training..."         │   │
│  └─────────────────────────────────────────────────────────────────────┘   │
│                                     │                                       │
│                                     ▼                                       │
│  STEP 2: RETRIEVAL                                                          │
│  ┌─────────────────────────────────────────────────────────────────────┐   │
│  │  Search patent database for similar inventions                       │   │
│  │  • BM25 keyword matching on invention terms                         │   │
│  │  • Return top-k relevant patent chunks (default: 5)                 │   │
│  │  • Include: patent_id, title, abstract, text, relevance score       │   │
│  └─────────────────────────────────────────────────────────────────────┘   │
│                                     │                                       │
│                                     ▼                                       │
│  STEP 3: CONTEXT FORMATION                                                  │
│  ┌─────────────────────────────────────────────────────────────────────┐   │
│  │  Format retrieved patents as context for LLM                        │   │
│  │  ┌─────────────────────────────────────────────────────────────┐    │   │
│  │  │ PRIOR ART REFERENCES:                                        │    │   │
│  │  │ Reference 1: US20250002 - Privacy-Preserving Gradient...    │    │   │
│  │  │ Reference 2: US20250034 - Federated Reinforcement...        │    │   │
│  │  │ Reference 3: US20250045 - Feature Drift Alignment...        │    │   │
│  │  └─────────────────────────────────────────────────────────────┘    │   │
│  └─────────────────────────────────────────────────────────────────────┘   │
│                                     │                                       │
│                                     ▼                                       │
│  STEP 4: GENERATION                                                         │
│  ┌─────────────────────────────────────────────────────────────────────┐   │
│  │  LLM generates memo/draft WITH prior art context                    │   │
│  │  • Analyzes invention against retrieved patents                     │   │
│  │  • Identifies novelty and differences                               │   │
│  │  • Generates claims strategy                                        │   │
│  │  • Includes patent citations                                        │   │
│  └─────────────────────────────────────────────────────────────────────┘   │
│                                     │                                       │
│                                     ▼                                       │
│  STEP 5: OUTPUT                                                             │
│  ┌─────────────────────────────────────────────────────────────────────┐   │
│  │  Professional document with citations                                │   │
│  │  • Executive Summary           • Prior Art Analysis                 │   │
│  │  • Patentability Assessment    • Claims Strategy                    │   │
│  │  • References: [US20250002], [US20250034], [US20250045]            │   │
│  └─────────────────────────────────────────────────────────────────────┘   │
│                                                                             │
└─────────────────────────────────────────────────────────────────────────────┘
```

### RAG vs Traditional Generation

| Aspect | Traditional | RAG-Powered |
|--------|-------------|-------------|
| Prior Art | None | Automatic retrieval |
| Citations | Generic | Specific patent references |
| Accuracy | May hallucinate | Grounded in real patents |
| Analysis | Superficial | Comparative analysis |

---

## Component Details

### 1. Presentation Layer (`src/patent_assistant/ui/`)

**Streamlit Application** (`main.py`)

| Page | Functionality |
|------|--------------|
| Invention Memo | RAG-powered memo generation with prior art |
| Patent Draft | USPTO-format draft generation |
| Prior Art Search | Interactive patent search with details view |
| About | System information and team credits |

**Key Features:**
- Session state management for search results
- Two-step progress display (Retrieval → Generation)
- PDF/Text download options
- Responsive two-column layout

### 2. Application Layer (`src/patent_assistant/api/`)

**FastAPI Server** (`main.py`)

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/health` | GET | System health check |
| `/stats` | GET | Database statistics |
| `/search` | POST | Hybrid patent search |
| `/patents/{id}` | GET | Single patent details |
| `/rag/context` | POST | RAG context retrieval |
| `/generate/memo` | POST | Invention memo generation |
| `/generate/draft` | POST | Patent draft generation |
| `/export/docx` | POST | DOCX document export |

**Middleware:**
- CORS for cross-origin requests
- Request logging with timing
- Global exception handling

### 3. Retrieval Layer (`src/patent_assistant/retrieval/`)

**BM25 Search** (`bm25_search.py`)
- Keyword-based search using rank-bm25
- Pre-computed index for fast queries
- Returns ranked results with relevance scores

**Vector Search** (`vector_search.py`)
- Semantic search using embeddings
- Ollama's nomic-embed-text model
- Cosine similarity ranking

**Hybrid Search** (`hybrid_search.py`)
- Combines BM25 + Vector results
- Z-score normalization
- Weighted fusion (configurable)

### 4. Generation Layer (`src/patent_assistant/generation/`)

**LLM Client** (`llm_client.py`)
- Ollama API integration
- Retry logic with backoff
- Health checking

**Memo Generator** (`memo_generator.py`)
- Fast mode: ~60-90s, 800-1200 words
- Detailed mode: ~120-180s, 1500-2500 words
- Structured sections with citations

**Draft Generator** (`draft_generator.py`)
- USPTO-compliant format
- Claims extraction
- Section parsing

**Prompts** (`prompts.py`, `prompts_fast.py`)
- Attorney-grade legal prompts
- Prior art integration templates
- Structured output formatting

### 5. Data Layer (`src/patent_assistant/database/`)

**Schema** (`schema.py`)
- SQLite database schema
- Table creation and indexes
- Connection management

---

## Database Schema

```sql
-- Patents table (50 records)
CREATE TABLE patents (
    patent_id TEXT PRIMARY KEY,
    title TEXT NOT NULL,
    abstract TEXT,
    publication_date TEXT,
    cpc_class TEXT,
    inventor TEXT,
    assignee TEXT,
    model TEXT,
    technicalfield TEXT,
    background TEXT,
    summary TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Document sections (150 records)
CREATE TABLE doc_text (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    patent_id TEXT NOT NULL,
    section TEXT NOT NULL,
    content TEXT NOT NULL,
    char_start INTEGER,
    char_end INTEGER,
    FOREIGN KEY (patent_id) REFERENCES patents(patent_id)
);

-- Search chunks (377 records)
CREATE TABLE chunks (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    patent_id TEXT NOT NULL,
    section TEXT NOT NULL,
    chunk_text TEXT NOT NULL,
    char_start INTEGER,
    char_end INTEGER,
    token_count INTEGER,
    embedding_id INTEGER,
    FOREIGN KEY (patent_id) REFERENCES patents(patent_id)
);

-- Indexes for fast queries
CREATE INDEX idx_patents_patent_id ON patents(patent_id);
CREATE INDEX idx_chunks_patent_id ON chunks(patent_id);
CREATE INDEX idx_chunks_section ON chunks(section);
```

---

## API Specification

### Search Endpoint

```http
POST /search
Content-Type: application/json

{
  "query": "federated learning privacy",
  "top_k": 10
}
```

**Response:**
```json
{
  "results": [
    {
      "patent_id": "US20250002",
      "title": "Privacy-Preserving Gradient Pruning...",
      "abstract": "...",
      "score": 9.84,
      "section": "summary",
      "text": "..."
    }
  ],
  "total_results": 5,
  "query_time_ms": 45.2
}
```

### Generation Endpoint

```http
POST /generate/memo
Content-Type: application/json

{
  "invention_description": "A federated ML system...",
  "context_chunks": [...],  // From RAG retrieval
  "mode": "detailed",
  "max_tokens": 2000,
  "temperature": 0.7
}
```

**Response:**
```json
{
  "draft": "## EXECUTIVE SUMMARY\n...",
  "citations": [
    {"patent_id": "US20250002", "relevance": 0.98, "text_snippet": "..."}
  ],
  "generation_time_ms": 87000,
  "model_used": "mistral:latest"
}
```

---

## Technology Stack

| Layer | Technology | Purpose |
|-------|------------|---------|
| **Frontend** | Streamlit | Interactive web UI |
| **Backend** | FastAPI | REST API server |
| **LLM** | Ollama + Mistral-7B | Local language model |
| **Search** | rank-bm25 | Keyword search |
| **Database** | SQLite | Patent storage |
| **Export** | python-docx, reportlab | Document generation |
| **Validation** | Pydantic | Data validation |
| **Logging** | Loguru | Application logging |

---

## Security & Privacy

### Offline-First Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                      SECURITY BOUNDARY                          │
│                                                                 │
│   ┌─────────────┐   ┌─────────────┐   ┌─────────────┐         │
│   │  Streamlit  │   │   FastAPI   │   │   Ollama    │         │
│   │   (Local)   │   │   (Local)   │   │   (Local)   │         │
│   └─────────────┘   └─────────────┘   └─────────────┘         │
│          │                 │                 │                 │
│          └─────────────────┼─────────────────┘                 │
│                            │                                    │
│                    ┌───────▼───────┐                           │
│                    │   SQLite DB   │                           │
│                    │   (Local)     │                           │
│                    └───────────────┘                           │
│                                                                 │
│   NO EXTERNAL API CALLS - ALL DATA STAYS LOCAL                 │
└─────────────────────────────────────────────────────────────────┘
```

### Security Features

- **No cloud APIs**: All processing is local
- **No data exfiltration**: Invention descriptions never leave the machine
- **Air-gap compatible**: Works without internet
- **CORS protection**: Restricted to localhost in production

---

## Deployment

### Local Development

```bash
# Start both servers
make start

# Or individually
make api   # Terminal 1
make ui    # Terminal 2
```

### Production Deployment

```bash
# Build indexes
make index-bm25

# Start servers (background)
./start_servers.sh
```

### System Requirements

| Requirement | Minimum | Recommended |
|-------------|---------|-------------|
| RAM | 8 GB | 16 GB |
| Disk | 5 GB | 10 GB |
| CPU | 4 cores | 8 cores |
| GPU | None | NVIDIA (optional) |

---

## Directory Structure

```
qbx/
├── config/
│   └── settings.py           # Centralized configuration
├── data/
│   └── processed/
│       └── patents.db        # SQLite database (50 patents)
├── docs/
│   ├── ARCHITECTURE.md       # This file
│   └── API.md               # API documentation
├── indexes/
│   └── bm25/
│       └── bm25_index.pkl   # Search index
├── scripts/
│   ├── build_indexes.py     # Index builder
│   ├── build_vector_index.py # Vector index builder
│   ├── inspect_database.py  # DB inspector
│   └── load_mysql_patents.py # Data loader
├── src/patent_assistant/
│   ├── api/                 # FastAPI backend
│   ├── database/            # Database schema
│   ├── generation/          # LLM integration
│   ├── models/              # Pydantic models
│   ├── retrieval/           # Search modules
│   └── ui/                  # Streamlit frontend
├── Makefile                 # Build automation
├── requirements.txt         # Dependencies
└── start_servers.sh         # Launch script
```

---

## Future Enhancements

| Enhancement | Priority | Effort |
|-------------|----------|--------|
| Vector Search Integration | High | 1-2 hours |
| User Authentication | Medium | 3-4 hours |
| Response Caching | Medium | 2-3 hours |
| Batch Processing | Low | 3-4 hours |
| Cloud Deployment Option | Low | 4-6 hours |

---

**Document Version**: 1.0.0  
**Authors**: Team 4 - Patent Partners  
**Last Updated**: December 9, 2024
