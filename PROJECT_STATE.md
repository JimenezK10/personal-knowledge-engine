# Project state

Reviewed December 6, 2026, at Git baseline `1d8118dc139ed67ec53303f86ab479c6f1d35712` with existing working-tree changes.

| Milestone | Status |
|---|---|
| 1. Ingestion and preprocessing | Baseline and chunk parameter follow-up verified. Follow-up changes remain in the working tree. See [ingestion](subsystems/ingestion.md). |
| 2. Embeddings and storage | Initial untracked source reviewed. Integration unverified with dependencies absent from the existing environment. See [retrieval](subsystems/retrieval.md). |
| 3. Retrieval | Initial untracked search code reviewed. Runtime and quality evaluation pending. See [retrieval](subsystems/retrieval.md). |
| 4–8. MVP generation, textbook ingestion, study experience, reliability, and multi-model inference | Planned. See the [roadmap](ROADMAP.md) for priorities and acceptance criteria. |

## Next implementation task

Review the Milestone 1 follow-up for a Git checkpoint. Then use the [retrieval handoff](subsystems/retrieval.md) to validate shared-model indexing, metadata preservation, and restart persistence for Milestone 2.

Run the regression suite from the repository root with `.\.venv\Scripts\python.exe -B -m unittest discover -s tests -v`. The default run uses synthetic fixtures. Set `$env:PSE_TEST_LOCAL_SAMPLE = '1'` before the command to also verify the 28-page sample using the local extraction in `data/`.

[Historical context](docs/archive/Context.md), [the Phase 1 completion report](docs/archive/PHASE_1_COMPLETION_REPORT.md), and [the edge-case report](docs/archive/EDGE_CASE_VERIFICATION.md) record earlier status claims. Use the subsystem verification sections for current evidence.
