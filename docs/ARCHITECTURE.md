# Patent Partners Assistant - System Architecture

**Version**: 2.0.0  
**Last Updated**: December 12, 2024  
**Team**: Team 4 - Patent Partners  
**Course**: Capstone Project

---

## Table of Contents

1. [Executive Summary](#executive-summary)
2. [System Overview](#system-overview)
3. [Architecture Design](#architecture-design)
4. [RAG Pipeline Deep Dive](#rag-pipeline-deep-dive)
5. [Component Architecture](#component-architecture)
6. [Data Architecture](#data-architecture)
7. [Search System](#search-system)
8. [Generation System](#generation-system)
9. [API Reference](#api-reference)
10. [Performance Optimizations](#performance-optimizations)
11. [Security Architecture](#security-architecture)
12. [Technology Decisions](#technology-decisions)
13. [Deployment Guide](#deployment-guide)
14. [Future Roadmap](#future-roadmap)

---

## Executive Summary

Patent Partners Assistant is an **enterprise-grade, offline-first AI system** designed to revolutionize patent analysis workflows. Built on a **Retrieval-Augmented Generation (RAG)** architecture, the system combines the power of large language models with a curated patent database to deliver accurate, citation-backed patent documents.

### Mission Statement

To provide patent attorneys and inventors with an AI-powered assistant that generates professional-quality patent documents while maintaining complete data privacy and eliminating cloud API dependencies.

### Key Value Propositions

| Value | Description | Impact |
|-------|-------------|--------|
| **Privacy-First** | All processing occurs locally; no data leaves the machine | Critical for confidential patent applications |
| **Cost-Effective** | Zero API costs; uses open-source models | Eliminates per-token charges from commercial LLMs |
| **Citation-Backed** | Every claim is grounded in real patent references | Reduces hallucination; improves accuracy |
| **Professional Output** | USPTO-compliant formatting and legal terminology | Ready for attorney review and refinement |
| **Offline Capable** | Functions without internet connectivity | Suitable for air-gapped secure environments |

### System Capabilities

1. **Prior Art Search**: Hybrid BM25 + vector semantic search across 50 patents (377 searchable chunks)
2. **Invention Memo Generation**: AI-generated disclosure memos with comparative prior art analysis
3. **Patent Draft Generation**: Complete USPTO-format patent applications with claims
4. **Document Export**: Professional DOCX output for Microsoft Word editing

---

## System Overview

### High-Level System Context

```
┌─────────────────────────────────────────────────────────────────────────────────┐
│                              EXTERNAL CONTEXT                                    │
│                                                                                  │
│    ┌──────────────┐                                      ┌──────────────┐       │
│    │    Patent    │                                      │   Attorney   │       │
│    │   Attorney   │                                      │    Review    │       │
│    │   / Inventor │                                      │   Workflow   │       │
│    └──────┬───────┘                                      └──────▲───────┘       │
│           │                                                     │               │
│           │  Invention Description                    DOCX Export               │
│           │                                                     │               │
│           ▼                                                     │               │
│    ┌──────────────────────────────────────────────────────────────────────┐    │
│    │                                                                       │    │
│    │                    PATENT PARTNERS ASSISTANT                          │    │
│    │                                                                       │    │
│    │   ┌─────────────────────────────────────────────────────────────┐    │    │
│    │   │                    RAG PIPELINE                              │    │    │
│    │   │                                                              │    │    │
│    │   │   Input → Retrieve Prior Art → Generate with Context → Output│    │    │
│    │   │                                                              │    │    │
│    │   └─────────────────────────────────────────────────────────────┘    │    │
│    │                                                                       │    │
│    │   Components:                                                         │    │
│    │   • Streamlit UI (User Interface)                                    │    │
│    │   • FastAPI Backend (Business Logic)                                 │    │
│    │   • Hybrid Search Engine (BM25 + Vector)                            │    │
│    │   • Ollama LLM (Mistral-7B)                                         │    │
│    │   • SQLite Database (Patent Storage)                                │    │
│    │                                                                       │    │
│    └──────────────────────────────────────────────────────────────────────┘    │
│                                                                                  │
│                         ALL PROCESSING IS LOCAL                                  │
│                         NO EXTERNAL API CALLS                                    │
│                                                                                  │
└─────────────────────────────────────────────────────────────────────────────────┘
```

### Core Statistics

| Metric | Value | Description |
|--------|-------|-------------|
| Patents in Database | 50 | Curated AI/ML patent dataset |
| Searchable Chunks | 377 | Text segments for retrieval |
| BM25 Index Size | 656 KB | Keyword search index |
| Vector Index Size | 1.4 MB | Semantic search embeddings |
| Average Generation Time | 60-120 seconds | Depends on mode and hardware |
| Supported Export Formats | DOCX, PDF, TXT | Professional document output |

---

## Architecture Design

### Layered Architecture Pattern

The system follows a strict **layered architecture** pattern, ensuring separation of concerns, maintainability, and testability. Each layer has a single responsibility and communicates only with adjacent layers.

```
┌─────────────────────────────────────────────────────────────────────────────────┐
│                                                                                  │
│  ╔═══════════════════════════════════════════════════════════════════════════╗  │
│  ║                         PRESENTATION LAYER                                 ║  │
│  ║                                                                            ║  │
│  ║   ┌────────────────────────────────────────────────────────────────────┐  ║  │
│  ║   │                     STREAMLIT WEB APPLICATION                      │  ║  │
│  ║   │                         (Port 8501)                                │  ║  │
│  ║   │                                                                    │  ║  │
│  ║   │   ┌─────────────┐  ┌─────────────┐  ┌─────────────┐  ┌─────────┐  │  ║  │
│  ║   │   │  Invention  │  │   Patent    │  │  Prior Art  │  │  About  │  │  ║  │
│  ║   │   │    Memo     │  │    Draft    │  │   Search    │  │  Page   │  │  ║  │
│  ║   │   │    Page     │  │    Page     │  │    Page     │  │         │  │  ║  │
│  ║   │   └─────────────┘  └─────────────┘  └─────────────┘  └─────────┘  │  ║  │
│  ║   │                                                                    │  ║  │
│  ║   │   Features:                                                        │  ║  │
│  ║   │   • Session state management for search persistence               │  ║  │
│  ║   │   • Real-time progress indicators during generation               │  ║  │
│  ║   │   • Two-column responsive layout                                  │  ║  │
│  ║   │   • Download buttons for DOCX/PDF export                          │  ║  │
│  ║   │   • Cache-busted API health checks                                │  ║  │
│  ║   └────────────────────────────────────────────────────────────────────┘  ║  │
│  ╚═══════════════════════════════════════════════════════════════════════════╝  │
│                                          │                                       │
│                                          │ HTTP/REST                             │
│                                          ▼                                       │
│  ╔═══════════════════════════════════════════════════════════════════════════╗  │
│  ║                          APPLICATION LAYER                                 ║  │
│  ║                                                                            ║  │
│  ║   ┌────────────────────────────────────────────────────────────────────┐  ║  │
│  ║   │                      FASTAPI REST SERVER                           │  ║  │
│  ║   │                         (Port 8000)                                │  ║  │
│  ║   │                                                                    │  ║  │
│  ║   │   Endpoints:                                                       │  ║  │
│  ║   │   ├── GET  /health          - System health check                 │  ║  │
│  ║   │   ├── GET  /stats           - Database statistics + cache stats   │  ║  │
│  ║   │   ├── GET  /patents/{id}    - Single patent details               │  ║  │
│  ║   │   ├── POST /search          - Hybrid patent search                │  ║  │
│  ║   │   ├── POST /rag/context     - RAG context retrieval               │  ║  │
│  ║   │   ├── POST /generate/memo   - Invention memo generation           │  ║  │
│  ║   │   ├── POST /generate/draft  - Patent draft generation             │  ║  │
│  ║   │   ├── POST /generate/stream - Streaming generation (SSE)          │  ║  │
│  ║   │   ├── POST /export/docx     - Document export                     │  ║  │
│  ║   │   ├── GET  /cache/stats     - Cache performance metrics           │  ║  │
│  ║   │   └── POST /cache/clear     - Clear all caches                    │  ║  │
│  ║   │                                                                    │  ║  │
│  ║   │   Middleware:                                                      │  ║  │
│  ║   │   • CORS (Cross-Origin Resource Sharing)                          │  ║  │
│  ║   │   • Request logging with timing metrics                           │  ║  │
│  ║   │   • Global exception handling with JSON responses                 │  ║  │
│  ║   └────────────────────────────────────────────────────────────────────┘  ║  │
│  ╚═══════════════════════════════════════════════════════════════════════════╝  │
│                                          │                                       │
│                    ┌─────────────────────┼─────────────────────┐                │
│                    │                     │                     │                │
│                    ▼                     ▼                     ▼                │
│  ╔═════════════════════╗  ╔═════════════════════╗  ╔═════════════════════╗     │
│  ║   RETRIEVAL LAYER   ║  ║   GENERATION LAYER  ║  ║     DATA LAYER      ║     │
│  ║                     ║  ║                     ║  ║                     ║     │
│  ║  ┌───────────────┐  ║  ║  ┌───────────────┐  ║  ║  ┌───────────────┐  ║     │
│  ║  │  BM25 Search  │  ║  ║  │ Ollama Client │  ║  ║  │   SQLite DB   │  ║     │
│  ║  │  (rank-bm25)  │  ║  ║  │               │  ║  ║  │               │  ║     │
│  ║  └───────────────┘  ║  ║  │  ┌─────────┐  │  ║  ║  │  • patents    │  ║     │
│  ║  ┌───────────────┐  ║  ║  │  │ Mistral │  │  ║  ║  │  • doc_text   │  ║     │
│  ║  │ Vector Search │  ║  ║  │  │   7B    │  │  ║  ║  │  • chunks     │  ║     │
│  ║  │ (embeddings)  │  ║  ║  │  └─────────┘  │  ║  ║  └───────────────┘  ║     │
│  ║  └───────────────┘  ║  ║  └───────────────┘  ║  ║  ┌───────────────┐  ║     │
│  ║  ┌───────────────┐  ║  ║  ┌───────────────┐  ║  ║  │ Search Index  │  ║     │
│  ║  │Hybrid Fusion  │  ║  ║  │   Prompts     │  ║  ║  │  • BM25       │  ║     │
│  ║  │ (z-score)     │  ║  ║  │  Fast/Detail  │  ║  ║  │  • Vector     │  ║     │
│  ║  └───────────────┘  ║  ║  └───────────────┘  ║  ║  └───────────────┘  ║     │
│  ╚═════════════════════╝  ╚═════════════════════╝  ╚═════════════════════╝     │
│                                          │                                       │
│                                          ▼                                       │
│  ╔═══════════════════════════════════════════════════════════════════════════╗  │
│  ║                          INFERENCE LAYER                                   ║  │
│  ║                                                                            ║  │
│  ║   ┌────────────────────────────────────────────────────────────────────┐  ║  │
│  ║   │                         OLLAMA SERVER                              │  ║  │
│  ║   │                         (Port 11434)                               │  ║  │
│  ║   │                                                                    │  ║  │
│  ║   │   Models:                                                          │  ║  │
│  ║   │   ├── mistral:latest (7B params) - Text generation                │  ║  │
│  ║   │   └── nomic-embed-text:latest    - Vector embeddings              │  ║  │
│  ║   │                                                                    │  ║  │
│  ║   │   Capabilities:                                                    │  ║  │
│  ║   │   • Local inference (no cloud)                                    │  ║  │
│  ║   │   • CPU optimized (GPU optional)                                  │  ║  │
│  ║   │   • Streaming token generation                                    │  ║  │
│  ║   │   • 768-dimensional embeddings                                    │  ║  │
│  ║   └────────────────────────────────────────────────────────────────────┘  ║  │
│  ╚═══════════════════════════════════════════════════════════════════════════╝  │
│                                                                                  │
└─────────────────────────────────────────────────────────────────────────────────┘
```

### Design Principles

| Principle | Implementation |
|-----------|----------------|
| **Separation of Concerns** | Each layer handles one responsibility; UI doesn't touch database |
| **Dependency Inversion** | High-level modules don't depend on low-level details |
| **Single Responsibility** | Each component has one reason to change |
| **Open/Closed** | Extensible for new search methods without modifying existing code |
| **Offline-First** | All features work without internet connectivity |

---

## RAG Pipeline Deep Dive

### What is RAG?

**Retrieval-Augmented Generation (RAG)** is an AI architecture that enhances large language model outputs by first retrieving relevant information from a knowledge base, then using that information as context for generation. This approach:

1. **Reduces hallucination** - The model generates based on real data, not just training patterns
2. **Provides citations** - Every claim can be traced back to source documents
3. **Enables domain expertise** - The model has access to specialized knowledge it wasn't trained on
4. **Improves accuracy** - Grounded generation produces more factual outputs

### Our RAG Implementation

```
┌─────────────────────────────────────────────────────────────────────────────────┐
│                                                                                  │
│                           RAG PIPELINE ARCHITECTURE                              │
│                                                                                  │
│  ┌─────────────────────────────────────────────────────────────────────────┐    │
│  │                                                                          │    │
│  │   STEP 1: USER INPUT                                                     │    │
│  │   ════════════════════                                                   │    │
│  │                                                                          │    │
│  │   User enters invention description:                                     │    │
│  │   ┌────────────────────────────────────────────────────────────────┐    │    │
│  │   │ "A system for training machine learning models across          │    │    │
│  │   │  multiple devices without sharing raw data. The system uses    │    │    │
│  │   │  secure aggregation to combine model updates from smartphones  │    │    │
│  │   │  while preserving user privacy."                               │    │    │
│  │   └────────────────────────────────────────────────────────────────┘    │    │
│  │                                                                          │    │
│  └─────────────────────────────────────────────────────────────────────────┘    │
│                                          │                                       │
│                                          ▼                                       │
│  ┌─────────────────────────────────────────────────────────────────────────┐    │
│  │                                                                          │    │
│  │   STEP 2: RETRIEVAL (The "R" in RAG)                                    │    │
│  │   ══════════════════════════════════                                    │    │
│  │                                                                          │    │
│  │   Query Processing:                                                      │    │
│  │   ┌────────────────────────────────────────────────────────────────┐    │    │
│  │   │  1. Tokenize query into terms                                  │    │    │
│  │   │  2. Run BM25 search (keyword matching)                         │    │    │
│  │   │  3. Run Vector search (semantic similarity) [if enabled]       │    │    │
│  │   │  4. Fuse results using z-score normalization                   │    │    │
│  │   │  5. Return top-k chunks with metadata                          │    │    │
│  │   └────────────────────────────────────────────────────────────────┘    │    │
│  │                                                                          │    │
│  │   Retrieved Results (example):                                           │    │
│  │   ┌────────────────────────────────────────────────────────────────┐    │    │
│  │   │  Rank 1: US20250001 - "Latency-Aware Federated Aggregation"   │    │    │
│  │   │          Score: 12.4 | Section: summary                        │    │    │
│  │   │                                                                │    │    │
│  │   │  Rank 2: US20250002 - "Privacy-Preserving Gradient Pruning"   │    │    │
│  │   │          Score: 11.8 | Section: abstract                       │    │    │
│  │   │                                                                │    │    │
│  │   │  Rank 3: US20250034 - "Federated Reinforcement Learning"      │    │    │
│  │   │          Score: 10.2 | Section: summary                        │    │    │
│  │   └────────────────────────────────────────────────────────────────┘    │    │
│  │                                                                          │    │
│  └─────────────────────────────────────────────────────────────────────────┘    │
│                                          │                                       │
│                                          ▼                                       │
│  ┌─────────────────────────────────────────────────────────────────────────┐    │
│  │                                                                          │    │
│  │   STEP 3: AUGMENTATION (The "A" in RAG)                                 │    │
│  │   ═════════════════════════════════════                                 │    │
│  │                                                                          │    │
│  │   Context Formation - Building the LLM prompt:                          │    │
│  │   ┌────────────────────────────────────────────────────────────────┐    │    │
│  │   │  SYSTEM PROMPT:                                                │    │    │
│  │   │  You are a senior patent attorney analyzing an invention...   │    │    │
│  │   │                                                                │    │    │
│  │   │  PRIOR ART REFERENCES:                                         │    │    │
│  │   │                                                                │    │    │
│  │   │  Reference [1]: US20250001                                     │    │    │
│  │   │  Title: Latency-Aware Federated Aggregation with Client...    │    │    │
│  │   │  Content: "The system addresses heterogeneous client          │    │    │
│  │   │  capabilities in federated learning by introducing a          │    │    │
│  │   │  latency-aware aggregation scheme..."                          │    │    │
│  │   │                                                                │    │    │
│  │   │  Reference [2]: US20250002                                     │    │    │
│  │   │  Title: Privacy-Preserving Gradient Pruning...                │    │    │
│  │   │  Content: "A method for reducing communication overhead       │    │    │
│  │   │  in federated learning while maintaining differential         │    │    │
│  │   │  privacy guarantees..."                                        │    │    │
│  │   │                                                                │    │    │
│  │   │  [Additional references...]                                    │    │    │
│  │   │                                                                │    │    │
│  │   │  INVENTION TO ANALYZE:                                         │    │    │
│  │   │  [User's invention description]                                │    │    │
│  │   │                                                                │    │    │
│  │   │  TASK: Generate a comprehensive invention memo analyzing...   │    │    │
│  │   └────────────────────────────────────────────────────────────────┘    │    │
│  │                                                                          │    │
│  └─────────────────────────────────────────────────────────────────────────┘    │
│                                          │                                       │
│                                          ▼                                       │
│  ┌─────────────────────────────────────────────────────────────────────────┐    │
│  │                                                                          │    │
│  │   STEP 4: GENERATION (The "G" in RAG)                                   │    │
│  │   ═══════════════════════════════════                                   │    │
│  │                                                                          │    │
│  │   LLM Processing:                                                        │    │
│  │   ┌────────────────────────────────────────────────────────────────┐    │    │
│  │   │  Model: Mistral-7B via Ollama                                  │    │    │
│  │   │  Temperature: 0.7 (balanced creativity/accuracy)               │    │    │
│  │   │  Max Tokens: 2000-3000 (depending on mode)                     │    │    │
│  │   │  Timeout: 180-360 seconds                                      │    │    │
│  │   │                                                                │    │    │
│  │   │  The LLM:                                                      │    │    │
│  │   │  • Reads the prior art references                              │    │    │
│  │   │  • Analyzes the user's invention                               │    │    │
│  │   │  • Compares against each reference                             │    │    │
│  │   │  • Identifies novel aspects                                    │    │    │
│  │   │  • Generates structured output with citations                  │    │    │
│  │   └────────────────────────────────────────────────────────────────┘    │    │
│  │                                                                          │    │
│  └─────────────────────────────────────────────────────────────────────────┘    │
│                                          │                                       │
│                                          ▼                                       │
│  ┌─────────────────────────────────────────────────────────────────────────┐    │
│  │                                                                          │    │
│  │   STEP 5: OUTPUT                                                         │    │
│  │   ══════════════                                                         │    │
│  │                                                                          │    │
│  │   Generated Document:                                                    │    │
│  │   ┌────────────────────────────────────────────────────────────────┐    │    │
│  │   │  INVENTION DISCLOSURE MEMO                                     │    │    │
│  │   │                                                                │    │    │
│  │   │  ## EXECUTIVE SUMMARY                                          │    │    │
│  │   │  The proposed invention presents a federated machine          │    │    │
│  │   │  learning system with novel secure aggregation mechanisms...  │    │    │
│  │   │                                                                │    │    │
│  │   │  ## PRIOR ART ANALYSIS                                         │    │    │
│  │   │  Reference [1] (US20250001) addresses latency in federated   │    │    │
│  │   │  learning but does not provide the secure aggregation...      │    │    │
│  │   │                                                                │    │    │
│  │   │  ## NOVELTY ASSESSMENT                                         │    │    │
│  │   │  The invention differs from prior art in three key aspects... │    │    │
│  │   │                                                                │    │    │
│  │   │  ## RECOMMENDED CLAIMS STRATEGY                                │    │    │
│  │   │  1. Independent claim covering the secure aggregation...      │    │    │
│  │   │                                                                │    │    │
│  │   │  ## REFERENCES                                                 │    │    │
│  │   │  [1] US20250001 - Latency-Aware Federated Aggregation         │    │    │
│  │   │  [2] US20250002 - Privacy-Preserving Gradient Pruning         │    │    │
│  │   │  [3] US20250034 - Federated Reinforcement Learning            │    │    │
│  │   └────────────────────────────────────────────────────────────────┘    │    │
│  │                                                                          │    │
│  └─────────────────────────────────────────────────────────────────────────┘    │
│                                                                                  │
└─────────────────────────────────────────────────────────────────────────────────┘
```

### RAG vs Traditional Generation Comparison

| Aspect | Traditional LLM | RAG-Powered (Our System) |
|--------|-----------------|--------------------------|
| **Knowledge Source** | Training data only (static) | Training + Retrieved documents (dynamic) |
| **Prior Art** | None or hallucinated | Real patents from database |
| **Citations** | Generic or fabricated | Specific, verifiable references |
| **Accuracy** | May confidently state falsehoods | Grounded in actual documents |
| **Domain Expertise** | Limited to training data | Access to specialized patent corpus |
| **Updatability** | Requires retraining | Just update the database |
| **Transparency** | Black box | Explainable (shows retrieved context) |

---

## Component Architecture

### 1. Presentation Layer

**Location**: `src/patent_assistant/ui/main.py`  
**Technology**: Streamlit  
**Port**: 8501

#### Page Structure

| Page | Purpose | Key Features |
|------|---------|--------------|
| **Invention Memo** | Generate prior art analysis memos | RAG toggle, mode selection, progress tracking |
| **Patent Draft** | Generate USPTO-format drafts | Claims generation, section parsing |
| **Prior Art Search** | Interactive patent search | Session state for results, detail view |
| **About** | System information | Team credits, architecture overview |

#### Session State Management

```python
# Key session state variables
st.session_state.search_results      # Persists search results across reruns
st.session_state.selected_patent     # Currently viewed patent
st.session_state.viewing_details     # Toggle for detail view
```

#### UI Components

```
┌─────────────────────────────────────────────────────────────────────┐
│  STREAMLIT APPLICATION LAYOUT                                        │
│                                                                      │
│  ┌──────────────┐  ┌────────────────────────────────────────────┐   │
│  │   SIDEBAR    │  │              MAIN CONTENT                   │   │
│  │              │  │                                             │   │
│  │  🔬 Patent   │  │  ┌─────────────────────────────────────┐   │   │
│  │   Partners   │  │  │         PAGE HEADER                 │   │   │
│  │              │  │  │  Title + Description                │   │   │
│  │  ──────────  │  │  └─────────────────────────────────────┘   │   │
│  │              │  │                                             │   │
│  │  Navigation  │  │  ┌─────────────────────────────────────┐   │   │
│  │  • Memo      │  │  │         INPUT SECTION               │   │   │
│  │  • Draft     │  │  │  Text area for invention            │   │   │
│  │  • Search    │  │  │  Checkboxes, sliders, buttons       │   │   │
│  │  • About     │  │  └─────────────────────────────────────┘   │   │
│  │              │  │                                             │   │
│  │  ──────────  │  │  ┌─────────────────────────────────────┐   │   │
│  │              │  │  │         OUTPUT SECTION              │   │   │
│  │  API Status  │  │  │  Generated content                  │   │   │
│  │  ✅ Online   │  │  │  Citations, download buttons        │   │   │
│  │              │  │  └─────────────────────────────────────┘   │   │
│  │  LLM Status  │  │                                             │   │
│  │  ✅ Ready    │  │                                             │   │
│  └──────────────┘  └────────────────────────────────────────────┘   │
│                                                                      │
└─────────────────────────────────────────────────────────────────────┘
```

### 2. Application Layer

**Location**: `src/patent_assistant/api/main.py`  
**Technology**: FastAPI  
**Port**: 8000

#### Endpoint Summary

| Endpoint | Method | Description | Response Time |
|----------|--------|-------------|---------------|
| `/health` | GET | System health check | <50ms |
| `/stats` | GET | Database + cache statistics | <100ms |
| `/patents/{id}` | GET | Single patent details | <50ms |
| `/search` | POST | Hybrid patent search | <100ms (cached: <1ms) |
| `/rag/context` | POST | RAG context retrieval | <200ms (cached: <1ms) |
| `/generate/memo` | POST | Invention memo generation | 60-180s |
| `/generate/draft` | POST | Patent draft generation | 60-180s |
| `/generate/stream` | POST | Streaming generation (SSE) | Streaming |
| `/export/docx` | POST | Document export | <500ms |
| `/cache/stats` | GET | Cache performance metrics | <10ms |
| `/cache/clear` | POST | Clear all caches | <10ms |

#### Request/Response Flow

```
┌─────────────────────────────────────────────────────────────────────┐
│  FASTAPI REQUEST PROCESSING                                          │
│                                                                      │
│  Incoming Request                                                    │
│        │                                                             │
│        ▼                                                             │
│  ┌─────────────────┐                                                │
│  │  CORS Middleware │  ← Allow cross-origin requests                │
│  └────────┬────────┘                                                │
│           │                                                          │
│           ▼                                                          │
│  ┌─────────────────┐                                                │
│  │ Logging Middleware│  ← Log request details + timing              │
│  └────────┬────────┘                                                │
│           │                                                          │
│           ▼                                                          │
│  ┌─────────────────┐                                                │
│  │ Pydantic Validation│  ← Validate request body                    │
│  └────────┬────────┘                                                │
│           │                                                          │
│           ▼                                                          │
│  ┌─────────────────┐     ┌─────────────────┐                       │
│  │  Cache Check    │────▶│  Return Cached  │  (if cache hit)       │
│  └────────┬────────┘     └─────────────────┘                       │
│           │ (cache miss)                                             │
│           ▼                                                          │
│  ┌─────────────────┐                                                │
│  │ Business Logic  │  ← Search, Generate, Export                    │
│  └────────┬────────┘                                                │
│           │                                                          │
│           ▼                                                          │
│  ┌─────────────────┐                                                │
│  │  Cache Result   │  ← Store for future requests                   │
│  └────────┬────────┘                                                │
│           │                                                          │
│           ▼                                                          │
│  ┌─────────────────┐                                                │
│  │ JSON Response   │  ← Return to client                            │
│  └─────────────────┘                                                │
│                                                                      │
└─────────────────────────────────────────────────────────────────────┘
```

### 3. Retrieval Layer

**Location**: `src/patent_assistant/retrieval/`

#### BM25 Search (`bm25_search.py`)

**Algorithm**: Best Matching 25 (BM25) - a probabilistic ranking function

```
BM25 Score = Σ IDF(qi) · (f(qi, D) · (k1 + 1)) / (f(qi, D) + k1 · (1 - b + b · |D|/avgdl))

Where:
- qi = query term i
- f(qi, D) = frequency of qi in document D
- |D| = document length
- avgdl = average document length
- k1, b = tuning parameters (k1=1.5, b=0.75)
- IDF = inverse document frequency
```

**Strengths**:
- Excellent for exact keyword matching
- Handles technical terminology well
- Fast query execution
- No external dependencies for inference

#### Vector Search (`vector_search.py`)

**Algorithm**: Cosine similarity on dense embeddings

```
Cosine Similarity = (A · B) / (||A|| × ||B||)

Where:
- A = query embedding (768 dimensions)
- B = document embedding (768 dimensions)
```

**Embedding Model**: `nomic-embed-text:latest` via Ollama
- 768-dimensional embeddings
- Optimized for semantic search
- Handles synonyms and paraphrases

#### Hybrid Fusion (`hybrid_search.py`)

**Algorithm**: Weighted Z-Score Fusion

```python
# Normalize scores to z-scores
z_bm25 = (score - mean_bm25) / std_bm25
z_vector = (score - mean_vector) / std_vector

# Weighted combination
final_score = (weight_bm25 × z_bm25) + (weight_vector × z_vector)

# Default weights: 50% BM25, 50% Vector
```

**Why Hybrid?**
| Query Type | BM25 Performance | Vector Performance | Hybrid |
|------------|------------------|-------------------|--------|
| Exact terms ("federated learning") | ✅ Excellent | ⚠️ Good | ✅ Excellent |
| Conceptual ("distributed AI training") | ⚠️ Poor | ✅ Excellent | ✅ Excellent |
| Mixed ("privacy ML gradient") | ✅ Good | ✅ Good | ✅ Best |

### 4. Generation Layer

**Location**: `src/patent_assistant/generation/`

#### LLM Client (`llm_client.py`)

**Features**:
- Synchronous generation with configurable timeout
- Streaming generation with Server-Sent Events
- Automatic retry with exponential backoff
- Health checking before generation
- Progress callbacks for UI updates

```python
class OllamaClient:
    def generate(prompt, temperature=0.7, max_tokens=2048, timeout=300)
    def generate_stream(prompt, on_token=callback)  # Real-time streaming
    def generate_with_progress(prompt, progress_callback)  # Progress updates
    def generate_with_retry(prompt, max_retries=3)  # Auto-retry
    def check_health() -> bool  # Verify Ollama is ready
```

#### Memo Generator (`memo_generator.py`)

**Two Generation Modes**:

| Mode | Time | Output Length | Use Case |
|------|------|---------------|----------|
| **Fast** | 60-90s | 800-1200 words | Quick assessment |
| **Detailed** | 120-180s | 1500-2500 words | Thorough analysis |

**Output Sections**:
1. Executive Summary
2. Technical Description
3. Prior Art Analysis
4. Novelty Assessment
5. Claims Strategy
6. Risk Analysis
7. References

#### Draft Generator (`draft_generator.py`)

**USPTO-Compliant Sections**:
1. Title
2. Abstract
3. Technical Field
4. Background of the Invention
5. Summary of the Invention
6. Detailed Description
7. Claims (Independent + Dependent)

---

## Data Architecture

### Database Schema

```sql
┌─────────────────────────────────────────────────────────────────────┐
│                        DATABASE SCHEMA                               │
│                                                                      │
│  ┌─────────────────────────────────────────────────────────────┐    │
│  │                      patents (50 rows)                       │    │
│  ├─────────────────────────────────────────────────────────────┤    │
│  │  patent_id       TEXT PRIMARY KEY    "US20250001"           │    │
│  │  title           TEXT NOT NULL       "Latency-Aware..."     │    │
│  │  abstract        TEXT                "This invention..."    │    │
│  │  publication_date TEXT               "2025-01-15"           │    │
│  │  cpc_class       TEXT                "G06N 20/00"           │    │
│  │  inventor        TEXT                "John Smith"           │    │
│  │  assignee        TEXT                "Tech Corp"            │    │
│  │  technicalfield  TEXT                "Machine Learning"     │    │
│  │  background      TEXT                "Prior systems..."     │    │
│  │  summary         TEXT                "The present..."       │    │
│  │  created_at      TIMESTAMP           Auto-generated         │    │
│  │  updated_at      TIMESTAMP           Auto-generated         │    │
│  └─────────────────────────────────────────────────────────────┘    │
│                              │                                       │
│                              │ 1:N                                   │
│                              ▼                                       │
│  ┌─────────────────────────────────────────────────────────────┐    │
│  │                    doc_text (150 rows)                       │    │
│  ├─────────────────────────────────────────────────────────────┤    │
│  │  id              INTEGER PRIMARY KEY  Auto-increment        │    │
│  │  patent_id       TEXT FK → patents    "US20250001"          │    │
│  │  section         TEXT                 "claims"              │    │
│  │  content         TEXT                 "1. A method for..."  │    │
│  │  char_start      INTEGER              0                     │    │
│  │  char_end        INTEGER              1500                  │    │
│  └─────────────────────────────────────────────────────────────┘    │
│                              │                                       │
│                              │ 1:N                                   │
│                              ▼                                       │
│  ┌─────────────────────────────────────────────────────────────┐    │
│  │                     chunks (377 rows)                        │    │
│  ├─────────────────────────────────────────────────────────────┤    │
│  │  id              INTEGER PRIMARY KEY  Auto-increment        │    │
│  │  patent_id       TEXT FK → patents    "US20250001"          │    │
│  │  section         TEXT                 "summary"             │    │
│  │  chunk_text      TEXT                 "The system..."       │    │
│  │  char_start      INTEGER              0                     │    │
│  │  char_end        INTEGER              500                   │    │
│  │  token_count     INTEGER              125                   │    │
│  │  embedding_id    INTEGER              Reference to vector   │    │
│  └─────────────────────────────────────────────────────────────┘    │
│                                                                      │
│  INDEXES:                                                            │
│  • idx_patents_patent_id ON patents(patent_id)                      │
│  • idx_chunks_patent_id ON chunks(patent_id)                        │
│  • idx_chunks_section ON chunks(section)                            │
│                                                                      │
└─────────────────────────────────────────────────────────────────────┘
```

### Search Index Architecture

```
┌─────────────────────────────────────────────────────────────────────┐
│                      SEARCH INDEX STRUCTURE                          │
│                                                                      │
│  ┌─────────────────────────────────────────────────────────────┐    │
│  │                    BM25 INDEX (656 KB)                       │    │
│  │                    indexes/bm25/bm25_index.pkl               │    │
│  ├─────────────────────────────────────────────────────────────┤    │
│  │                                                              │    │
│  │  Structure:                                                  │    │
│  │  {                                                           │    │
│  │    "corpus": [tokenized documents...],                       │    │
│  │    "doc_ids": [chunk_ids...],                               │    │
│  │    "metadata": [{patent_id, section, title...}...],         │    │
│  │    "bm25_model": <BM25Okapi object>                         │    │
│  │  }                                                           │    │
│  │                                                              │    │
│  │  Query Process:                                              │    │
│  │  1. Tokenize query                                          │    │
│  │  2. bm25_model.get_scores(query_tokens)                     │    │
│  │  3. Sort by score, return top-k with metadata               │    │
│  │                                                              │    │
│  └─────────────────────────────────────────────────────────────┘    │
│                                                                      │
│  ┌─────────────────────────────────────────────────────────────┐    │
│  │                  VECTOR INDEX (1.4 MB)                       │    │
│  │                  indexes/faiss/vector_index.pkl              │    │
│  ├─────────────────────────────────────────────────────────────┤    │
│  │                                                              │    │
│  │  Structure:                                                  │    │
│  │  {                                                           │    │
│  │    "embeddings": np.array([377, 768]),  # 377 vectors       │    │
│  │    "metadata": [{patent_id, section, text...}...],          │    │
│  │    "dimension": 768                                          │    │
│  │  }                                                           │    │
│  │                                                              │    │
│  │  Query Process:                                              │    │
│  │  1. Embed query via Ollama (nomic-embed-text)               │    │
│  │  2. Normalize query vector                                   │    │
│  │  3. Compute cosine similarity against all embeddings        │    │
│  │  4. Sort by similarity, return top-k with metadata          │    │
│  │                                                              │    │
│  └─────────────────────────────────────────────────────────────┘    │
│                                                                      │
└─────────────────────────────────────────────────────────────────────┘
```

---

## API Reference

### Health Check

```http
GET /health
```

**Response**:
```json
{
  "status": "healthy",
  "version": "0.1.0",
  "timestamp": "2025-12-12T10:30:00.000000",
  "offline_mode": true
}
```

### Patent Search

```http
POST /search
Content-Type: application/json

{
  "query": "federated learning privacy preserving",
  "top_k": 10
}
```

**Response**:
```json
{
  "results": [
    {
      "patent_id": "US20250001",
      "title": "Latency-Aware Federated Aggregation with Client Drift Compensation",
      "abstract": "A system and method for federated machine learning...",
      "score": 12.45,
      "section": "summary",
      "text": "The present invention addresses...",
      "cpc_class": "G06N 20/00",
      "publication_date": "2025-01-15"
    }
  ],
  "total_results": 10,
  "query": "federated learning privacy preserving",
  "query_time_ms": 45.2,
  "method": "hybrid",
  "cached": false
}
```

### RAG Context Retrieval

```http
POST /rag/context
Content-Type: application/json

{
  "query": "A system for training ML models across devices without sharing data",
  "top_k": 5
}
```

**Response**:
```json
{
  "query": "A system for training ML models...",
  "chunks": [
    {
      "chunk_id": 42,
      "patent_id": "US20250001",
      "title": "Latency-Aware Federated Aggregation...",
      "section": "summary",
      "text": "The system addresses heterogeneous...",
      "score": 11.8
    }
  ],
  "patents": [
    {
      "patent_id": "US20250001",
      "title": "Latency-Aware Federated Aggregation...",
      "abstract": "...",
      "chunks": [...]
    }
  ],
  "num_results": 5,
  "num_patents": 3,
  "retrieval_time_ms": 125.4,
  "cached": false
}
```

### Generate Memo

```http
POST /generate/memo
Content-Type: application/json

{
  "invention_description": "A system for training machine learning models...",
  "context_chunks": [...],
  "mode": "detailed",
  "max_tokens": 2500,
  "temperature": 0.7
}
```

**Response**:
```json
{
  "draft": "## EXECUTIVE SUMMARY\n\nThe proposed invention...",
  "citations": [
    {
      "patent_id": "US20250001",
      "relevance": 0.95,
      "text_snippet": "The system addresses heterogeneous..."
    }
  ],
  "sections": ["executive_summary", "prior_art", "novelty", "claims"],
  "generation_time_ms": 87500,
  "model_used": "mistral:latest"
}
```

### Cache Statistics

```http
GET /cache/stats
```

**Response**:
```json
{
  "search_cache": {
    "size": 15,
    "max_size": 100,
    "hits": 45,
    "misses": 20,
    "hit_rate": "69.2%",
    "ttl_seconds": 300
  },
  "rag_cache": {
    "size": 8,
    "max_size": 50,
    "hits": 12,
    "misses": 10,
    "hit_rate": "54.5%",
    "ttl_seconds": 300
  }
}
```

---

## Performance Optimizations

### 1. Response Caching

**Implementation**: Thread-safe LRU Cache with TTL

```python
class LRUCache:
    """Thread-safe LRU cache with TTL support."""
    
    def __init__(self, max_size=100, ttl_seconds=300):
        self.max_size = max_size
        self.ttl = ttl_seconds
        self.cache = OrderedDict()
        self.timestamps = {}
        self.lock = threading.Lock()
```

**Performance Impact**:
| Operation | Without Cache | With Cache (Hit) |
|-----------|--------------|------------------|
| Search | 50-100ms | <1ms |
| RAG Context | 100-200ms | <1ms |

### 2. Database Connection Pooling

**Implementation**: Reusable connection pool

```python
class DatabasePool:
    """SQLite connection pool with thread safety."""
    
    def __init__(self, db_path, pool_size=5):
        self.connections = []
        for _ in range(pool_size):
            conn = sqlite3.connect(db_path, check_same_thread=False)
            self.connections.append(conn)
```

**Benefits**:
- Eliminates connection overhead per request
- Thread-safe concurrent access
- Automatic connection recycling

### 3. Background Index Loading

**Implementation**: Async startup

```python
def _load_searcher_background():
    """Load search indexes in background thread."""
    global _searcher
    searcher = HybridSearcher()
    searcher.load_indexes()
    _searcher = searcher
    _searcher_ready.set()

# Start background loading at startup
threading.Thread(target=_load_searcher_background, daemon=True).start()
```

**Benefits**:
- API becomes available immediately
- Indexes load in parallel
- No blocking on cold start

### 4. Streaming Generation

**Implementation**: Server-Sent Events (SSE)

```python
@app.post("/generate/stream")
async def generate_stream_endpoint(request):
    async def generate():
        for token in client.generate_stream(prompt):
            yield f"data: {json.dumps({'token': token})}\n\n"
        yield f"data: {json.dumps({'done': True})}\n\n"
    
    return StreamingResponse(generate(), media_type="text/event-stream")
```

**Benefits**:
- Real-time token display
- Better user experience during long generations
- Reduced perceived latency

---

## Security Architecture

### Offline-First Security Model

```
┌─────────────────────────────────────────────────────────────────────┐
│                                                                      │
│                      SECURITY PERIMETER                              │
│                                                                      │
│   ┌──────────────────────────────────────────────────────────────┐  │
│   │                                                               │  │
│   │                    LOCAL MACHINE ONLY                         │  │
│   │                                                               │  │
│   │   ┌─────────────┐  ┌─────────────┐  ┌─────────────┐         │  │
│   │   │  Streamlit  │  │   FastAPI   │  │   Ollama    │         │  │
│   │   │  localhost  │  │  localhost  │  │  localhost  │         │  │
│   │   │    :8501    │  │    :8000    │  │   :11434    │         │  │
│   │   └──────┬──────┘  └──────┬──────┘  └──────┬──────┘         │  │
│   │          │                │                │                 │  │
│   │          └────────────────┼────────────────┘                 │  │
│   │                           │                                  │  │
│   │                    ┌──────▼──────┐                          │  │
│   │                    │   SQLite    │                          │  │
│   │                    │  Database   │                          │  │
│   │                    │   (local)   │                          │  │
│   │                    └─────────────┘                          │  │
│   │                                                               │  │
│   │   ════════════════════════════════════════════════════════   │  │
│   │                                                               │  │
│   │   ✓ No external API calls                                    │  │
│   │   ✓ No cloud storage                                         │  │
│   │   ✓ No telemetry or analytics                                │  │
│   │   ✓ No internet required after setup                         │  │
│   │   ✓ All models run locally                                   │  │
│   │                                                               │  │
│   └──────────────────────────────────────────────────────────────┘  │
│                                                                      │
│   BLOCKED:                                                           │
│   ✗ External HTTP requests                                          │
│   ✗ Cloud LLM APIs (OpenAI, Anthropic, etc.)                       │
│   ✗ Remote databases                                                │
│   ✗ Third-party analytics                                           │
│                                                                      │
└─────────────────────────────────────────────────────────────────────┘
```

### Security Features

| Feature | Implementation | Benefit |
|---------|----------------|---------|
| **Local Processing** | All computation on localhost | Data never leaves machine |
| **No External APIs** | Ollama runs locally | No data exfiltration risk |
| **CORS Restriction** | Allow only localhost origins | Prevents cross-site attacks |
| **Input Validation** | Pydantic models | Prevents injection attacks |
| **Error Handling** | Global exception handler | No sensitive data in errors |

### Compliance Considerations

- **GDPR**: No personal data transmitted externally
- **HIPAA**: Suitable for medical patent work (no PHI exposure)
- **Trade Secret Protection**: Invention descriptions stay local
- **Air-Gap Compatible**: Works in isolated networks

---

## Technology Decisions

### Why These Technologies?

| Technology | Alternatives Considered | Why We Chose It |
|------------|------------------------|-----------------|
| **Python 3.12** | Node.js, Go | Best AI/ML ecosystem, rapid development |
| **FastAPI** | Flask, Django | Async support, auto-docs, Pydantic integration |
| **Streamlit** | React, Vue | Python-native, rapid UI development, no JS needed |
| **SQLite** | PostgreSQL, MongoDB | Serverless, file-based, zero configuration |
| **Ollama** | vLLM, llama.cpp | Simple setup, model management, REST API |
| **Mistral-7B** | Llama-2, GPT-4 | Best quality/size ratio, runs on CPU |
| **BM25** | Elasticsearch | No external service, simple integration |
| **Pydantic** | Marshmallow, attrs | FastAPI native, excellent validation |

### Model Selection Rationale

**Mistral-7B** was chosen for text generation because:
1. **Size**: 7B parameters fits in 8GB RAM
2. **Quality**: Outperforms larger models on many benchmarks
3. **Speed**: Generates ~20 tokens/second on CPU
4. **License**: Apache 2.0, commercial use allowed
5. **Instruction Following**: Excellent at structured output

**Nomic-Embed-Text** was chosen for embeddings because:
1. **Dimension**: 768-dim balances quality and storage
2. **Training**: Optimized for retrieval tasks
3. **Integration**: Native Ollama support
4. **Performance**: Fast inference, good semantic capture

---

## Deployment Guide

### System Requirements

| Requirement | Minimum | Recommended | Notes |
|-------------|---------|-------------|-------|
| **RAM** | 8 GB | 16 GB | Mistral-7B needs ~6GB |
| **Disk** | 10 GB | 20 GB | Models + database + indexes |
| **CPU** | 4 cores | 8 cores | More cores = faster generation |
| **GPU** | None | NVIDIA 8GB+ | Optional, 5-10x speedup |
| **OS** | macOS, Linux | Any | Windows with WSL2 |

### Quick Start

```bash
# 1. Clone repository
git clone https://github.com/your-repo/patent-partners.git
cd patent-partners

# 2. Create virtual environment
python -m venv venv
source venv/bin/activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Install Ollama and models
brew install ollama  # macOS
ollama pull mistral:latest
ollama pull nomic-embed-text:latest

# 5. Build search indexes
python scripts/build_indexes.py
python scripts/build_vector_index.py

# 6. Start the application
./demo.sh
```

### Production Deployment

```bash
# Start with production settings
./demo.sh

# Or manually:
uvicorn src.patent_assistant.api.main:app --host 0.0.0.0 --port 8000 --workers 4 &
streamlit run src/patent_assistant/ui/main.py --server.port 8501 &
```

### Directory Structure

```
qbx/
├── config/
│   └── settings.py              # Centralized configuration
├── data/
│   ├── processed/
│   │   └── patents.db           # SQLite database (50 patents)
│   └── raw/
│       └── synthetic_patents.json
├── docs/
│   ├── ARCHITECTURE.md          # This document
│   ├── API.md                   # API documentation
│   ├── DEMO_SCRIPT.md           # Presentation script
│   └── GETTING_STARTED.md       # Setup guide
├── indexes/
│   ├── bm25/
│   │   └── bm25_index.pkl       # BM25 search index (656 KB)
│   └── faiss/
│       └── vector_index.pkl     # Vector embeddings (1.4 MB)
├── scripts/
│   ├── build_indexes.py         # BM25 index builder
│   ├── build_vector_index.py    # Vector index builder
│   ├── inspect_database.py      # Database inspector
│   └── load_mysql_patents.py    # Data loader
├── src/patent_assistant/
│   ├── api/
│   │   ├── __init__.py
│   │   └── main.py              # FastAPI application
│   ├── database/
│   │   ├── __init__.py
│   │   └── schema.py            # Database schema
│   ├── generation/
│   │   ├── __init__.py
│   │   ├── draft_generator.py   # Patent draft generation
│   │   ├── export.py            # DOCX/PDF export
│   │   ├── llm_client.py        # Ollama integration
│   │   ├── memo_generator.py    # Memo generation
│   │   ├── prompts.py           # Detailed prompts
│   │   └── prompts_fast.py      # Fast mode prompts
│   ├── models/
│   │   ├── __init__.py
│   │   └── core.py              # Pydantic models
│   ├── retrieval/
│   │   ├── __init__.py
│   │   ├── bm25_search.py       # BM25 implementation
│   │   ├── hybrid_search.py     # Hybrid fusion
│   │   └── vector_search.py     # Vector search
│   └── ui/
│       ├── __init__.py
│       └── main.py              # Streamlit application
├── demo.sh                      # One-click launcher
├── Makefile                     # Build automation
├── requirements.txt             # Python dependencies
└── start_servers.sh             # Server startup script
```

---

## Future Roadmap

### Planned Enhancements

| Enhancement | Priority | Effort | Description |
|-------------|----------|--------|-------------|
| **GPU Acceleration** | High | 2-4 hours | CUDA support for faster generation |
| **Batch Processing** | Medium | 4-6 hours | Process multiple inventions at once |
| **User Authentication** | Medium | 4-6 hours | Multi-user support with sessions |
| **USPTO API Integration** | Medium | 8-12 hours | Real-time patent database access |
| **Fine-tuned Model** | Low | 20+ hours | Domain-specific patent model |
| **Cloud Deployment** | Low | 8-12 hours | Optional AWS/GCP deployment |
| **PDF Export** | Low | 2-4 hours | Direct PDF generation |
| **Multi-language** | Low | 8-12 hours | Support for non-English patents |

### Version History

| Version | Date | Changes |
|---------|------|---------|
| 2.0.0 | Dec 12, 2024 | Performance optimizations, caching, streaming |
| 1.0.0 | Dec 9, 2024 | Initial RAG pipeline implementation |
| 0.5.0 | Dec 8, 2024 | Database and search integration |
| 0.1.0 | Dec 1, 2024 | Project initialization |

---

## Appendix

### Glossary

| Term | Definition |
|------|------------|
| **RAG** | Retrieval-Augmented Generation - combining retrieval with LLM generation |
| **BM25** | Best Matching 25 - probabilistic ranking function for text search |
| **LLM** | Large Language Model - AI model trained on text data |
| **USPTO** | United States Patent and Trademark Office |
| **Prior Art** | Existing patents or publications relevant to a new invention |
| **CPC** | Cooperative Patent Classification - patent categorization system |
| **Embeddings** | Dense vector representations of text for semantic search |

### References

1. Robertson, S., & Zaragoza, H. (2009). The Probabilistic Relevance Framework: BM25 and Beyond
2. Lewis, P., et al. (2020). Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks
3. USPTO Manual of Patent Examining Procedure (MPEP)
4. Ollama Documentation: https://ollama.ai/docs
5. FastAPI Documentation: https://fastapi.tiangolo.com
6. Streamlit Documentation: https://docs.streamlit.io

---

**Document Version**: 2.0.0  
**Authors**: Team 4 - Patent Partners  
**Course**: Capstone Project  
**Last Updated**: December 12, 2024

---

*This document is maintained as part of the Patent Partners Assistant project. For questions or contributions, please contact the development team.*
