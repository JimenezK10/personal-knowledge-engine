# Project state

Updated December 6, 2026, after Milestone 4 acceptance.

| Milestone | Status |
|---|---|
| 1. Ingestion and preprocessing | Baseline and chunk parameter follow-up verified. The follow-up is in Git at `b702b3b`. See [ingestion](subsystems/ingestion.md). |
| 2. Embeddings and storage | Complete at `4792bd0`. MiniLM and ChromaDB passed restart, provenance, token-limit, identity, duplicate prevention, and reindexing checks. See [retrieval](subsystems/retrieval.md). |
| 3. Retrieval | Complete at `cf29ac5`. The retrieval CLI displays ranked passages and provenance. MiniLM found all four held-out supporting passages at rank 1 and excluded all three held-out off-topic queries at the evaluation cutoff. See [retrieval](subsystems/retrieval.md#milestone-3-evaluation). |
| 4. Local RAG generation | Complete. The CLI returned a verified page citation with local Gemma 4 12B, declined an unsupported question, and reported an unavailable model. See [inference](subsystems/inference.md#verification-and-recent-changes). |
| 5–8. Textbook ingestion, study experience, reliability, and multi-model inference | Planned. See the [roadmap](ROADMAP.md) for priorities and acceptance criteria. |

## Next implementation task

Review the Milestone 5 textbook requirements and define representative fixtures for structure-aware extraction and token-budgeted chunking. See the [roadmap](ROADMAP.md#milestone-5--advanced-textbook-ingestion-high-priority-required-for-textbook-ready-release).

The [glossary](glossary.md) explains the pipeline, document identity, indexing, and evaluation terms used in the code and roadmap.

Run the regression suite from the repository root with `.\.venv\Scripts\python.exe -B -m unittest discover -s tests -v`. The default run uses synthetic fixtures. Set `$env:PSE_TEST_LOCAL_SAMPLE = '1'` before the command to also verify the 28-page sample using the local extraction in `data/`.

[Historical context](docs/archive/Context.md), [the Phase 1 completion report](docs/archive/PHASE_1_COMPLETION_REPORT.md), and [the edge-case report](docs/archive/EDGE_CASE_VERIFICATION.md) record earlier status claims. Use the subsystem verification sections for current evidence.
