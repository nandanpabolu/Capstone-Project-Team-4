#!/usr/bin/env python3
"""
Build the vector search index for semantic patent search.

This script:
1. Pulls the embedding model (nomic-embed-text) if not present
2. Generates embeddings for all patent chunks
3. Saves the vector index for fast retrieval

Usage:
    python scripts/build_vector_index.py

Requirements:
    - Ollama running (ollama serve)
    - Patent database populated
"""

import subprocess
import sys
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.patent_assistant.retrieval.vector_search import VectorSearcher
import requests


def check_ollama_running() -> bool:
    """Check if Ollama is running."""
    try:
        response = requests.get("http://localhost:11434/api/tags", timeout=5)
        return response.status_code == 200
    except:
        return False


def pull_embedding_model(model: str = "nomic-embed-text:latest") -> bool:
    """Pull the embedding model if not present."""
    print(f"📥 Checking/pulling embedding model: {model}")
    
    try:
        # Check if model exists
        response = requests.get("http://localhost:11434/api/tags", timeout=10)
        if response.status_code == 200:
            models = response.json().get("models", [])
            model_names = [m.get("name", "") for m in models]
            
            # Check if model already exists
            if model in model_names or model.split(":")[0] in [m.split(":")[0] for m in model_names]:
                print(f"  ✅ Model {model} already available")
                return True
        
        # Pull model
        print(f"  ⏳ Pulling {model}... (this may take a few minutes)")
        result = subprocess.run(
            ["ollama", "pull", model],
            capture_output=True,
            text=True,
            timeout=600  # 10 min timeout
        )
        
        if result.returncode == 0:
            print(f"  ✅ Successfully pulled {model}")
            return True
        else:
            print(f"  ❌ Failed to pull model: {result.stderr}")
            return False
            
    except subprocess.TimeoutExpired:
        print(f"  ❌ Timeout pulling model")
        return False
    except Exception as e:
        print(f"  ❌ Error: {e}")
        return False


def build_vector_index():
    """Main function to build vector index."""
    print("=" * 60)
    print("🔮 BUILDING VECTOR SEARCH INDEX")
    print("=" * 60)
    print()
    
    # Check Ollama
    if not check_ollama_running():
        print("❌ Ollama is not running!")
        print("   Start it with: ollama serve")
        sys.exit(1)
    
    print("✅ Ollama is running")
    
    # Pull embedding model
    if not pull_embedding_model():
        print()
        print("⚠️  Could not get embedding model.")
        print("   Try manually: ollama pull nomic-embed-text")
        sys.exit(1)
    
    print()
    
    # Build index
    print("🏗️  Building vector index...")
    print("   This will generate embeddings for all patent chunks.")
    print("   Estimated time: 2-5 minutes for 50 patents")
    print()
    
    searcher = VectorSearcher()
    searcher.build_index(batch_size=5)
    
    print()
    print("=" * 60)
    print("✅ VECTOR INDEX BUILD COMPLETE!")
    print("=" * 60)
    print()
    print("Your semantic search is now enabled!")
    print("The system will use both BM25 (keyword) and vector (semantic) search.")
    print()


if __name__ == "__main__":
    build_vector_index()


