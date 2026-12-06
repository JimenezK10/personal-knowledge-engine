# Phase 2 Integration Test: Embeddings & Storage

**Date:** December 6, 2026  
**Phase:** Milestone 2 — Embeddings and Storage

## Purpose
Verify that the embedding generation and vector storage infrastructure works correctly with existing chunks from Milestone 1.

## Prerequisites

### Dependencies to Install
```bash
pip install sentence-transformers chromadb
```

### Why These Dependencies?
- **sentence-transformers**: Provides local, efficient text embeddings
- **chromadb**: Local vector database for persistent storage and similarity search

## Test Scenarios

### 1. Basic Embedding Generation
Test that single and batch embedding generation works correctly:
- Input: Sample text strings
- Expected output: 738-dimensional normalized vectors
- Verify consistency between chunk and query embeddings (same model)

### 2. Vector Store Integration
Verify ChromaDB storage and retrieval:
- Add existing chunks from `chunks/` directory
- Persist to disk in `./vectors/` folder
- Query with test embeddings

### 3. Metadata Preservation
Ensure metadata is preserved during embedding:
- Filename
- Page number  
- Chunk sequence
- Source type (PDF)

### 4. Reindexing Support
Test ability to update or re-index:
- Add new chunks
- Update existing chunk embeddings
- Remove chunks by ID

## Expected Results

| Scenario | Expected Outcome |
|----------|------------------|
| Embed single text | Returns 738-dim normalized vector |
| Embed batch of texts | Returns list of vectors, one per input |
| Add chunks to store | Stores in ChromaDB with metadata |
| Query retrieval | Returns top-k most similar chunks |
| Reindex operation | Updates collection without data loss |

## Test Data Sources

1. **Existing chunks**: From `tests/fixtures/local/end-user-agreement-english-05052026.json` (94 chunks, path relative to repository root).
2. **Sample queries**: Test questions for retrieval quality
3. **Edge cases**: Empty strings, very short texts, long texts

## Success Criteria

✅ All dependencies installed  
✅ Embedding engine initializes with sample model  
✅ Can generate embeddings for test text  
✅ ChromaDB collection created successfully  
✅ Can add chunks from existing data  
✅ Retrieval returns expected number of results  

## Next Steps After Verification

1. Move to Phase 3: Build similarity search API
2. Create evaluation set for retrieval quality testing
3. Implement generation layer (Milestone 4)

---

*This test complements Milestone 1 verification and prepares the system for RAG generation.*
