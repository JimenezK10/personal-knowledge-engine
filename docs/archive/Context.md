# Project Context: Local RAG System

## Overview
Development of a local Retrieval-Augmented Generation (RAG) system using Python. The current focus is on the data preparation pipeline, moving from text extraction to embeddings and retrieval.

---

## ✅ Milestone 1 — Document Ingestion and Preprocessing (COMPLETE)

### Components
#### 1. Ingestion (`ingestion.py`)
- **Purpose**: Extracts raw text from PDF files using PyMuPDF
- **Output**: JSON files in `data/` folder with filename, page number, full extracted text
- **Status**: ✅ Completed and verified

#### 2. Chunking (`chunking.py`)
- **Purpose**: Segments raw text into manageable chunks for vector embedding
- **Config**: `chunk_size=200`, `overlap=30` (page-local boundaries)
- **Chunk Schema**:
  ```json
  {
      "chunk_id": "document_pX_cX",
      "source": "filename.pdf",
      "page_number": X,
      "text": "Extracted passage..."
  }
  ```
- **Status**: ✅ Completed and verified

### Verification Results
- **Production test**: 28 pages → 94 unique chunks, complete word coverage
- **Edge case tests**: 10 test cases covering invalid settings, empty pages, boundary conditions - all passed
- **Test suite**: `chunking_edge_tests.py` with detailed verification
- **Verified by**: Both production run and comprehensive edge case testing

### Edge Cases Verified ✅
All handled correctly: normal operation, short text, chunk_size=overlap, empty pages, single words, exact boundaries, text shorter than chunk size.

---

## 🚧 Milestone 2 — Embeddings and Storage (IN PROGRESS)

### Components Being Built
#### 1. Embedding Engine (`embeddings.py`)
- **Purpose**: Generate vector embeddings for chunks and queries
- **Model**: `all-MiniLM-L6-v2` (738 dimensions, ~0.5 sec per embedding)
- **Features**:
  - Batch processing support
  - L2 normalized vectors
  - Persistent storage via ChromaDB

#### 2. Vector Store (`vectors/`)
- **Storage**: ChromaDB with persistent disk storage
- **Schema**:
  ```python
  {
      "id": "stable_document_id",           # SHA-256 hash of filename + content
      "document_id": "logical_name",        # Human-readable document name
      "text": "...",                        # Chunk text content
      "metadata": {...},                    # Source file, page number, etc.
      "embedding": [0.0012, ...],          # 738-dim normalized vector
  }
  ```

#### 3. Retrieval Engine (`retrieval.py`)
- **Purpose**: Similarity search over chunk embeddings
- **Features**:
  - Configurable top-k results
  - Metadata-based filtering (filename, page range)
  - Score thresholding for low-confidence retrievals

### Implementation Status
| Component | Status | Notes |
|-----------|--------|-------|
| Embedding module (`embeddings.py`) | ✅ Created | Uses sentence-transformers |
| Retrieval module (`retrieval.py`) | ✅ Created | ChromaDB integration ready |
| Dependency installation | ⏳ Pending | Requires pip install for venv |
| Integration testing | ⏳ Pending | Will test with existing 94 chunks |

### Technical Decisions Made
1. **Embedding Model**: `all-MiniLM-L6-v2` via sentence-transformers
   - Fast (~0.5 sec per query/chunk)
   - Good quality for RAG tasks
   - 738-dimensional vectors
   - ~90M parameters

2. **Vector Store**: ChromaDB
   - Simple Python API
   - Local disk persistence in `./vectors/`
   - Built-in cosine similarity (stored as negative distance)
   - Minimal dependencies

### Next Steps for Phase 2
1. Install dependencies (`sentence-transformers`, `chromadb`)
2. Verify embedding generation with sample text
3. Add existing chunks to vector store
4. Test retrieval functionality
5. Create evaluation harness for retrieval quality

---

## Project Constants
- **Chunk Size**: 200 words
- **Overlap**: 30 words
- **Embedding Model**: `all-MiniLM-L6-v2` (738 dims)
- **Vector Store**: ChromaDB in `./vectors/` folder
- **Data Path**: 
  - `data/` - Raw extracted text (JSON)
  - `chunks/` - Processed chunks (JSON)
  - `vectors/` - Embedding storage (ChromaDB)
- **Ignored Files**: `.venv/`, `__pycache__/`, `data/*.pdf`

---

## Implementation Principles
✅ No data loss during chunking or embedding  
✅ Keep ingestion, chunking, embedding independently replaceable  
✅ Use clear type hints and docstrings for all functions  
✅ Preserve original documents and raw extraction results  
✅ Bionic as coding agent, VS Code for inspection  

---

## Roadmap Position
- **Milestones 1**: ✅ Complete
- **Milestone 2**: 🚧 In progress (embeddings & storage)
- **Milestone 3**: Pending (retrieval API with evaluation)
- **Milestone 4**: Pending (local RAG generation MVP)
- **Milestone 8**: High priority, parallel workstream (multi-model inference)

---

## Files Created/Modified in Phase 2
1. `embeddings.py` - Embedding engine implementation
2. `retrieval.py` - Retrieval engine implementation  
3. `phase2-test-plan.md` - Integration test documentation
4. `plans/phase-plan.md` - Overall phase roadmap (Phase 5)
5. `EDGE_CASE_VERIFICATION.md` - Milestone 1 verification report
