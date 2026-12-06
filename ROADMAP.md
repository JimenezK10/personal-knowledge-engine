# Personal Knowledge Engine — Roadmap

Last updated: December 6, 2026

## Product vision

Build a private, locally hosted knowledge engine for studying technical textbooks, documentation, notes and coursework. Answers should be grounded in the user's selected sources, with verifiable citations. This is a real personal-use product, not a throwaway tutorial.

## Engineering principles

- Build incrementally; inspect, execute and verify every change before advancing.
- Keep ingestion, chunking, embedding, retrieval and generation independently replaceable.
- Preserve original documents and raw extraction results; derived data must be rebuildable.
- Prefer deterministic software for extraction, validation and processing where practical.
- Use Bionic as the coding agent, VS Code for inspection and Git for checkpoints.
- Keep personal documents, generated data, credentials and virtual environments out of Git.

## Milestone 1 — Document ingestion and preprocessing (in progress)

- [x] Initialize Python virtual environment and Git repository.
- [x] Implement PDF text extraction using PyMuPDF (`ingestion.py`).
- [x] Preserve source filenames and page numbers in JSON.
- [x] Implement independent chunking module (`chunking.py`).
- [x] Verify chunk output against extracted JSON: 28 pages, 94 unique chunks, complete word coverage (corrected from 98 after tail fix; pages 2, 12, 18, 24 each had one redundant trailing chunk).
- [x] Prevent redundant trailing chunks — fixed `chunking.py` sliding-window to break when previous chunk reached end of page; verified 94 chunks with no lost words.
- [x] Validate invalid chunk settings and verify empty, short, and exact-boundary cases with representative inputs. See [ingestion verification](subsystems/ingestion.md).
- [ ] Commit the verified preprocessing follow-up. The baseline is already committed at `1d8118d`.

**Current defaults:** 200 words per chunk, 30 words of overlap, page-local boundaries. These are baseline settings, not permanent design requirements.

**Acceptance:** No lost words, overlap only where useful, unique IDs, valid metadata, deterministic output, and preserved raw extraction. Original PDF fidelity has been manually checked by the developer, not independently established page by page.

## Milestone 2 — Embeddings and storage

- [x] Select a local embedding model and record its token limit and vector dimensions. MiniLM accepts 256 tokens and produces 384-dimensional vectors in the verified configuration.
- [x] Generate embeddings from chunks and queries using the same model.
- [x] Persist vectors, text and source metadata in a local searchable index.
- [x] Introduce stable document IDs to avoid collisions between identical filenames.
- [x] Prevent duplicate indexing and support reindexing after document or configuration changes.

**Acceptance:** Restart the application and retrieve persisted vectors and their original source metadata. No silent embedding truncation.

Complete at `4792bd0`. See [verification commands and evidence](subsystems/retrieval.md#verification-and-recent-changes).

## Milestone 3 — Retrieval

- [x] Implement similarity search with configurable top-k and document filtering.
- [x] Display retrieved passages, source pages and retrieval scores.
- [x] Create a small evaluation set of known-answer and unanswerable questions.
- [x] Evaluate retrieval quality before adding generation.
- [x] Consider keyword/hybrid search, reranking and neighboring-chunk expansion if needed. Keep the vector baseline for the MVP. Revisit these options if an expanded evaluation shows a recurring failure that one of them addresses.

**Acceptance:** Known-answer questions retrieve supporting passages; irrelevant queries are identifiable; results can be traced to their sources.

Complete at `cf29ac5`. The labeled passage ranked first for all four held-out known-answer questions, and the calibrated cutoff excluded all three held-out off-topic questions. An on-topic diagnostic still returned a related passage without the requested evidence. See the [evaluation and verification evidence](subsystems/retrieval.md#milestone-3-evaluation).

## Milestone 4 — Local RAG generation (MVP)

- [x] Connect Python to LM Studio and the loaded Gemma 4 12B model.
- [x] Assemble prompts from the question and retrieved passages within a token budget.
- [x] Generate grounded extractive answers with source citations.
- [x] Handle insufficient evidence, timeouts and unavailable models.
- [x] Provide a working command-line interface for document questions.
- [x] Test citation correctness and resistance to instructions embedded in documents.

**Acceptance:** Ask a question about an indexed document and receive an answer with verifiable page references; the application acknowledges insufficient evidence rather than inventing answers.

Accepted December 6, 2026. See the [live model and regression evidence](subsystems/inference.md#verification-and-recent-changes).

## Milestone 5 — Advanced textbook ingestion (high priority, required for textbook-ready release)

Basic page-local word chunking is a baseline only. Technical textbooks require richer document structure and preservation of non-prose content.

- [ ] Recognize chapters, headings, sections and document hierarchy.
- [ ] Implement structure-aware, token-budgeted chunking.
- [ ] Preserve paragraphs and context across page boundaries.
- [ ] Detect and remove repetitive headers and footers from derived text without altering raw extraction.
- [ ] Preserve code blocks, indentation and programming language context.
- [ ] Extract tables and preserve row/column relationships.
- [ ] Extract diagrams, images, captions and their source coordinates.
- [ ] Preserve mathematical equations and notation.
- [ ] Add OCR for scanned pages when needed, flagging uncertain extraction.
- [ ] Evaluate multimodal retrieval or image-aware descriptions for diagrams and equations.
- [ ] Preserve PDF page indices and printed page labels where available.
- [ ] Test representative technical textbooks, including a 500+ page book; measure ingestion time, peak memory, retrieval quality and failures.

**Acceptance:** Representative prose, code, tables, equations and diagrams remain accessible and correctly attributable; questions spanning pages or sections retrieve relevant evidence. Unsupported or failed extraction is reported explicitly. Textbook-ready release requires passing these checks, not merely accepting a PDF upload.

## Milestone 6 — Application and study experience

- [ ] Build a backend API (FastAPI is a provisional choice).
- [ ] Create a document library with ingestion status, notebooks or collections, and source selection.
- [ ] Build a UI for upload, search, chat and citation inspection.
- [ ] Support document deletion, reindexing and persistent conversation history.
- [ ] Add study features such as summaries, quizzes and study guides grounded in selected sources.

**Acceptance:** Use the application for a real study session without manually running individual pipeline scripts.

## Milestone 7 — Reliability and deployment

- [ ] Add automated regression and integration tests across the pipeline.
- [ ] Add configuration management, structured logging and clear failure reporting.
- [ ] Support large-document ingestion with bounded memory and recoverable processing.
- [ ] Document setup, backup, restore and index rebuilding.
- [ ] Restrict network access and protect private document data.
- [ ] Package for reproducible local deployment; evaluate VM/container deployment when useful.

**Acceptance:** Reinstall or restore the application, recover its library and repeat the core workflows reliably.

## Milestone 8 — Multi-Model Inference — High Priority

### Provider-independent inference interface
- Abstract model selection so users can switch between local models and external APIs without code changes
- Support multiple local models (e.g., Gemma 12B, Llama 3 variants, Mistral)
- Support external API providers (OpenAI-compatible endpoints, Anthropic, etc.)
- Manual model selection via CLI or config file

### Task-based automatic model routing
- Route simple queries to smaller/faster models
- Route complex reasoning tasks to larger models with more context
- Auto-select based on token budget and available resources
- Implement model fallback mechanisms (try Model A → fallback to Model B)
- Track costs and performance for each model per task
- Implement privacy controls for external inference (redact sensitive info before sending)

### Model-specific context management
- Handle different context window sizes across models
- Implement intelligent context trimming/prioritization per model
- Track which model was used for each query with metadata

## Current task

See [PROJECT_STATE.md](PROJECT_STATE.md) for the current task and its verification status.

## Decisions still open

UI framework, advanced PDF extraction/OCR tools and final deployment architecture. Select these when their respective milestones are reached. No fixed delivery dates are assumed.

## Roadmap maintenance

Update this file when a milestone is verified or a requirement changes. Record new ideas in the appropriate milestone without interrupting the current task. Mark items complete only when acceptance criteria are supported by evidence.
