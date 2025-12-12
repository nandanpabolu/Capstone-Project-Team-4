"""
FastAPI main application for Patent Partners Assistant.

Provides RESTful API endpoints for patent search, generation, and export.
Implements RAG (Retrieval-Augmented Generation) pipeline for patent analysis.

Optimizations:
- Response caching for search queries (5 min TTL)
- Database connection pooling
- Background index loading
- Request rate limiting (optional)
"""

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse, StreamingResponse
import time
import sys
from pathlib import Path
from typing import List, Dict, Any, Optional
import hashlib
import threading
from collections import OrderedDict
from contextlib import contextmanager

# Add project root to path
sys.path.append(str(Path(__file__).parent.parent.parent.parent))

from ..models.core import (
    SearchRequest,
    GenerateRequest,
    DraftOut,
    HealthResponse,
    ErrorResponse,
    ContextPack,
)
from ..generation import (
    generate_invention_memo,
    generate_patent_draft as gen_draft,
    export_memo_to_docx,
    export_draft_to_docx,
    check_ollama_available,
)
from ..generation.llm_client import get_ollama_client
from ..retrieval import HybridSearcher
from config.settings import settings
from loguru import logger
import os
import tempfile
import sqlite3


# =============================================================================
# CACHING SYSTEM
# =============================================================================

class LRUCache:
    """Thread-safe LRU cache with TTL support."""
    
    def __init__(self, max_size: int = 100, ttl_seconds: int = 300):
        self.max_size = max_size
        self.ttl = ttl_seconds
        self.cache: OrderedDict = OrderedDict()
        self.timestamps: Dict[str, float] = {}
        self.lock = threading.Lock()
        self.hits = 0
        self.misses = 0
    
    def _make_key(self, *args, **kwargs) -> str:
        """Create a cache key from arguments."""
        key_str = str(args) + str(sorted(kwargs.items()))
        return hashlib.md5(key_str.encode()).hexdigest()
    
    def get(self, key: str) -> Optional[Any]:
        """Get item from cache if exists and not expired."""
        with self.lock:
            if key not in self.cache:
                self.misses += 1
                return None
            
            # Check TTL
            if time.time() - self.timestamps[key] > self.ttl:
                del self.cache[key]
                del self.timestamps[key]
                self.misses += 1
                return None
            
            # Move to end (most recently used)
            self.cache.move_to_end(key)
            self.hits += 1
            return self.cache[key]
    
    def set(self, key: str, value: Any) -> None:
        """Set item in cache."""
        with self.lock:
            if key in self.cache:
                self.cache.move_to_end(key)
            else:
                if len(self.cache) >= self.max_size:
                    # Remove oldest item
                    oldest_key = next(iter(self.cache))
                    del self.cache[oldest_key]
                    del self.timestamps[oldest_key]
            
            self.cache[key] = value
            self.timestamps[key] = time.time()
    
    def clear(self) -> None:
        """Clear all cached items."""
        with self.lock:
            self.cache.clear()
            self.timestamps.clear()
    
    def stats(self) -> Dict[str, Any]:
        """Get cache statistics."""
        total = self.hits + self.misses
        hit_rate = (self.hits / total * 100) if total > 0 else 0
        return {
            "size": len(self.cache),
            "max_size": self.max_size,
            "hits": self.hits,
            "misses": self.misses,
            "hit_rate": f"{hit_rate:.1f}%",
            "ttl_seconds": self.ttl
        }


# Global caches
search_cache = LRUCache(max_size=100, ttl_seconds=300)  # 5 min TTL
rag_cache = LRUCache(max_size=50, ttl_seconds=300)


# =============================================================================
# DATABASE CONNECTION POOL
# =============================================================================

class DatabasePool:
    """Simple SQLite connection pool with thread safety."""
    
    def __init__(self, db_path: str, pool_size: int = 5):
        self.db_path = db_path
        self.pool_size = pool_size
        self.connections: List[sqlite3.Connection] = []
        self.lock = threading.Lock()
        self._initialize_pool()
    
    def _initialize_pool(self):
        """Pre-create connections."""
        for _ in range(self.pool_size):
            conn = sqlite3.connect(self.db_path, check_same_thread=False)
            conn.row_factory = sqlite3.Row  # Enable dict-like access
            self.connections.append(conn)
    
    @contextmanager
    def get_connection(self):
        """Get a connection from the pool."""
        conn = None
        with self.lock:
            if self.connections:
                conn = self.connections.pop()
        
        if conn is None:
            # Create new connection if pool is empty
            conn = sqlite3.connect(self.db_path, check_same_thread=False)
            conn.row_factory = sqlite3.Row
        
        try:
            yield conn
        finally:
            with self.lock:
                if len(self.connections) < self.pool_size:
                    self.connections.append(conn)
                else:
                    conn.close()
    
    def close_all(self):
        """Close all connections in the pool."""
        with self.lock:
            for conn in self.connections:
                conn.close()
            self.connections.clear()


# Global database pool
_db_pool: Optional[DatabasePool] = None

def get_db_pool() -> DatabasePool:
    """Get or initialize database pool."""
    global _db_pool
    if _db_pool is None:
        _db_pool = DatabasePool(settings.db_path)
    return _db_pool


# =============================================================================
# SEARCH INDEX (with background loading)
# =============================================================================

_searcher: Optional[HybridSearcher] = None
_searcher_lock = threading.Lock()
_searcher_ready = threading.Event()

def _load_searcher_background():
    """Load search indexes in background thread."""
    global _searcher
    try:
        logger.info("🔄 Loading search indexes in background...")
        searcher = HybridSearcher()
        searcher.load_indexes()
        with _searcher_lock:
            _searcher = searcher
        _searcher_ready.set()
        logger.info("✅ Search indexes loaded successfully")
    except Exception as e:
        logger.error(f"❌ Failed to load search indexes: {e}")
        _searcher_ready.set()  # Set anyway to prevent blocking

def get_searcher() -> HybridSearcher:
    """Get the hybrid searcher (waits for background load if needed)."""
    global _searcher
    
    # Wait for background loading to complete (max 30 seconds)
    if not _searcher_ready.wait(timeout=30):
        logger.warning("Search index loading timed out")
    
    with _searcher_lock:
        if _searcher is None:
            # Fallback: load synchronously
            _searcher = HybridSearcher()
            _searcher.load_indexes()
        return _searcher

# Initialize FastAPI app
app = FastAPI(
    title="Patent Partners Assistant API",
    description="""
## Patent Partners Assistant - RAG-Powered Patent Analysis

This API provides endpoints for:
- **Search**: Find similar patents using BM25/vector search
- **RAG Context**: Retrieve prior art for generation context
- **Memo Generation**: Generate invention disclosure memos with prior art analysis
- **Draft Generation**: Generate USPTO-compliant patent application drafts

### RAG Pipeline
```
Invention Description → Retrieve Prior Art → Generate with Context → Output + Citations
```
    """,
    version=settings.app_version,
    docs_url="/docs",  # Always enable docs for demo
    redoc_url="/redoc",
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Allow all origins for development
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Request logging middleware
@app.middleware("http")
async def log_requests(request: Request, call_next):
    """Log all incoming requests."""
    start_time = time.time()
    
    # Process request
    response = await call_next(request)
    
    # Log request details
    process_time = (time.time() - start_time) * 1000
    logger.info(f"{request.method} {request.url.path} - {response.status_code} ({process_time:.1f}ms)")
    
    return response


@app.get("/health", response_model=HealthResponse)
async def health_check():
    """Health check endpoint."""
    # Check Ollama availability
    ollama_available = check_ollama_available()
    
    return HealthResponse(
        status="healthy" if ollama_available else "degraded",
        version=settings.app_version,
        offline_mode=settings.is_offline,
    )


@app.post("/search")
async def search_patents(request: SearchRequest):
    """
    Search for relevant patents using hybrid BM25 + vector search.
    Returns deduplicated results grouped by patent.
    Results are cached for 5 minutes.
    """
    try:
        start_time = time.time()
        
        # Check cache first
        cache_key = search_cache._make_key(request.query, request.top_k)
        cached_result = search_cache.get(cache_key)
        if cached_result is not None:
            cached_result["cached"] = True
            cached_result["query_time_ms"] = (time.time() - start_time) * 1000
            return cached_result
        
        searcher = get_searcher()
        
        # Perform search (get more results for deduplication)
        raw_results = searcher.search(
            query=request.query,
            top_k=request.top_k * 3,  # Get more to allow deduplication
            method="hybrid"
        )
        
        # Deduplicate by patent_id, keeping highest score
        seen_patents = {}
        for result in raw_results:
            patent_id = result["patent_id"]
            if patent_id not in seen_patents or result["score"] > seen_patents[patent_id]["score"]:
                seen_patents[patent_id] = result
        
        # Sort by score and limit to top_k
        results = sorted(seen_patents.values(), key=lambda x: x["score"], reverse=True)[:request.top_k]
        
        query_time = (time.time() - start_time) * 1000
        
        response = {
            "results": results,
            "total_results": len(results),
            "query": request.query,
            "query_time_ms": query_time,
            "method": "hybrid",
            "cached": False
        }
        
        # Cache the result
        search_cache.set(cache_key, response)
        
        return response
    except Exception as e:
        logger.error(f"Search failed: {e}")
        raise HTTPException(status_code=500, detail=f"Search failed: {str(e)}")


@app.get("/stats")
async def get_database_stats():
    """Get database statistics including cache info."""
    try:
        db_pool = get_db_pool()
        with db_pool.get_connection() as conn:
            cursor = conn.cursor()
            
            cursor.execute("SELECT COUNT(*) FROM patents")
            patent_count = cursor.fetchone()[0]
            
            cursor.execute("SELECT COUNT(*) FROM chunks")
            chunk_count = cursor.fetchone()[0]
            
            cursor.execute("SELECT COUNT(DISTINCT section) FROM chunks")
            section_count = cursor.fetchone()[0]
            
            # Get sample patents
            cursor.execute("SELECT patent_id, title FROM patents LIMIT 5")
            sample_patents = [{"id": r[0], "title": r[1]} for r in cursor.fetchall()]
            
            return {
                "patents": patent_count,
                "chunks": chunk_count,
                "sections": section_count,
                "sample_patents": sample_patents,
                "cache": {
                    "search": search_cache.stats(),
                    "rag": rag_cache.stats()
                }
            }
    except Exception as e:
        logger.error(f"Stats failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/patents/{patent_id}")
async def get_patent(patent_id: str):
    """
    Get details for a specific patent.
    Uses connection pooling for better performance.
    """
    try:
        db_pool = get_db_pool()
        with db_pool.get_connection() as conn:
            cursor = conn.cursor()
            
            # Get patent details (including new schema fields)
            cursor.execute("""
                SELECT patent_id, title, abstract, publication_date,
                       cpc_class, inventor, assignee,
                       technicalfield, background, summary
                FROM patents
                WHERE patent_id = ?
            """, (patent_id,))
            
            row = cursor.fetchone()
            if not row:
                raise HTTPException(status_code=404, detail=f"Patent {patent_id} not found")
            
            patent = {
                "patent_id": row[0],
                "title": row[1],
                "abstract": row[2],
                "publication_date": row[3],
                "cpc_class": row[4],
                "inventor": row[5],
                "assignee": row[6],
                "technicalfield": row[7],
                "background": row[8],
                "summary": row[9],
            }
            
            # Get all document sections
            cursor.execute("""
                SELECT section, content FROM doc_text
                WHERE patent_id = ?
            """, (patent_id,))
            
            sections = {}
            for section_row in cursor.fetchall():
                sections[section_row[0]] = section_row[1]
            
            patent["sections"] = sections
            
            return patent
            
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error fetching patent: {e}")
        raise HTTPException(status_code=500, detail=f"Error fetching patent: {str(e)}")


@app.post("/rag/context")
async def get_rag_context(request: SearchRequest):
    """
    Get context passages for RAG (Retrieval-Augmented Generation).
    Results are cached for 5 minutes.
    """
    try:
        start_time = time.time()
        
        # Check cache first
        cache_key = rag_cache._make_key(request.query, request.top_k)
        cached_result = rag_cache.get(cache_key)
        if cached_result is not None:
            cached_result["cached"] = True
            cached_result["retrieval_time_ms"] = (time.time() - start_time) * 1000
            return cached_result
        
        searcher = get_searcher()
        
        # Get context for RAG
        context = searcher.get_patent_context(
            query=request.query,
            top_k=request.top_k
        )
        
        retrieval_time = (time.time() - start_time) * 1000
        
        response = {
            "query": context["query"],
            "chunks": context["chunks"],
            "patents": context["patents"],
            "num_results": context["num_results"],
            "num_patents": context["num_patents"],
            "retrieval_time_ms": retrieval_time,
            "cached": False
        }
        
        # Cache the result
        rag_cache.set(cache_key, response)
        
        return response
    except Exception as e:
        logger.error(f"RAG context retrieval failed: {e}")
        raise HTTPException(status_code=500, detail=f"RAG retrieval failed: {str(e)}")


@app.post("/generate/memo", response_model=DraftOut)
async def generate_memo_endpoint(request: GenerateRequest):
    """
    Generate an invention memo comparing the invention to prior art.
    Uses RAG context if prior art chunks are provided.
    """
    try:
        logger.info(f"Received memo generation request (RAG context: {len(request.context_chunks) if request.context_chunks else 0} chunks)")
        
        # Convert context_chunks to prior_art format if provided
        prior_art = []
        if request.context_chunks:
            for chunk in request.context_chunks:
                # Access as dict since context_chunks is List[Dict]
                prior_art.append({
                    "doc_id": chunk.get("patent_id", "Unknown"),
                    "text": chunk.get("text", ""),
                    "score": chunk.get("score", 0.0),
                    "metadata": {
                        "title": chunk.get("title", ""),
                        "section": chunk.get("section", ""),
                    }
                })
        
        # Generate memo
        result = generate_invention_memo(
            invention_description=request.invention_description,
            prior_art=prior_art,
            temperature=request.temperature,
            max_tokens=request.max_tokens,
            mode=request.mode,
        )
        
        logger.info("Memo generated successfully")
        
        return DraftOut(
            draft=result["memo_text"],
            citations=result["citations"],
            sections=["memo"],
            generation_time_ms=result["generation_time_ms"],
            model_used=result["model_used"],
        )
        
    except Exception as e:
        logger.error(f"Memo generation failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/generate/draft", response_model=DraftOut)
async def generate_draft_endpoint(request: GenerateRequest):
    """
    Generate a patent draft (abstract, summary, claims).
    Uses RAG context if prior art chunks are provided.
    """
    try:
        logger.info(f"Received draft generation request (RAG context: {len(request.context_chunks) if request.context_chunks else 0} chunks)")
        
        # Convert context_chunks to prior_art format if provided
        prior_art = []
        if request.context_chunks:
            for chunk in request.context_chunks:
                # Access as dict since context_chunks is List[Dict]
                prior_art.append({
                    "doc_id": chunk.get("patent_id", "Unknown"),
                    "text": chunk.get("text", ""),
                    "score": chunk.get("score", 0.0),
                    "metadata": {
                        "title": chunk.get("title", ""),
                        "section": chunk.get("section", ""),
                    }
                })
        
        # Generate draft
        result = gen_draft(
            invention_description=request.invention_description,
            prior_art=prior_art,
            temperature=request.temperature,
            max_tokens=request.max_tokens,
            mode=request.mode,
        )
        
        logger.info("Draft generated successfully")
        
        return DraftOut(
            draft=result["draft_text"],
            citations=result["citations"],
            sections=result["sections"],
            generation_time_ms=result["generation_time_ms"],
            model_used=result["model_used"],
        )
        
    except Exception as e:
        logger.error(f"Draft generation failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/generate/stream")
async def generate_stream_endpoint(request: GenerateRequest):
    """
    Stream generation for real-time output.
    Returns Server-Sent Events (SSE) with tokens as they're generated.
    """
    async def generate():
        try:
            client = get_ollama_client()
            
            # Build prompt (simplified for streaming)
            prompt = f"""Generate a patent memo for the following invention:

{request.invention_description}

Provide a clear, concise analysis."""
            
            # Stream tokens
            for token in client.generate_stream(
                prompt=prompt,
                temperature=request.temperature,
                max_tokens=request.max_tokens,
                timeout=300,
            ):
                # SSE format
                yield f"data: {json.dumps({'token': token})}\n\n"
            
            # Send done signal
            yield f"data: {json.dumps({'done': True})}\n\n"
            
        except Exception as e:
            logger.error(f"Streaming generation failed: {e}")
            yield f"data: {json.dumps({'error': str(e)})}\n\n"
    
    return StreamingResponse(
        generate(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
        }
    )


@app.post("/export/docx")
async def export_document(request: dict):
    """
    Export generated content to DOCX format.
    """
    try:
        logger.info("Received DOCX export request")
        
        # Extract required fields
        content = request.get("content")
        doc_type = request.get("type", "memo")  # "memo" or "draft"
        title = request.get("title", "Patent Document")
        citations = request.get("citations", [])
        
        if not content:
            raise HTTPException(status_code=400, detail="Content is required")
        
        # Create temporary file
        temp_dir = tempfile.gettempdir()
        filename = f"{doc_type}_{int(time.time())}.docx"
        output_path = os.path.join(temp_dir, filename)
        
        # Export based on type
        if doc_type == "memo":
            file_path = export_memo_to_docx(
                memo_text=content,
                citations=citations,
                output_path=output_path,
                invention_title=title,
            )
        else:  # draft
            file_path = export_draft_to_docx(
                draft_text=content,
                citations=citations,
                output_path=output_path,
                patent_title=title,
            )
        
        logger.info(f"Document exported to {file_path}")
        
        # Return file
        return FileResponse(
            path=file_path,
            filename=filename,
            media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"DOCX export failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    """Global exception handler - returns proper JSON response."""
    logger.error(f"Unhandled exception: {exc}")
    return JSONResponse(
        status_code=500,
        content={
            "error": str(exc),
            "detail": "An unexpected error occurred. Check server logs for details.",
            "path": str(request.url.path)
        }
    )


@app.post("/cache/clear")
async def clear_cache():
    """Clear all caches."""
    search_cache.clear()
    rag_cache.clear()
    logger.info("🗑️ All caches cleared")
    return {"status": "cleared", "message": "All caches have been cleared"}


@app.get("/cache/stats")
async def get_cache_stats():
    """Get cache statistics."""
    return {
        "search_cache": search_cache.stats(),
        "rag_cache": rag_cache.stats()
    }


# Startup event
@app.on_event("startup")
async def startup_event():
    """Initialize resources on startup."""
    logger.info("=" * 60)
    logger.info("Patent Partners Assistant API Starting...")
    logger.info(f"Version: {settings.app_version}")
    logger.info(f"Debug Mode: {settings.debug}")
    logger.info("=" * 60)
    
    # Initialize database pool
    try:
        get_db_pool()
        logger.info("✅ Database connection pool initialized")
    except Exception as e:
        logger.warning(f"⚠️ Database pool failed: {e}")
    
    # Load searcher in background thread for faster startup
    threading.Thread(target=_load_searcher_background, daemon=True).start()
    logger.info("🔄 Search indexes loading in background...")
    
    # Check Ollama
    if check_ollama_available():
        logger.info("✅ Ollama LLM available")
    else:
        logger.warning("⚠️ Ollama not available - generation will fail")
    
    logger.info("=" * 60)
    logger.info("API Ready! Docs: http://localhost:8000/docs")
    logger.info("=" * 60)


@app.on_event("shutdown")
async def shutdown_event():
    """Cleanup on shutdown."""
    logger.info("Shutting down...")
    
    # Close database pool
    if _db_pool is not None:
        _db_pool.close_all()
        logger.info("Database connections closed")
    
    logger.info("Shutdown complete")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "main:app",
        host=settings.api_host,
        port=settings.api_port,
        reload=settings.debug,
    )
