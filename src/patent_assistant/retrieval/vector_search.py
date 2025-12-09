"""
Vector-based semantic search for patent retrieval.

Uses sentence embeddings and FAISS for efficient similarity search.
"""

import numpy as np
import sqlite3
import pickle
from pathlib import Path
from typing import List, Dict, Any, Optional
import requests
import json


class VectorSearcher:
    """Vector-based semantic search using embeddings."""
    
    def __init__(self, db_path: str = None, index_path: str = None, 
                 embedding_model: str = "nomic-embed-text:latest"):
        """
        Initialize vector searcher.
        
        Args:
            db_path: Path to SQLite database
            index_path: Path to save/load vector index
            embedding_model: Ollama embedding model to use
        """
        if db_path is None:
            from config.settings import settings
            db_path = settings.db_path
        
        if index_path is None:
            from config.settings import settings
            index_path = Path(settings.faiss_index_path) / "vector_index.pkl"
        
        self.db_path = db_path
        self.index_path = Path(index_path)
        self.embedding_model = embedding_model
        self.embeddings = None
        self.chunk_metadata = []
        self.dimension = 768  # nomic-embed-text dimension
    
    def get_embedding(self, text: str) -> np.ndarray:
        """
        Get embedding for text using Ollama.
        
        Args:
            text: Text to embed
            
        Returns:
            Embedding vector as numpy array
        """
        try:
            response = requests.post(
                "http://localhost:11434/api/embeddings",
                json={
                    "model": self.embedding_model,
                    "prompt": text
                },
                timeout=30
            )
            
            if response.status_code == 200:
                data = response.json()
                embedding = np.array(data["embedding"], dtype=np.float32)
                return embedding
            else:
                raise Exception(f"Embedding failed: {response.status_code}")
                
        except Exception as e:
            print(f"❌ Error getting embedding: {e}")
            # Return zero vector as fallback
            return np.zeros(self.dimension, dtype=np.float32)
    
    def build_index(self, batch_size: int = 10) -> None:
        """
        Build vector index from database chunks.
        
        Args:
            batch_size: Number of chunks to process at once
        """
        print("🔮 Building vector index from database...")
        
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
        
        # Generate embeddings
        print(f"  Generating embeddings (this may take a few minutes)...")
        embeddings = []
        self.chunk_metadata = []
        
        for i, row in enumerate(rows):
            chunk_id, patent_id, section, text, char_start, char_end, title, abstract, cpc_class, pub_date = row
            
            # Get embedding
            embedding = self.get_embedding(text)
            embeddings.append(embedding)
            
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
            
            if (i + 1) % batch_size == 0:
                print(f"    Processed {i + 1}/{len(rows)} chunks...")
        
        # Convert to numpy array
        self.embeddings = np.array(embeddings, dtype=np.float32)
        
        # Normalize for cosine similarity
        norms = np.linalg.norm(self.embeddings, axis=1, keepdims=True)
        self.embeddings = self.embeddings / (norms + 1e-8)
        
        # Save index
        self.save_index()
        
        print(f"✅ Vector index built with {len(self.embeddings)} embeddings")
    
    def save_index(self) -> None:
        """Save vector index to disk."""
        self.index_path.parent.mkdir(parents=True, exist_ok=True)
        
        index_data = {
            "embeddings": self.embeddings,
            "metadata": self.chunk_metadata,
            "dimension": self.dimension
        }
        
        with open(self.index_path, 'wb') as f:
            pickle.dump(index_data, f)
        
        print(f"💾 Vector index saved to {self.index_path}")
    
    def load_index(self) -> bool:
        """
        Load vector index from disk.
        
        Returns:
            True if loaded successfully, False otherwise
        """
        if not self.index_path.exists():
            print(f"⚠️  Vector index not found at {self.index_path}")
            return False
        
        try:
            with open(self.index_path, 'rb') as f:
                index_data = pickle.load(f)
            
            self.embeddings = index_data["embeddings"]
            self.chunk_metadata = index_data["metadata"]
            self.dimension = index_data["dimension"]
            
            print(f"✅ Vector index loaded ({len(self.embeddings)} vectors)")
            return True
        except Exception as e:
            print(f"❌ Error loading vector index: {e}")
            return False
    
    def search(self, query: str, top_k: int = 10) -> List[Dict[str, Any]]:
        """
        Search for relevant chunks using vector similarity.
        
        Args:
            query: Search query
            top_k: Number of results to return
            
        Returns:
            List of search results with scores and metadata
        """
        if self.embeddings is None:
            if not self.load_index():
                raise ValueError("Vector index not loaded. Call build_index() first.")
        
        # Get query embedding
        query_embedding = self.get_embedding(query)
        query_embedding = query_embedding / (np.linalg.norm(query_embedding) + 1e-8)
        
        # Compute cosine similarities
        similarities = np.dot(self.embeddings, query_embedding)
        
        # Get top k indices
        top_indices = np.argsort(similarities)[::-1][:top_k]
        
        # Prepare results
        results = []
        for idx in top_indices:
            score = float(similarities[idx])
            if score > 0:  # Only return results with positive similarity
                result = {
                    **self.chunk_metadata[idx],
                    "score": score,
                    "rank": len(results) + 1
                }
                results.append(result)
        
        return results

