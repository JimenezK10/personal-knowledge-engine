# Retrieval

## Purpose and dependencies

Turn ingestion chunks and queries into vectors, maintain a local searchable index, and return ranked evidence with provenance. [embeddings.py](../embeddings.py) uses SentenceTransformer and ChromaDB. [retrieval.py](../retrieval.py) uses ChromaDB and consumes query vectors. Inference is the planned downstream consumer.

## Contracts and configuration

- `EmbeddingEngine.embed(text)` and `embed_batch(texts)` are intended to return one float vector per input. The query helper accepts an optional shared engine and constructs a new engine on each call without one.
- Both `add_chunks` methods accept dictionaries with `text`, optional nested `metadata`, and a separate optional IDs argument. They pass `embeddings=None` to ChromaDB. The ingestion output uses top-level source fields and IDs, so an adapter is needed.
- `RetrievalEngine.retrieve(query_embedding, filter=None)` returns records with `chunk_id`, `text`, `metadata`, `score`, and `distance`. `retrieve_top_k` supports an override and omits `distance`. Scores currently negate the returned distance. The collection creation code does not select a distance metric.
- Working defaults are `all-MiniLM-L6-v2`, CPU, `./vectors`, collection `chunks`, and top-k of 5. Retrieval accepts an injected ChromaDB client.

## Status and decisions

Initial embedding, storage, and retrieval code exists in the working tree. The model and store are working choices. The index contract requires a shared embedding space for chunks and queries, with source metadata preserved across restarts.

## Limitations and pending work

- Verify the installed model's dimensions and token limit, the encoding arguments, and truncation behavior. The dimensions cited in the existing plans have no runtime evidence in this checkout.
- Wire chunk and query vectors through the same model. Map chunk IDs and source fields explicitly, and establish stable document identity and add/update/delete reindexing.
- Verify distance and score semantics, filter behavior, empty results, and restart persistence. Score thresholding is advertised in the source docstring and remains planned.
- Build the Milestone 3 known-answer and unanswerable query set and evaluate source relevance before adding generation.

## Verification and recent changes

[The Phase 2 test plan](../plans/phase2-test-plan.md) describes intended checks. On December 6, 2026, the reviewer inspected both modules and confirmed the existing virtual environment lacks `sentence-transformers` and `chromadb`. Model execution, indexing, persistence, and search remain unverified.

The embedding and retrieval modules are untracked at the reviewed baseline. Last verified Git commit: unavailable.
