# Patent Data Directory

This directory contains patent data for the Patent Partners Assistant system.

## Directory Structure

```
data/
├── raw/                          # Original data sources
│   └── synthetic_patents.json    # Generated synthetic patent data
├── processed/                    # Processed and indexed data
│   ├── patents.db               # SQLite database with patents
│   └── backups/                 # Database backups
└── exports/                     # Generated documents (DOCX, PDF)
```

## Synthetic Patent Data

### Overview

The system currently uses **100 synthetic patents** for development and testing purposes. These patents are realistic but fictional, generated to simulate USPTO patent data.

### Statistics

- **Total Patents**: 100
- **Date Range**: 2015-2024
- **CPC Classes**: 24 different technology classifications
- **Assignees**: 18 different companies
- **Total Chunks**: 733 searchable text chunks
- **Avg Claims**: 20 per patent

### Database Schema

The SQLite database (`processed/patents.db`) contains:

**patents table**:
- `patent_id` - US patent number (e.g., US10000000)
- `title` - Patent title
- `abstract` - Technical abstract
- `publication_date` - Publication date
- `cpc_class` - CPC classification code
- `inventor` - Inventor name(s)
- `assignee` - Assignee company

**doc_text table**:
- Full text of patent sections (abstract, claims, etc.)

**chunks table**:
- Text chunks for search and retrieval (512 chars with 128 overlap)
- Token counts for each chunk
- Section references

### Technology Domains

Patents cover various domains:
- Artificial Intelligence & Machine Learning
- Computer Vision & NLP
- Autonomous Vehicles & Robotics
- Blockchain & Quantum Computing
- Biotechnology & Medical Devices
- IoT & Smart Systems
- Cybersecurity & Cloud Computing
- AR/VR & Sensors

## Generating New Data

### Generate Synthetic Patents

```bash
# Generate 100 patents (default)
python scripts/generate_synthetic_patents.py

# Generate custom number of patents
python scripts/generate_synthetic_patents.py -n 500

# Specify output file
python scripts/generate_synthetic_patents.py -n 100 -o data/raw/my_patents.json
```

### Load into Database

```bash
# Load from default location
python scripts/load_patents_to_db.py

# Load from custom file
python scripts/load_patents_to_db.py -i data/raw/my_patents.json
```

### Inspect Database

```bash
# View database statistics and samples
python scripts/inspect_database.py
```

## Using Real USPTO Data (Future)

For production use, replace synthetic data with real USPTO patent XML files:

1. Download USPTO bulk data from: https://bulkdata.uspto.gov/
2. Parse XML files to extract patent information
3. Load into database using similar ingestion pipeline

## File Sizes

- `synthetic_patents.json`: ~288 KB (100 patents)
- `patents.db`: ~924 KB (includes full text and chunks)

## Data Lifecycle

1. **Generation**: Create synthetic or download real patents
2. **Processing**: Parse and extract relevant fields
3. **Indexing**: Create BM25 and FAISS search indexes (Sprint 2)
4. **Retrieval**: Search and retrieve relevant patents
5. **Generation**: Use as context for memo/draft generation

---

**Note**: The synthetic data is for development and testing only. Production systems should use real USPTO patent data.

