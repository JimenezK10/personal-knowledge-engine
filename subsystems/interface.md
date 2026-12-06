# Interface

## Purpose and dependencies

Expose document questions and source inspection to the user. The planned question CLI depends on retrieval and inference. The planned library and study experience also depend on ingestion and index lifecycle operations.

## Contracts and configuration

The document question CLI accepts a question and prints verified quotes with filename or library-relative path and page number. An insufficient-evidence result exits with code 0. CLI argument errors exit with code 2, and runtime failures exit with code 1.

## Ask a document question

Run from the repository root with a populated ChromaDB collection, the local MiniLM cache, and Gemma loaded in LM Studio. The requirements extend the retrieval dependencies with the LM Studio SDK. [Milestone 4 requirements](../requirements-m4.txt)

```powershell
.\.venv\chroma-check\Scripts\python.exe -B -m pip install -r requirements-m4.txt
lms server start
lms load google/gemma-4-12b --context-length 4096 --identifier google/gemma-4-12b
.\.venv\chroma-check\Scripts\python.exe -B rag.py ask "What does the manual say about setup?" --collection-name documents_minilm
```

Use `--path` to select the index store, `--document-id` to limit the source, and `--model` to select a loaded LM Studio model. Run `rag.py ask --help` for the remaining settings.

## Status and decisions

The Milestone 3 [retrieval command](retrieval.md#search-from-the-terminal) inspects ranked passages and scores. The Milestone 4 command uses those passages to produce cited excerpts. The library, API, and UI are part of Milestone 6. See [ROADMAP.md](../ROADMAP.md).

## Limitations and pending work

Document upload, graphical source selection and citation inspection, library maintenance, and study workflows remain planned.

## Verification and recent changes

The live Milestone 4 test exercised a cited answer, an unsupported question, an unavailable model, and an empty search through `rag.py ask`. See the [command and results](inference.md#verification-and-recent-changes).
