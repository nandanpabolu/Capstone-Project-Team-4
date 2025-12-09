"""
BM25 keyword-based search for patent retrieval.

Uses rank-bm25 library for efficient BM25 ranking.
"""

import json
import sqlite3
from pathlib import Path
from typing import List, Dict, Any, Optional
import pickle

from rank_bm25 import BM25Okapi


class BM25Searcher:
    """BM25-based keyword search for patent chunks."""
    
    def __init__(self, db_path: str = None, index_path: str = None):
        """
        Initialize BM25 searcher.
        
        Args:
            db_path: Path to SQLite database
            index_path: Path to save/load BM25 index
        """
        if db_path is None:
            from config.settings import settings
            db_path = settings.db_path
        
        if index_path is None:
            from config.settings import settings
            index_path = Path(settings.bm25_index_path) / "bm25_index.pkl"
        
        self.db_path = db_path
        self.index_path = Path(index_path)
        self.bm25 = None
        self.chunks = []
        self.chunk_metadata = []
    
    def build_index(self) -> None:
        """Build BM25 index from database chunks."""
        print("📊 Building BM25 index from database...")
        
        # Load chunks from database
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT c.id, c.patent_id, c.section, c.chunk_text, c.char_start, c.char_end,
                       p.title, p.abstract, p.cpc_class, p.publication_date
                FROM chunks c
                JOIN patents p ON c.patent_id = p.patent_id
                ORDER BY c.id
            """)
            
            rows = cursor.fetchall()
            print(f"  Loaded {len(rows)} chunks from database")
        
        # Prepare corpus and metadata
        self.chunks = []
        self.chunk_metadata = []
        
        for row in rows:
            chunk_id, patent_id, section, text, char_start, char_end, title, abstract, cpc_class, pub_date = row
            
            # Tokenize (simple split for now)
            tokens = text.lower().split()
            self.chunks.append(tokens)
            
            # Store metadata
            self.chunk_metadata.append({
                "chunk_id": chunk_id,
                "patent_id": patent_id,
                "section": section,
                "text": text,
                "char_start": char_start,
                "char_end": char_end,
                "title": title,
                "abstract": abstract,
                "cpc_class": cpc_class,
                "publication_date": pub_date
            })
        
        # Build BM25 index
        print("  Building BM25 model...")
        self.bm25 = BM25Okapi(self.chunks)
        
        # Save index
        self.save_index()
        
        print(f"✅ BM25 index built with {len(self.chunks)} chunks")
    
    def save_index(self) -> None:
        """Save BM25 index to disk."""
        self.index_path.parent.mkdir(parents=True, exist_ok=True)
        
        index_data = {
            "bm25": self.bm25,
            "chunks": self.chunks,
            "metadata": self.chunk_metadata
        }
        
        with open(self.index_path, 'wb') as f:
            pickle.dump(index_data, f)
        
        print(f"💾 BM25 index saved to {self.index_path}")
    
    def load_index(self) -> bool:
        """
        Load BM25 index from disk.
        
        Returns:
            True if loaded successfully, False otherwise
        """
        if not self.index_path.exists():
            print(f"⚠️  BM25 index not found at {self.index_path}")
            return False
        
        try:
            with open(self.index_path, 'rb') as f:
                index_data = pickle.load(f)
            
            self.bm25 = index_data["bm25"]
            self.chunks = index_data["chunks"]
            self.chunk_metadata = index_data["metadata"]
            
            print(f"✅ BM25 index loaded ({len(self.chunks)} chunks)")
            return True
        except Exception as e:
            print(f"❌ Error loading BM25 index: {e}")
            return False
    
    def search(self, query: str, top_k: int = 10) -> List[Dict[str, Any]]:
        """
        Search for relevant chunks using BM25.
        
        Args:
            query: Search query
            top_k: Number of results to return
            
        Returns:
            List of search results with scores and metadata
        """
        if self.bm25 is None:
            if not self.load_index():
                raise ValueError("BM25 index not loaded. Call build_index() first.")
        
        # Tokenize query
        query_tokens = query.lower().split()
        
        # Get BM25 scores
        scores = self.bm25.get_scores(query_tokens)
        
        # Get top k indices
        top_indices = sorted(range(len(scores)), key=lambda i: scores[i], reverse=True)[:top_k]
        
        # Prepare results
        results = []
        for idx in top_indices:
            if scores[idx] > 0:  # Only return results with non-zero scores
                result = {
                    **self.chunk_metadata[idx],
                    "score": float(scores[idx]),
                    "rank": len(results) + 1
                }
                results.append(result)
        
        return results
    
    def get_chunk_by_id(self, chunk_id: int) -> Optional[Dict[str, Any]]:
        """Get a specific chunk by ID."""
        for metadata in self.chunk_metadata:
            if metadata["chunk_id"] == chunk_id:
                return metadata
        return None
    
    def get_chunks_by_patent(self, patent_id: str) -> List[Dict[str, Any]]:
        """Get all chunks for a specific patent."""
        return [m for m in self.chunk_metadata if m["patent_id"] == patent_id]

