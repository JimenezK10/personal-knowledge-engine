# Interface

## Purpose and dependencies

Expose document questions and source inspection to the user. The planned question CLI depends on retrieval and inference. The planned library and study experience also depend on ingestion and index lifecycle operations.

## Contracts and configuration

The planned CLI accepts a document question and presents a grounded answer with source citations or a clear failure outcome. The phase plan shows `rag ask "…"` as a proposed invocation. CLI flags, configuration, API routes, and payloads are open.

## Status and decisions

The Milestone 3 [retrieval command](retrieval.md#search-from-the-terminal) is a developer utility for inspecting ranked passages, pages, and scores. The answer-generating CLI is part of Milestone 4. The library, API, and UI are part of Milestone 6, with FastAPI recorded as a provisional option. See [ROADMAP.md](../ROADMAP.md).

## Limitations and pending work

Implement the MVP question CLI once the answer contract is ready. The reviewer defines a real local query as an acceptance check and records evidence from CLI execution here. Implementation assignments follow [AGENTS.md](../AGENTS.md). Document upload, source selection, citation inspection, library maintenance, and study workflows remain planned.

## Verification and recent changes

There is no application interface runtime evidence. The CLI and study workflows are recorded in existing plans. Last verified Git commit: unavailable.
