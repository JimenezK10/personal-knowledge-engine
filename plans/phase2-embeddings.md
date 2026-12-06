# Phase 2 Setup: Embeddings and Storage

## Overview
Setting up the embedding generation and vector storage infrastructure for the RAG system.

## Dependencies to Install

```bash
pip install sentence-transformers chromadb
```

### Why These Choices?

**Sentence-Transformers (`all-MiniLM-L6-v2`)**:
- ✅ Fast (~0.5 sec per query/chunk on typical hardware)
- ✅ Good quality for RAG tasks
- ✅ 738-dimensional vectors
- ✅ ~90M parameters, fits in memory easily
- ✅ Native to LM Studio ecosystem

**ChromaDB**:
- ✅ Simple Python API
- ✅ Local disk persistence
- ✅ Built-in distance functions (cosine similarity)
- ✅ Minimal dependencies

## Implementation Plan

### 1. Embedding Generation Module
Create `embeddings.py`:
```python
from sentence_transformers import SentenceTransformer
import chromadb
from chromadb.config import Settings

class EmbeddingEngine:
    def __init__(self, model_name="all-MiniLM-L6-v2", device="cpu"):
        self.model = SentenceTransformer(model_name)
        self.client = chromadb.PersistentClient(path="./vectors")
    
    def embed_text(self, text):
        """Generate embedding for a single text."""
        return self.model.encode([text], normalize=True)[0]
    
    def embed_batch(self, texts):
        """Generate embeddings for multiple texts."""
        return self.model.encode(texts, normalize=True)
```

### 2. Vector Store Schema
Store in ChromaDB collection:
- `id`: Stable document ID (SHA-256 hash of filename + content)
- `document_id`: Logical document name
- `text`: Chunk text content
- `metadata`: Source file, page number, chunk sequence
- `embedding`: 738-dim vector

### 3. Reindexing Support
Ability to:
- Add new documents
- Update existing chunks
- Remove deleted documents

## Next Steps

1. Install dependencies
2. Create embedding engine module
3. Test with existing chunks from Milestone 1
4. Build retrieval API
