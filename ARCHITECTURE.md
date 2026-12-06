# Architecture

| Owner | Boundary | Downstream consumer |
|---|---|---|
| [Ingestion](subsystems/ingestion.md) | Source PDF → raw page text → derived chunk records | Retrieval |
| [Retrieval](subsystems/retrieval.md) | Chunk records → persistent vector index. Question → ranked source passages. | Inference and planned source inspection |
| [Inference](subsystems/inference.md) | Question and ranked passages → grounded answer with citations or insufficient evidence | Interface |
| [Interface](subsystems/interface.md) | User requests → pipeline calls and presentation | User |

The PDF-to-chunks path works as independently callable Python modules with a JSON handoff. The rest of the pipeline describes intended integration. Keep extraction, chunking, embedding, search, and generation independently replaceable. Preserve original documents and raw extraction, and make derived chunks and indexes rebuildable.

Carry source identity, page number, and chunk identity from preprocessing through indexing and retrieval so citations can be traced to the source. Index writes and queries must use a compatible embedding model and vector configuration. The persisted metadata mapping, stable document identity, and score semantics are pending integration work.

Local processing is the baseline. The roadmap's planned external inference path requires privacy controls before source material is sent. Provider interfaces, advanced extraction tooling, UI framework, and deployment choices remain open. The lead engineer approves significant architectural decisions.
