# Development Plan: Personal Knowledge Engine

**Last updated:** December 6, 2026  
**Current milestone:** Milestone 1 — Document ingestion and preprocessing (complete)  
**Next milestone:** Milestone 2 — Embeddings and storage

---

## Phase Overview

### Current Status (Milestone 1 Complete)
- ✅ PDF text extraction via PyMuPDF
- ✅ Chunking module with tail fix (94 chunks verified)
- ✅ Metadata preservation (filenames, page numbers)
- ⏳ Edge case testing pending
- ⏳ Git commit pending

### High-Priority Milestone 8 (Multi-Model Inference)
This will be integrated into the generation layer once we complete the MVP (Milestones 2-4). It provides flexibility beyond a single local model.

---

## Phase 1: Finalize Milestone 1 — Edge Cases & Commit

### Tasks
1. **Test invalid/edge chunk settings**
   - Chunk size < page content length
   - Chunk size = overlap (edge case)
   - Empty pages
   - Single-word pages
   - Exact boundary alignments (word at position X vs X-1)

2. **Validation & Reporting**
   - Verify no data loss for edge cases
   - Document behavior in comments/docstring
   - Update `chunking.py` with defensive checks if needed

3. **Git Commit**
   - Commit verified preprocessing changes
   - Create commit message: "Fix trailing chunks and verify edge behavior"

### Estimated Effort: 1-2 hours
### Dependencies: None (self-contained)

---

## Phase 2: Milestone 2 — Embeddings and Storage

### Technical Decisions to Make

#### Embedding Model Selection
**Options:**
- **Sentence-BERT (all-MiniLM-L6-v2)** 
  - ✅ Pros: Fast, ~90M params, ~738 dimensions, good quality
  - ⚠️ Cons: Needs ONNX or transformers dependency
- **Nomic-Embed-text-v1.5**
  - ✅ Pros: Very fast, native to LM Studio ecosystem
  - ⚠️ Cons: Newer, less tested in Python local setup
- **Bge-M3 (or other HuggingFace models)**
  - ✅ Pros: Strong multilingual support
  - ⚠️ Cons: Larger (~500M+ params), slower

**Recommendation:** Start with `all-MiniLM-L6-v2` via `sentence-transformers` or ONNX for local efficiency. Record token limit (typically ~8k) and dimensions (738).

#### Vector Store Selection
**Options:**
- **FAISS** - Local, fast, requires careful setup
- **Chroma** - Simple API, good defaults
- **LanceDB** - Modern, simple Python binding
- **SQLite + vector extension** - Already has DB infrastructure

**Recommendation:** Start with **Chroma** for simplicity, or **FAISS** if performance critical. Chroma has excellent local disk persistence and minimal dependencies.

#### Storage Schema
```python
# Recommended schema:
{
    "id": "stable_document_id",      # Unique ID (hash of filename + content)
    "document_id": "end-user-agreement...",  # Logical document name
    "text": "...",                    # Chunk text
    "metadata": {
        "filename": "...",
        "page_number": 1,
        "source": "pdf"
    },
    "embedding": [0.0012, ...],       # Vector (738 dims)
}
```

### Implementation Steps
1. Select and document embedding model choice
2. Implement embedding generation function (reusable for chunks + queries)
3. Persist vectors to local vector store with schema above
4. Implement stable document ID generation (e.g., SHA-256 of filename + first 100 chars of content)
5. Test reindexing after document changes (add/delete/rename)

### Estimated Effort: 3-4 hours
### Dependencies: Python packages (`sentence-transformers`, `chromadb` or `faiss-cpu`)

---

## Phase 3: Milestone 3 — Retrieval

### Technical Requirements
1. **Similarity search** with configurable top-k (default: 5-10)
2. **Document filtering** by metadata (filename, page range, collection tags)
3. **Display retrieved passages** with source pages and scores
4. **Evaluation set**: Create 10-15 test questions with known answers

### Implementation Steps
1. Build retrieval function: `retrieve(query_embedding, top_k=5, filter=None)`
2. Add score thresholding (optional) to filter low-confidence retrievals
3. Build evaluation harness with known-answer question set
4. Measure precision@k and recall metrics
5. Consider enhancements:
   - Keyword search fallback (BM25) for low-embedding-density queries
   - Hybrid search (vector + keyword reranking)
   - Neighbor-chunk expansion (include adjacent chunks in result)

### Estimated Effort: 2-3 hours
### Dependencies: Milestone 2 complete

---

## Phase 4: Milestone 4 — Local RAG Generation (MVP)

### Technical Requirements
1. **LM Studio API connection** to local models (Gemma 12B, or alternative)
2. **Prompt assembly**: Combine question + retrieved passages within token budget
3. **Grounded answers** with verifiable page citations
4. **Error handling**: Insufficient evidence, timeouts, unavailable models
5. **CLI interface**: `rag ask "What is the termination notice period?"`

### Prompt Template
```
Based on the following context:

<context>
{retrieved_passages}
</context>

Question: {question}

Answer using ONLY information from the provided context. If the answer is not in the context, say so explicitly. Cite page numbers for claims.
```

### Implementation Steps
1. Connect to LM Studio API (localhost:1234 or similar)
2. Implement query embedding + retrieval pipeline
3. Assemble prompt with retrieved passages
4. Generate response with citations
5. Handle edge cases (timeout, model unavailable, no relevant context)
6. Build CLI interface
7. Test citation correctness and resistance to embedded instructions

### Estimated Effort: 4-6 hours
### Dependencies: Milestone 2 & 3 complete, LM Studio running locally

---

## Phase 5: Milestone 8 — Multi-Model Inference (High Priority)

**Note:** This milestone builds on MVP generation. Integrate into the generation layer once we have a working single-model pipeline.

### Implementation Order
1. **Provider-independent inference interface** (abstract model selection)
2. **Task-based automatic model routing** (simple vs complex queries)
3. **Manual model selection** (CLI/config file support)
4. **Model fallback mechanisms** (A → B on failure)
5. **Cost and performance tracking** (per-task metrics)
6. **Privacy controls for external inference** (redaction layer)
7. **Model-specific context management** (window size handling)

### Architecture
```python
class ModelRouter:
    def select_model(self, task_type: str, priority: int):
        # Route based on task complexity and available models
    
    def execute_inference(self, prompt: str, model_config: ModelConfig):
        # Handle fallbacks automatically
```

### Estimated Effort: 6-8 hours (can be done in parallel with other milestones)
### Dependencies: MVP generation pipeline working

---

## Summary Timeline

| Phase | Milestone | Est. Hours | Status |
|-------|-----------|------------|--------|
| 1 | Edge cases & commit | 1-2 | ⏳ Pending |
| 2 | Embeddings and storage | 3-4 | ⏳ Pending |
| 3 | Retrieval | 2-3 | ⏳ Pending |
| 4 | Local RAG generation (MVP) | 4-6 | ⏳ Pending |
| 8 | Multi-model inference | 6-8 | High priority, can parallelize with Phases 3-4 |

**Total estimated effort:** 17-25 hours across all phases

---

## Key Technical Principles (from Engineering Principles)

1. **Keep components independently replaceable**: Embedding model, vector store, generation API must be swappable without major refactors.
2. **Preserve original data**: Never overwrite extracted JSON; derived chunk data should be rebuildable.
3. **Deterministic output**: Extraction and validation must be reproducible.
4. **Use Bionic for coding, VS Code for inspection, Git for checkpoints**.
5. **Keep personal files out of Git** (`.venv/`, `__pycache__/`, `data/*.pdf`).

---

## Immediate Next Steps

1. Run edge case tests on chunking
2. Commit changes to Milestone 1
3. Begin Phase 2: Select embedding model, set up vector store

Would you like to proceed with Phase 1 (edge cases) now?