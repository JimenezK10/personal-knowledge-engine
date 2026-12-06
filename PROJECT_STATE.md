# Project state

Updated December 6, 2026. Milestone 2 implementation checkpoint `4792bd0`.

| Milestone | Status |
|---|---|
| 1. Ingestion and preprocessing | Baseline and chunk parameter follow-up verified. The follow-up is in Git at `b702b3b`. See [ingestion](subsystems/ingestion.md). |
| 2. Embeddings and storage | Complete at `4792bd0`. MiniLM and ChromaDB passed restart, provenance, token-limit, identity, duplicate prevention, and reindexing checks. See [retrieval](subsystems/retrieval.md). |
| 3. Retrieval | The production retrieval API passed restart checks. Quality evaluation and broader acceptance remain open. See [retrieval](subsystems/retrieval.md). |
| 4–8. MVP generation, textbook ingestion, study experience, reliability, and multi-model inference | Planned. See the [roadmap](ROADMAP.md) for priorities and acceptance criteria. |

## Next implementation task

Design the Milestone 3 known-answer and unanswerable evaluation set, then measure retrieval quality on indexed passages. See the [retrieval handoff](subsystems/retrieval.md).

The [glossary](glossary.md) explains the pipeline, document identity, indexing, and evaluation terms used in the code and roadmap.

Run the regression suite from the repository root with `.\.venv\Scripts\python.exe -B -m unittest discover -s tests -v`. The default run uses synthetic fixtures. Set `$env:PSE_TEST_LOCAL_SAMPLE = '1'` before the command to also verify the 28-page sample using the local extraction in `data/`.

[Historical context](docs/archive/Context.md), [the Phase 1 completion report](docs/archive/PHASE_1_COMPLETION_REPORT.md), and [the edge-case report](docs/archive/EDGE_CASE_VERIFICATION.md) record earlier status claims. Use the subsystem verification sections for current evidence.
