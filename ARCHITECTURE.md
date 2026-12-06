# Architecture

| Owner | Boundary | Downstream consumer |
|---|---|---|
| [Ingestion](subsystems/ingestion.md) | Source PDF → raw page text → derived chunk records | Retrieval |
| [Retrieval](subsystems/retrieval.md) | Chunk records → persistent vector index. Question → ranked source passages. | Inference and planned source inspection |
| [Inference](subsystems/inference.md) | Question and ranked passages → grounded answer with citations or insufficient evidence | Interface |
| [Interface](subsystems/interface.md) | User requests → pipeline calls and presentation | User |

The PDF-to-chunks path works as independently callable Python modules with a JSON handoff. The rest of the pipeline describes intended integration. Keep extraction, chunking, embedding, search, and generation independently replaceable. Preserve original documents and raw extraction, and make derived chunks and indexes rebuildable.

Carry source identity, page number, and chunk identity from preprocessing through indexing and retrieval so citations can be traced to the source. Ingestion hashes the normalized library-relative path into a stable document ID. Chunking carries that ID and the relative source path into the index. An edit at the same path keeps its document ID. A move or rename creates a new identity.

Ingestion sizes chunks by word count. The embedding layer checks the model's token budget and rejects oversized input before encoding or writing an indexing batch.

Retrieval indexes a complete chunk snapshot for a document. It writes replacements before removing stale passages, so a failed encoding leaves the previous snapshot available. Index writes and queries use a compatible embedding model and vector configuration. A changed embedding configuration uses a new collection. See the [retrieval lifecycle](subsystems/retrieval.md#document-indexing-and-reindexing).

Retrieval returns ranked candidate passages with source provenance. A document filter scopes the search, and an optional distance cutoff can produce an empty result. Inference sends the question and the passage text to the loopback LM Studio model as data, keeping filename and page metadata in the application. The model selects relevant excerpts, and inference validates the selected quotes before the CLI displays citations. See [inference](subsystems/inference.md).

Local processing is the baseline. The roadmap's planned external inference path requires privacy controls before source material is sent. Provider interfaces, advanced extraction tooling, UI framework, and deployment choices remain open. The lead engineer approves significant architectural decisions.

## Engineering responsibilities

The lead engineer owns project scope, milestone priorities, and significant architectural decisions. The reviewer prepares implementation context, plans work within that scope, owns test design, inspects changes, evaluates verification evidence, decides task acceptance, and owns subsystem state documentation.

Local implementation agents receive narrowly scoped instructions and edit only the authorized source files. They preserve interfaces unless a change is explicitly authorized and return their modifications and limitations to the reviewer. Conventional test runners and scripts execute tests and collect evidence. An independent debugging agent diagnoses complex failures for the reviewer. See [AGENTS.md](AGENTS.md) for the assignment, verification, and escalation workflow.
