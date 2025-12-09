#!/usr/bin/env python3
"""
Inspect the patent database and show statistics and sample data.
"""

import sqlite3
import sys
from pathlib import Path

# Add project root to path
sys.path.append(str(Path(__file__).parent.parent))

from config.settings import settings


def inspect_database(db_path: str = None):
    """Inspect the patent database and show statistics."""
    if db_path is None:
        db_path = settings.db_path
    
    if not Path(db_path).exists():
        print(f"❌ Database not found: {db_path}")
        print("\nGenerate and load data first:")
        print("  python scripts/generate_synthetic_patents.py -n 100")
        print("  python scripts/load_patents_to_db.py")
        return
    
    print("=" * 80)
    print("PATENT DATABASE INSPECTION")
    print("=" * 80)
    print(f"Database: {db_path}")
    print()
    
    with sqlite3.connect(db_path) as conn:
        cursor = conn.cursor()
        
        # Overall statistics
        print("📊 OVERALL STATISTICS")
        print("-" * 80)
        
        cursor.execute("SELECT COUNT(*) FROM patents")
        print(f"Total Patents:    {cursor.fetchone()[0]:,}")
        
        cursor.execute("SELECT COUNT(*) FROM doc_text")
        print(f"Total Documents:  {cursor.fetchone()[0]:,}")
        
        cursor.execute("SELECT COUNT(*) FROM chunks")
        print(f"Total Chunks:     {cursor.fetchone()[0]:,}")
        
        # Date range
        cursor.execute("SELECT MIN(publication_date), MAX(publication_date) FROM patents")
        min_date, max_date = cursor.fetchone()
        print(f"Date Range:       {min_date} to {max_date}")
        
        # CPC classes
        cursor.execute("SELECT COUNT(DISTINCT cpc_class) FROM patents")
        print(f"CPC Classes:      {cursor.fetchone()[0]}")
        
        # Assignees
        cursor.execute("SELECT COUNT(DISTINCT assignee) FROM patents")
        print(f"Unique Assignees: {cursor.fetchone()[0]}")
        
        print()
        
        # Sample patents
        print("📄 SAMPLE PATENTS")
        print("-" * 80)
        
        cursor.execute("""
            SELECT patent_id, title, cpc_class, publication_date
            FROM patents
            ORDER BY RANDOM()
            LIMIT 5
        """)
        
        for i, (patent_id, title, cpc_class, pub_date) in enumerate(cursor.fetchall(), 1):
            print(f"\n{i}. {patent_id} ({pub_date})")
            print(f"   Class: {cpc_class}")
            print(f"   Title: {title[:80]}...")
        
        print()
        
        # CPC class distribution
        print("📈 TOP CPC CLASSES")
        print("-" * 80)
        
        cursor.execute("""
            SELECT cpc_class, COUNT(*) as count
            FROM patents
            GROUP BY cpc_class
            ORDER BY count DESC
            LIMIT 10
        """)
        
        for cpc_class, count in cursor.fetchall():
            print(f"  {cpc_class}: {count} patents")
        
        print()
        
        # Top assignees
        print("🏢 TOP ASSIGNEES")
        print("-" * 80)
        
        cursor.execute("""
            SELECT assignee, COUNT(*) as count
            FROM patents
            GROUP BY assignee
            ORDER BY count DESC
            LIMIT 10
        """)
        
        for assignee, count in cursor.fetchall():
            print(f"  {assignee}: {count} patents")
        
        print()
        
        # Sample abstract
        print("📝 SAMPLE ABSTRACT")
        print("-" * 80)
        
        cursor.execute("""
            SELECT p.patent_id, p.title, p.abstract
            FROM patents p
            ORDER BY RANDOM()
            LIMIT 1
        """)
        
        patent_id, title, abstract = cursor.fetchone()
        print(f"Patent: {patent_id}")
        print(f"Title:  {title}")
        print(f"\nAbstract:")
        print(abstract[:300] + "...")
        
        print()
        
        # Chunk statistics
        print("🔍 CHUNK STATISTICS")
        print("-" * 80)
        
        cursor.execute("""
            SELECT section, COUNT(*) as count, AVG(token_count) as avg_tokens
            FROM chunks
            GROUP BY section
        """)
        
        for section, count, avg_tokens in cursor.fetchall():
            print(f"  {section:15s}: {count:4d} chunks, avg {avg_tokens:.0f} tokens")
        
        print()
        print("=" * 80)
        print(f"✅ Database inspection complete!")
        print("=" * 80)
        print()


if __name__ == "__main__":
    inspect_database()

