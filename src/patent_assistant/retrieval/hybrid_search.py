"""
Hybrid search combining BM25 and vector search.

Uses z-score normalization and weighted fusion.
"""

from typing import List, Dict, Any
import numpy as np

from .bm25_search import BM25Searcher
from .vector_search import VectorSearcher


class HybridSearcher:
    """Hybrid searcher combining BM25 and vector search."""
    
    def __init__(self, db_path: str = None, bm25_weight: float = 0.5):
        """
        Initialize hybrid searcher.
        
        Args:
            db_path: Path to SQLite database
            bm25_weight: Weight for BM25 scores (0.0 to 1.0)
                        vector_weight = 1.0 - bm25_weight
        """
        self.bm25_searcher = BM25Searcher(db_path=db_path)
        self.vector_searcher = VectorSearcher(db_path=db_path)
        self.bm25_weight = bm25_weight
        self.vector_weight = 1.0 - bm25_weight
        self.vector_available = False
    
    def load_indexes(self) -> bool:
        """
        Load both BM25 and vector indexes.
        
        Returns:
            True if at least BM25 loaded successfully
        """
        bm25_loaded = self.bm25_searcher.load_index()
        vector_loaded = self.vector_searcher.load_index()
        
        self.vector_available = vector_loaded
        
        if not bm25_loaded:
            print("⚠️  BM25 index not found. Run 'make index-bm25' to build it.")
            return False
        
        if not vector_loaded:
            print("ℹ️  Vector index not available. Using BM25-only search.")
        
        return True
    
    @staticmethod
    def normalize_scores(scores: List[float]) -> List[float]:
        """
        Normalize scores using z-score normalization.
        
        Args:
            scores: List of scores
            
        Returns:
            Normalized scores
        """
        if not scores or len(scores) == 1:
            return scores
        
        scores_array = np.array(scores)
        mean = np.mean(scores_array)
        std = np.std(scores_array)
        
        if std == 0:
            return [0.0] * len(scores)
        
        normalized = (scores_array - mean) / std
        return normalized.tolist()
    
    def fuse_results(
        self,
        bm25_results: List[Dict[str, Any]],
        vector_results: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        """
        Fuse BM25 and vector search results using weighted z-score fusion.
        
        Args:
            bm25_results: Results from BM25 search
            vector_results: Results from vector search
            
        Returns:
            Fused and ranked results
        """
        # Normalize BM25 scores
        bm25_scores = [r["score"] for r in bm25_results]
        bm25_normalized = self.normalize_scores(bm25_scores)
        
        # Normalize vector scores
        vector_scores = [r["score"] for r in vector_results]
        vector_normalized = self.normalize_scores(vector_scores)
        
        # Create score lookup for both methods
        bm25_score_map = {}
        for result, norm_score in zip(bm25_results, bm25_normalized):
            chunk_id = result["chunk_id"]
            bm25_score_map[chunk_id] = {
                "score": norm_score,
                "metadata": result
            }
        
        vector_score_map = {}
        for result, norm_score in zip(vector_results, vector_normalized):
            chunk_id = result["chunk_id"]
            vector_score_map[chunk_id] = {
                "score": norm_score,
                "metadata": result
            }
        
        # Combine scores
        all_chunk_ids = set(bm25_score_map.keys()) | set(vector_score_map.keys())
        
        fused_results = []
        for chunk_id in all_chunk_ids:
            bm25_score = bm25_score_map.get(chunk_id, {}).get("score", 0.0)
            vector_score = vector_score_map.get(chunk_id, {}).get("score", 0.0)
            
            # Weighted fusion
            fused_score = (self.bm25_weight * bm25_score + 
                          self.vector_weight * vector_score)
            
            # Get metadata (prefer BM25 if available)
            metadata = (bm25_score_map.get(chunk_id, {}).get("metadata") or
                       vector_score_map.get(chunk_id, {}).get("metadata"))
            
            if metadata:
                result = {
                    **metadata,
                    "score": float(fused_score),
                    "bm25_score": float(bm25_score),
                    "vector_score": float(vector_score)
                }
                fused_results.append(result)
        
        # Sort by fused score
        fused_results.sort(key=lambda x: x["score"], reverse=True)
        
        # Add ranks
        for i, result in enumerate(fused_results):
            result["rank"] = i + 1
        
        return fused_results
    
    def search(
        self,
        query: str,
        top_k: int = 24,
        method: str = "hybrid"
    ) -> List[Dict[str, Any]]:
        """
        Search using specified method.
        
        Args:
            query: Search query
            top_k: Number of results to return
            method: Search method - "hybrid", "bm25", or "vector"
            
        Returns:
            Search results
        """
        if method == "bm25":
            # BM25 only
            return self.bm25_searcher.search(query, top_k=top_k)
        
        elif method == "vector":
            # Vector only
            return self.vector_searcher.search(query, top_k=top_k)
        
        else:  # hybrid
            # Get BM25 results
            bm25_results = self.bm25_searcher.search(query, top_k=top_k*2)
            
            # If vector search is not available, just use BM25
            if not self.vector_available:
                return bm25_results[:top_k]
            
            # Get vector results
            vector_results = self.vector_searcher.search(query, top_k=top_k*2)
            
            # Fuse results
            fused_results = self.fuse_results(bm25_results, vector_results)
            
            # Return top k
            return fused_results[:top_k]
    
    def get_patent_context(
        self,
        query: str,
        top_k: int = 24
    ) -> Dict[str, Any]:
        """
        Get context chunks for RAG (Retrieval-Augmented Generation).
        
        Args:
            query: Search query (invention description)
            top_k: Number of chunks to return
            
        Returns:
            Dictionary with chunks and metadata
        """
        results = self.search(query, top_k=top_k, method="hybrid")
        
        # Group by patent
        patents_map = {}
        for result in results:
            patent_id = result["patent_id"]
            if patent_id not in patents_map:
                patents_map[patent_id] = {
                    "patent_id": patent_id,
                    "title": result["title"],
                    "abstract": result["abstract"],
                    "cpc_class": result["cpc_class"],
                    "publication_date": result["publication_date"],
                    "chunks": []
                }
            
            patents_map[patent_id]["chunks"].append({
                "section": result["section"],
                "text": result["text"],
                "score": result["score"]
            })
        
        return {
            "query": query,
            "num_results": len(results),
            "num_patents": len(patents_map),
            "chunks": results,
            "patents": list(patents_map.values())
        }

