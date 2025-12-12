#!/usr/bin/env python3
"""
Load patents from MySQL SQL dump file into SQLite database.

This script parses the MySQL INSERT statements and loads patents into our SQLite DB.
"""

import re
import sqlite3
import sys
from pathlib import Path
from typing import List, Dict, Any

# Add project root to path
sys.path.append(str(Path(__file__).parent.parent))

from config.settings import settings


def parse_mysql_sql(sql_file_path: str) -> List[Dict[str, Any]]:
    """
    Parse MySQL SQL file and extract patent data from INSERT statements.
    
    Args:
        sql_file_path: Path to the SQL file
        
    Returns:
        List of patent dictionaries
    """
    print(f"📖 Reading SQL file: {sql_file_path}")
    
    with open(sql_file_path, 'r', encoding='utf-8') as f:
        content = f.read()
    
    patents = []
    
    # Pattern to match INSERT INTO patents VALUES statements
    # The SQL has multi-line INSERT statements with VALUES (...)
    insert_pattern = r"INSERT INTO patents \(title, doc_date, model, file_name, technicalfield, background, summary\)\s*VALUES\s*\(\s*'((?:[^']|'')*)',\s*'(\d{4}-\d{2}-\d{2})',\s*'([^']*)',\s*'([^']*)',\s*'((?:[^']|'')*)',\s*'((?:[^']|'')*)',\s*'((?:[^']|'')*)'\s*\);"
    
    matches = re.findall(insert_pattern, content, re.DOTALL)
    
    for i, match in enumerate(matches):
        title, doc_date, model, file_name, technicalfield, background, summary = match
        
        # Unescape SQL single quotes
        title = title.replace("''", "'")
        technicalfield = technicalfield.replace("''", "'")
        background = background.replace("''", "'")
        summary = summary.replace("''", "'")
        
        # Generate a patent ID from file_name
        patent_num = file_name.replace("synthetic_patent_", "").replace(".txt", "")
        patent_id = f"US2025{patent_num.zfill(4)}"
        
        patent = {
            "patent_id": patent_id,
            "title": title,
            "abstract": technicalfield,  # Use technicalfield as abstract
            "publication_date": doc_date,
            "technicalfield": technicalfield,
            "background": background,
            "summary": summary,
            "model": model,
            "cpc_class": "G06N",  # AI/ML class
            "inventor": "AI Research Team",
            "assignee": "Research Institute"
        }
        
        patents.append(patent)
        
    print(f"✅ Parsed {len(patents)} patents from SQL file")
    return patents


def create_enhanced_schema(db_path: str) -> None:
    """Create enhanced database schema."""
    print(f"📊 Creating database schema at {db_path}")
    
    Path(db_path).parent.mkdir(parents=True, exist_ok=True)
    
    with sqlite3.connect(db_path) as conn:
        cursor = conn.cursor()
        
        # Drop existing tables
        cursor.execute("DROP TABLE IF EXISTS chunks")
        cursor.execute("DROP TABLE IF EXISTS doc_text")
        cursor.execute("DROP TABLE IF EXISTS patents")
        
        # Create enhanced patents table
        cursor.execute("""
            CREATE TABLE patents (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                patent_id TEXT UNIQUE NOT NULL,
                title TEXT NOT NULL,
                abstract TEXT,
                publication_date DATE,
                cpc_class TEXT,
                inventor TEXT,
                assignee TEXT,
                technicalfield TEXT,
                background TEXT,
                summary TEXT,
                model TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        # Create doc_text table for full sections
        cursor.execute("""
            CREATE TABLE doc_text (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                patent_id TEXT NOT NULL,
                section TEXT NOT NULL,
                content TEXT NOT NULL,
                char_start INTEGER NOT NULL,
                char_end INTEGER NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (patent_id) REFERENCES patents(patent_id)
            )
        """)
        
        # Create chunks table for search
        cursor.execute("""
            CREATE TABLE chunks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                patent_id TEXT NOT NULL,
                section TEXT NOT NULL,
                chunk_text TEXT NOT NULL,
                char_start INTEGER NOT NULL,
                char_end INTEGER NOT NULL,
                token_count INTEGER NOT NULL,
                embedding_id INTEGER,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (patent_id) REFERENCES patents(patent_id)
            )
        """)
        
        # Create indexes
        cursor.execute("CREATE INDEX idx_patents_patent_id ON patents(patent_id)")
        cursor.execute("CREATE INDEX idx_doc_text_patent_id ON doc_text(patent_id)")
        cursor.execute("CREATE INDEX idx_chunks_patent_id ON chunks(patent_id)")
        cursor.execute("CREATE INDEX idx_chunks_section ON chunks(section)")
        
        conn.commit()
        print("✅ Database schema created")


def create_chunks(text: str, chunk_size: int = 512, overlap: int = 128) -> List[tuple]:
    """Split text into overlapping chunks."""
    chunks = []
    start = 0
    
    while start < len(text):
        end = min(start + chunk_size, len(text))
        chunk_text = text[start:end]
        
        # Approximate token count
        token_count = len(chunk_text) // 4
        
        chunks.append((chunk_text, start, end, token_count))
        start += (chunk_size - overlap)
    
    return chunks


def load_patents_to_db(patents: List[Dict[str, Any]], db_path: str) -> None:
    """Load patents into the database."""
    print(f"💾 Loading {len(patents)} patents into database...")
    
    with sqlite3.connect(db_path) as conn:
        cursor = conn.cursor()
        
        for i, patent in enumerate(patents, 1):
            # Insert patent record
            cursor.execute("""
                INSERT INTO patents (
                    patent_id, title, abstract, publication_date,
                    cpc_class, inventor, assignee,
                    technicalfield, background, summary, model
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                patent['patent_id'],
                patent['title'],
                patent['abstract'],
                patent['publication_date'],
                patent['cpc_class'],
                patent['inventor'],
                patent['assignee'],
                patent['technicalfield'],
                patent['background'],
                patent['summary'],
                patent['model']
            ))
            
            # Insert doc sections
            sections = [
                ('technicalfield', patent['technicalfield']),
                ('background', patent['background']),
                ('summary', patent['summary'])
            ]
            
            for section_name, content in sections:
                if content:
                    cursor.execute("""
                        INSERT INTO doc_text (patent_id, section, content, char_start, char_end)
                        VALUES (?, ?, ?, ?, ?)
                    """, (patent['patent_id'], section_name, content, 0, len(content)))
                    
                    # Create chunks for this section
                    chunks = create_chunks(content)
                    for chunk_text, char_start, char_end, token_count in chunks:
                        cursor.execute("""
                            INSERT INTO chunks (
                                patent_id, section, chunk_text,
                                char_start, char_end, token_count
                            ) VALUES (?, ?, ?, ?, ?, ?)
                        """, (
                            patent['patent_id'],
                            section_name,
                            chunk_text,
                            char_start,
                            char_end,
                            token_count
                        ))
            
            if i % 10 == 0:
                print(f"  Loaded {i}/{len(patents)} patents...")
                conn.commit()
        
        conn.commit()
        
        # Print stats
        cursor.execute("SELECT COUNT(*) FROM patents")
        patent_count = cursor.fetchone()[0]
        
        cursor.execute("SELECT COUNT(*) FROM doc_text")
        doc_count = cursor.fetchone()[0]
        
        cursor.execute("SELECT COUNT(*) FROM chunks")
        chunk_count = cursor.fetchone()[0]
        
        print()
        print("=" * 60)
        print("DATABASE STATISTICS")
        print("=" * 60)
        print(f"Patents:    {patent_count:,}")
        print(f"Documents:  {doc_count:,}")
        print(f"Chunks:     {chunk_count:,}")
        print()
        print("✅ Database populated successfully!")


def build_search_index(db_path: str) -> None:
    """Build BM25 search index."""
    print()
    print("🔍 Building search index...")
    
    try:
        from src.patent_assistant.retrieval import BM25Searcher
        
        searcher = BM25Searcher(db_path=db_path)
        searcher.build_index()
        print("✅ Search index built successfully!")
    except Exception as e:
        print(f"⚠️ Could not build search index: {e}")
        print("   You can build it manually with: make index-bm25")


def main():
    import argparse
    
    parser = argparse.ArgumentParser(description="Load patents from MySQL SQL file")
    parser.add_argument("-i", "--input", type=str, required=True,
                       help="Path to MySQL SQL dump file")
    parser.add_argument("-d", "--database", type=str, default=None,
                       help="Output SQLite database path")
    parser.add_argument("--no-index", action="store_true",
                       help="Skip building search index")
    
    args = parser.parse_args()
    
    db_path = args.database or settings.db_path
    
    print()
    print("=" * 60)
    print("MYSQL TO SQLITE PATENT LOADER")
    print("=" * 60)
    print()
    
    # Check input file exists
    if not Path(args.input).exists():
        print(f"❌ Error: File not found: {args.input}")
        sys.exit(1)
    
    # Parse SQL file
    patents = parse_mysql_sql(args.input)
    
    if not patents:
        print("❌ No patents found in SQL file!")
        sys.exit(1)
    
    # Create schema and load data
    create_enhanced_schema(db_path)
    load_patents_to_db(patents, db_path)
    
    # Build search index
    if not args.no_index:
        build_search_index(db_path)
    
    print()
    print("=" * 60)
    print("🎉 DONE! Your patent database is ready.")
    print("=" * 60)
    print(f"Database: {db_path}")
    print()
    print("Next steps:")
    print("  1. Start the servers: make start")
    print("  2. Open Streamlit UI: http://localhost:8501")
    print("  3. Try 'Prior Art Search' with: federated learning")
    print()


if __name__ == "__main__":
    main()


