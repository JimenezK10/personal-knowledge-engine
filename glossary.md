# Personal Knowledge Engine glossary

The project turns a PDF into searchable passages. Follow the terms below in the same order as the code processes a document. See [PROJECT_STATE.md](PROJECT_STATE.md) for what has been verified and what is still open.

```text
PDF → extracted page text → chunks → embeddings → ChromaDB
Question → query embedding → vector search → ranked passages with page references
```

## Ingestion and chunking

Read [ingestion.py](ingestion.py) and [chunking.py](chunking.py) alongside these terms.

- **Ingestion** is the process of bringing a source document into the system. Here it starts by extracting text from a PDF and saving the text for each page.
- **Raw extraction** is the text as saved by the extraction step. Chunks and vectors are **derived data** that can be rebuilt from earlier outputs. Keeping the extraction makes it possible to change chunking without reopening the PDF.
- **JSON** is a text format for structured data. The extraction file maps page numbers to text. JSON object keys are strings, so a page numbered `8` in Python appears as the key `"8"` in the file.
- **Chunk** is a passage stored and searched as one unit. Current chunks stay within a single PDF page and use a default size of up to 200 whitespace-separated words.
- **Sliding window** is a range of words that moves through the page. **Overlap** is the number of words shared by consecutive windows. The defaults of 200 words and 30 words of overlap give a step of 170 words. For a smaller example, a size of four and an overlap of one split `A B C D E F G` into `A B C D` and `D E F G`.
- **Metadata** is structured information stored alongside the passage, such as `source` and `page_number`. **Provenance** is the ability to trace the passage back to its origin using that information.
- **Chunk ID** identifies one passage in the index. For example, `guide.pdf_p8_c1` means the first chunk from page 8 of `guide.pdf`. A **stable document ID** identifies the source document across indexing runs and helps distinguish documents that share a filename. Stable document identity is still open.

## Embeddings and retrieval

Read [embeddings.py](embeddings.py) and [retrieval.py](retrieval.py) alongside these terms.

- **Vector** is an ordered list of numbers, such as `[1.0, 0.0]`. Its **dimension** is the number of coordinates, which is two in this example.
- **Embedding** is a vector that represents an input such as a text passage or question. An **encoder** produces it. The current model choice is MiniLM, loaded through Sentence Transformers. The deterministic encoder used in the restart test assigns fixed vectors to known inputs.
- **Embedding space** is the coordinate system in which vectors are compared. Encode chunks and questions with the same model and compatible settings so the coordinates have the same meaning.
- **Normalization** scales a nonzero vector to length 1 while preserving its direction. For example, `[3.0, 4.0]` becomes `[0.6, 0.8]`. The embedding code requests normalized vectors from the encoder.
- **Token** is a unit produced by a model's tokenizer, which can split a word into several pieces. **Truncation** discards input that exceeds the model's token limit. A 200-word chunk can contain more than 200 tokens, so chunk length in words alone does not establish that all its text reaches the model.
- **Vector index** is searchable stored data organized for comparing vectors. **ChromaDB** stores the project's vectors, text, IDs, and metadata in a named **collection**. **Persistence** means the collection can be reopened from disk after the writing process exits.
- **Explicit vector handoff** means the application passes computed vectors to the store. `EmbeddingEngine.add_chunks` encodes the texts and passes the resulting vectors in chunk order, so each vector is stored with the corresponding text and ID.
- **Retrieval** is selecting passages for a question. The **query embedding** represents the question, **top-k** caps the number of matches returned, and a **metadata filter** can restrict which passages qualify, for example by filename.
- **Distance and score** describe how a stored vector compares with the query vector. Smaller distances are closer. The current API reports a rounded negative distance as its score, so a larger score ranks higher. This score is a ranking value.
- **Reindexing** means rebuilding or updating stored records after source text, chunking, or embedding settings change. The roadmap also calls for preventing duplicate entries across indexing runs.

## Reading the Python and tests

- **Type hint** documents the expected type. `list[float]` means a list of floating-point numbers, and `Optional[str]` allows a string or `None`. Python does not automatically enforce ordinary type hints at runtime.
- **Keyword-only argument** must be passed by name. In the method signature `add_chunks(chunks, ids=None, *, embeddings)`, the `*` marks `embeddings` as keyword-only. A caller supplies it as `embeddings=vectors`.
- **Dependency injection** means passing in an object a component uses. The restart test passes `encoder=DeterministicEncoder()` to the embedding engine, letting the same storage code run with fixed vectors and real ChromaDB.
- **Fixture** is known data or setup a test uses, such as the synthetic passages and vectors in [tests/test_retrieval.py](tests/test_retrieval.py).
- **Regression test** catches behavior that breaks after a change. An **integration test** exercises components together. The restart test does both by writing through the embedding engine and querying through the retrieval engine in a fresh process.
- **Dependency-gated test** runs when its required packages are available. The storage integration skips when ChromaDB is absent. The real-model check also requires Sentence Transformers and an explicit opt-in.

## Terms for later milestones

- **RAG (retrieval-augmented generation)** retrieves relevant passages and supplies them to a language model as context for answering. The current work verifies parts of retrieval and storage. Answer generation is planned.
- **Grounding and citations** tie an answer's claims to source evidence. A citation can point to a PDF page using the passage's provenance.
- **Hybrid search and reranking** are planned options for improving retrieval. Hybrid search combines signals such as keyword matching and vector similarity. Reranking rescores an initial set of candidates to change their order.
- **OCR (optical character recognition)** turns text visible in an image, such as a scanned page, into machine-readable text. It is part of the planned textbook ingestion work.

See [ROADMAP.md](ROADMAP.md) for the milestones that use these concepts.
