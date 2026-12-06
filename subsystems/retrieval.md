# Retrieval

## Purpose and dependencies

Turn ingestion chunks and queries into vectors, maintain a local searchable index, and return ranked evidence with provenance. [embeddings.py](../embeddings.py) loads SentenceTransformer when no encoder is supplied. [retrieval.py](../retrieval.py) uses ChromaDB and consumes precomputed vectors. Inference is the planned downstream consumer.

## Contracts and configuration

- `EmbeddingEngine.embed(text)` and `embed_batch(texts)` use the same encoder and request normalized vectors. Pass the indexing engine to the query helper to reuse it explicitly. Without one, the helper lazily initializes and caches an engine.
- For encoders that expose a sequence limit, `embed_batch` counts tokens before encoding, including special tokens and any configured default prompt. An input above the model limit raises `ValueError` with its position, token count, and limit. This applies to queries and ingestion batches. A rejected batch writes no chunks.
- `EmbeddingEngine.add_chunks(chunks, ids=None)` encodes the chunk texts and hands the vectors to `RetrievalEngine.add_chunks(chunks, ids=None, *, embeddings)`. The writer passes these vectors directly to ChromaDB with its collection embedding function disabled.
- An explicit ID overrides the record's `chunk_id`. Records without either use a batch-local `chunk_<position>` fallback. The writer combines optional nested metadata and top-level fields, with top-level values taking precedence. It preserves the supplied source and page types, including the string page keys emitted by directory chunking.
- `RetrievalEngine.retrieve(query_embedding, filter=None, *, max_distance=None)` returns ranked records with `chunk_id`, `text`, `metadata`, `score`, and `distance`. The filter can scope results to `{"document_id": "..."}`. `retrieve_top_k` can override the result limit and omits `distance`. Both methods accept an optional inclusive cutoff on the raw distance before rounding. The displayed score is the negative distance. Fresh collections use ChromaDB's squared L2 metric by default. [Chroma collection defaults](https://cookbook.chromadb.dev/core/collections/)
- Working defaults are `all-MiniLM-L6-v2`, CPU, `./vectors`, collection `chunks`, and top-k of 5. Retrieval accepts an injected ChromaDB client.

## Status and decisions

Milestone 2 is complete at `4792bd0`. It uses ChromaDB and MiniLM, with 384-dimensional embeddings and a 256-token limit including special tokens in the verified configuration. Chunks and queries share an embedding space, and source metadata survives restarts.

## Document indexing and reindexing

Run ingestion with a consistent library root. Each document-aware extraction and its corresponding chunk file are named by document ID. Use the full chunk list from that file when indexing. An empty list clears the indexed passages for that document.

```python
import json
from pathlib import Path

from embeddings import EmbeddingEngine
from retrieval import RetrievalEngine

chunk_file = Path("chunks") / "<document_id>.json"
collection_name = "documents_minilm"
engine = EmbeddingEngine(collection_name=collection_name)
chunks = json.loads(chunk_file.read_text(encoding="utf-8"))
engine.index_document(chunk_file.stem, chunks)

reader = RetrievalEngine(collection_name=collection_name)
matches = reader.retrieve(engine.embed("What does the manual say about setup?"))
```

- An edit at the same source path keeps its document ID. A move or rename creates a new identity and leaves prior artifacts available. Index the desired document set into a fresh collection when migrating legacy basename-based data or rebuilding after library moves.
- An unchanged snapshot reuses the existing records. Changed text or chunk settings produce replacement records, then remove stale records for that document. Retrieval preserves the PDF filename, library-relative path, page number, document ID, and original chunk ID in metadata.
- If cleanup is interrupted after replacement records are written, both revisions can be visible until the same indexing call is retried. Run a single writer process per local persistence path. [Chroma system constraints](https://cookbook.chromadb.dev/core/system_constraints/)
- When the embedding model or vector configuration changes, build and verify a fresh collection with the new encoder, then use that collection for retrieval. The document-aware writer rejects a different model name in an existing managed collection. Use a document-aware collection for this workflow and a separate collection for legacy adds.

## Search from the terminal

Run from the repository root against an existing index. The output lists each passage with its source path or filename, page, and score.

```powershell
.\.venv\chroma-check\Scripts\python.exe -B retrieval.py "What does the manual say about setup?" --collection-name documents_minilm --top-k 3
```

Use `--path` for a non-default store, `--model-name` for the model used to index the collection, and `--document-id` to restrict the search. An optional `--max-distance` drops matches beyond the cutoff. Search reports when no passages meet the requested filters and cutoff.

## Setup for model verification

From the repository root, create an isolated Python environment and install the [Milestone 2 requirements](../requirements-m2.txt). For CPU verification on Windows, install the CPU PyTorch wheel first.

```powershell
.\.venv\Scripts\python.exe -B -m venv .venv\chroma-check
.\.venv\chroma-check\Scripts\python.exe -B -m pip install torch --index-url https://download.pytorch.org/whl/cpu
.\.venv\chroma-check\Scripts\python.exe -B -m pip install -r requirements-m2.txt
```

Run the tests with the opt-in flag. The first model-backed run requires the MiniLM weights in the local cache or access to Hugging Face to fetch them.

```powershell
$env:PSE_TEST_REAL_MODEL = '1'
.\.venv\chroma-check\Scripts\python.exe -B -m unittest discover -s tests -p test_retrieval.py -v
Remove-Item Env:PSE_TEST_REAL_MODEL
```

## Milestone 3 evaluation

The [synthetic evaluation fixture](../tests/fixtures/retrieval_quality.json) contains eight passages across four computer science documents, including two documents with the same filename. It labels supporting passage IDs and separates calibration, holdout, and on-topic diagnostic questions.

For the verified MiniLM and ChromaDB setup, the largest calibration support distance was `0.726869` and the smallest nearest distance among off-topic calibration questions was `1.730335`. The midpoint selected from those calibration cases was `1.228602`. With top-k set to 3:

| Held-out check | Outcome |
|---|---|
| Known-answer questions | 4/4 retrieved the labeled passage at rank 1 |
| Off-topic questions | 3/3 returned no passages at the cutoff |
| Returned provenance | The test verified document ID, source path, and page against the fixture |

The on-topic diagnostic about SQL syntax still returned the passage about searching B-tree indexes. The DNS record-type diagnostic returned no passages. A distance cutoff can flag off-topic queries, and a related passage can still lack the requested evidence. The measured cutoff applies to this fixture and metric. Search leaves the cutoff unset by default. Re-evaluate on a representative corpus before choosing a broader default or adding hybrid search, reranking, or neighboring chunks.

## Verification and recent changes

The reviewer owns the storage, provenance, and retrieval acceptance checks and records their outcomes here. The test runner executes those checks and captures evidence. Local implementation assignments and complex failure escalation follow [AGENTS.md](../AGENTS.md).

The [retrieval regression tests](../tests/test_retrieval.py) skip storage integration when ChromaDB is absent. The real-model checks also require Sentence Transformers and `$env:PSE_TEST_REAL_MODEL = '1'`.

On December 6, 2026, the following commands from the repository root exited with code 0.

- `.\.venv\Scripts\python.exe -B -m unittest discover -s tests -v` passed six checks and skipped five. With `PSE_TEST_LOCAL_SAMPLE=1`, it passed seven and skipped four, reproducing all 94 legacy chunks. The document identity regression verified distinct paths, stable IDs after edits, and configurable chunking.
- `.\.venv\chroma-check\Scripts\python.exe -B -m unittest discover -s tests -p test_retrieval.py -v` passed both deterministic tests with ChromaDB 1.5.9 and skipped the two model checks. The tests verified restart persistence, repeat indexing, preservation of an unrelated same-named document, stale-record removal, encoder failure, retry after interrupted cleanup, changed chunking settings, and rebuild into a separate collection when switching models.
- The same retrieval command passed all four tests with `PSE_TEST_REAL_MODEL=1`, `HF_HUB_OFFLINE=1`, and `HF_HUB_CACHE` pointing to `.venv/chroma-check/model-cache`. The CPU run used Sentence Transformers 6.3.0, PyTorch 2.15.0+cpu, and [MiniLM revision `1110a24`](https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2/tree/1110a243fdf4706b3f48f1d95db1a4f5529b4d41). Single and batch encoding produced matching normalized 384-dimensional vectors. A separate reader process retrieved a MiniLM-indexed passage with its provenance. The tokenizer counted 255, 256, and 257 tokens including special tokens. Encoding accepted the first two, rejected the 257-token query, and rejected a batch containing an oversized synthetic technical passage without changing its store.

The verified Milestone 2 implementation, requirements, and tests were committed at `4792bd0`.

### Milestone 3 verification

All commands exited with code 0 on December 6, 2026.

- `.\.venv\Scripts\python.exe -B -S -m unittest discover -s tests -v` passed five tests and skipped eight with site packages disabled.
- `.\.venv\chroma-check\Scripts\python.exe -B -m unittest discover -s tests -p test_retrieval.py -v` passed three tests and skipped three opt-in MiniLM checks. The deterministic controls covered top-k, document filtering, raw cutoff boundaries, empty results, legacy missing metadata, and missing CLI stores and collections.
- The same retrieval command passed all six tests with `PSE_TEST_REAL_MODEL=1`, `HF_HUB_OFFLINE=1`, and `HF_HUB_CACHE` pointing to `.venv/chroma-check/model-cache`. It used the same MiniLM, Sentence Transformers, PyTorch, and ChromaDB configuration as the Milestone 2 run. It verified the evaluation results above and exercised the CLI for both a ranked passage and a no-match result.

This evidence covers working-tree changes to `retrieval.py` and `tests/test_retrieval.py` and the untracked `tests/fixtures/retrieval_quality.json` over commit `f9cee61`.
