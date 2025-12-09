#!/usr/bin/env python3
"""
Build search indexes for patent retrieval.

Builds both BM25 (keyword) and vector (semantic) indexes.
"""

import sys
from pathlib import Path

# Add project root to path
sys.path.append(str(Path(__file__).parent.parent))

from src.patent_assistant.retrieval import BM25Searcher, HybridSearcher
from src.patent_assistant.retrieval.vector_search import VectorSearcher
from config.settings import settings


def build_bm25_index():
    """Build BM25 keyword search index."""
    print("=" * 80)
    print("BUILDING BM25 INDEX")
    print("=" * 80)
    print()
    
    searcher = BM25Searcher()
    searcher.build_index()
    
    print()


def build_vector_index():
    """Build vector semantic search index."""
    print("=" * 80)
    print("BUILDING VECTOR INDEX")
    print("=" * 80)
    print()
    
    print("⚠️  This will take several minutes as it generates embeddings...")
    print("   Each chunk is sent to Ollama for embedding generation.")
    print()
    
    searcher = VectorSearcher()
    searcher.build_index(batch_size=10)
    
    print()


def main():
    """Build all search indexes."""
    import argparse
    
    parser = argparse.ArgumentParser(description="Build search indexes")
    parser.add_argument("--bm25-only", action="store_true", help="Build only BM25 index")
    parser.add_argument("--vector-only", action="store_true", help="Build only vector index")
    
    args = parser.parse_args()
    
    print()
    print("=" * 80)
    print("SEARCH INDEX BUILDER")
    print("=" * 80)
    print()
    
    # Check if database exists
    if not Path(settings.db_path).exists():
        print("❌ Database not found!")
        print(f"   Expected: {settings.db_path}")
        print()
        print("Generate data first:")
        print("  make data")
        sys.exit(1)
    
    print(f"📊 Database: {settings.db_path}")
    print(f"📁 BM25 Index: {settings.bm25_index_path}")
    print(f"📁 Vector Index: {settings.faiss_index_path}")
    print()
    
    if args.bm25_only:
        build_bm25_index()
    elif args.vector_only:
        build_vector_index()
    else:
        # Build both
        build_bm25_index()
        build_vector_index()
    
    print("=" * 80)
    print("INDEX BUILDING COMPLETE")
    print("=" * 80)
    print()
    print("✅ Search indexes are ready!")
    print()
    print("Test the search:")
    print("  python -c \"from src.patent_assistant.retrieval import HybridSearcher; s = HybridSearcher(); s.load_indexes(); print(s.search('machine learning', top_k=5))\"")
    print()


if __name__ == "__main__":
    main()

