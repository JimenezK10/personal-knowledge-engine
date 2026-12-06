# Project Context: Local RAG System

## Overview
Development of a local Retrieval-Augmented Generation (RAG) system using Python. The current focus is on the data preparation pipeline: PDF text extraction and content chunking.

## Current Components
### 1. Ingestion (`ingestion.py`)
- **Purpose**: Extracts raw text from PDF files.
- **Tech Stack**: `pymupdf`.
- **Output**: JSON files in the `data/` folder containing filename, page number, and full extracted text.
- **Status**: Completed and verified.

### 2. Chunking (`chunking.py`)
- **Purpose**: Segments raw text into manageable chunks for vector embedding.
- **Config**: `chunk_size=200`, `overlap=30`.
- **Chunk Schema**:
  ```json
  {
      "chunk_id": "document_pX_cX",
      "source": "filename.pdf",
      "page_number": X,
      "text": "Extracted passage..."
  }
  ```
- **Status**: Mostly complete; requires a logic refinement in the sliding window loop to prevent \"tail\" chunks at the end of pages.

## Current Issues & Tasks
- **Task**: Fix `chunking.py` to ensure it produces exactly 94 chunks for the sample document (currently producing 98).
- **Cause**: The current sliding window logic triggers a new iteration even when the remaining text on a page is less than the chunk size, resulting in segments that contain mostly redundant overlap or insufficient new content at page boundaries.
- **Refinement Goal**: Only initiate a new chunk if it contains significantly more \"new\" content than the allowed overlap.

## Project Constants
- **Chunk Size**: 200 words.
- **Overlap**: 30 words.
- **Data Path**: `data/` (raw), `chunks/` (processed).
- **Ignored Files**: `.venv/`, `__pycache__/`, `data/`, `*.pdf`.

## Implementation Constraints
- Do not add unnecessary dependencies or extra Rag features (embeddings, etc.) yet.
- Use clear type hints and docstrings for all functions.
- Ensure no data loss during chunking.
