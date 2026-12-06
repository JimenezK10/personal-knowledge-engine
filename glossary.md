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
- **Metadata** is structured information stored alongside a passage. **Provenance** is the ability to trace it back to its origin using fields such as `source` (the PDF filename), `source_path` (its path within the library), and `page_number`.
- **Library root** is the directory used as the starting point for source paths. If `library` is the root, the library-relative path of `library/course-a/manual.pdf` is `course-a/manual.pdf`.
- **Stable document ID** identifies one source document across indexing runs. Ingestion uses **SHA-256**, a hash function that returns the same digest for the same input, on the normalized library-relative path. This gives `course-a/manual.pdf` and `course-b/manual.pdf` different IDs. Editing a PDF at the same path keeps its ID. Moving or renaming it creates a new identity. See [ingestion](subsystems/ingestion.md).
- **Chunk ID** identifies one passage within a document. The suffix `guide.pdf_p8_c1` means the first chunk from page 8 of `guide.pdf`. Document-aware chunking prefixes the document ID, and the index preserves that chunk ID as `source_chunk_id` alongside its own revision-specific record ID.

## Embeddings and retrieval

Read [embeddings.py](embeddings.py) and [retrieval.py](retrieval.py) alongside these terms.

- **Vector** is an ordered list of numbers, such as `[1.0, 0.0]`. Its **dimension** is the number of coordinates, which is two in this example.
- **Embedding** is a vector that represents an input such as a text passage or question. An **encoder** produces it. MiniLM, loaded through Sentence Transformers, produces 384-dimensional vectors in this project. The deterministic encoder used in the restart test assigns fixed vectors to known inputs.
- **Embedding space** is the coordinate system in which vectors are compared. Encode chunks and questions with the same model and compatible settings so the coordinates have the same meaning.
- **Normalization** scales a nonzero vector to length 1 while preserving its direction. For example, `[3.0, 4.0]` becomes `[0.6, 0.8]`. The embedding code requests normalized vectors from the encoder.
- **Token** is a unit produced by a model's tokenizer, which can split a word into several pieces. **Truncation** discards input beyond the token limit. A 200-word technical chunk can exceed MiniLM's 256-token budget. The embedding engine counts tokens, including model-added tokens, and raises `ValueError` before encoding an oversized query or writing an oversized batch.
- **Vector index** is searchable stored data organized for comparing vectors. **ChromaDB** stores the project's vectors, text, IDs, and metadata in a named **collection**. **Persistence** means the collection can be reopened from disk after the writing process exits.
- **Explicit vector handoff** means the application passes computed vectors to the store. `EmbeddingEngine.add_chunks` encodes the texts and passes the resulting vectors in chunk order, so each vector is stored with the corresponding text and ID.
- **Retrieval** is selecting passages for a question. The **query embedding** represents the question, **top-k** caps the number of matches returned, and a **metadata filter** can restrict which passages qualify, for example by filename.
- **Distance and score** describe how a stored vector compares with the query vector. Smaller distances are closer. The current API reports a rounded negative distance as its score, so a larger score ranks higher. This score is a ranking value.
- **Distance cutoff** is the largest distance a match may have and still be returned. If none of the top candidates meets the cutoff, retrieval can report no matching passages. A cutoff describes similarity in a particular embedding space and distance metric.
- **Document snapshot** is the full set of chunks for one document at a given revision. `EmbeddingEngine.index_document` expects the whole set, including any passages that stayed the same.
- **Idempotency** means repeating an operation has the same effect as doing it once. Indexing the same document snapshot again reuses the existing records and avoids duplicates.
- **Reindexing** updates or rebuilds records after a change. If a document goes from three chunks to two, the writer stores the replacement snapshot and then removes the old passages for that document. Changing the embedding model calls for rebuilding in a fresh collection. See the [indexing workflow](subsystems/retrieval.md#document-indexing-and-reindexing).

## Reading the Python and tests

- **Type hint** documents the expected type. `list[float]` means a list of floating-point numbers, and `Optional[str]` allows a string or `None`. Python does not automatically enforce ordinary type hints at runtime.
- **Keyword-only argument** must be passed by name. In the method signature `add_chunks(chunks, ids=None, *, embeddings)`, the `*` marks `embeddings` as keyword-only. A caller supplies it as `embeddings=vectors`.
- **Dependency injection** means passing in an object a component uses. The restart test passes `encoder=DeterministicEncoder()` to the embedding engine, letting the same storage code run with fixed vectors and real ChromaDB.
- **Fixture** is known data or setup a test uses, such as the synthetic passages and vectors in [tests/test_retrieval.py](tests/test_retrieval.py).
- **Regression test** catches behavior that breaks after a change. An **integration test** exercises components together. The restart test does both by writing through the embedding engine and querying through the retrieval engine in a fresh process.
- **Dependency-gated test** runs when its required packages are available. The storage integration skips when ChromaDB is absent. The real-model check also requires Sentence Transformers and an explicit opt-in.

## Evaluating retrieval

- **Known-answer and unanswerable queries** are two kinds of cases for testing retrieval. A known-answer case labels a passage that supports the answer. An unanswerable case asks something for which the indexed sources offer no supporting passage.
- **Hit rate at k** is the fraction of known-answer queries with a labeled supporting passage in the first `k` results. If three of four queries retrieve support in the first three results, hit rate at 3 is 75%.
- **Calibration set** contains the examples used to choose a setting such as a distance cutoff. A **holdout set** contains separate examples used to check the chosen setting. See the [retrieval evaluation fixture](tests/fixtures/retrieval_quality.json).

## PowerShell used in the retrieval walkthrough

### Set up the session

```powershell
$pkePython = ".\.venv\chroma-check\Scripts\python.exe"
$env:HF_HUB_CACHE = (Resolve-Path ".venv\chroma-check\model-cache").Path
$env:HF_HUB_OFFLINE = "1"
$pkeStore = Join-Path $env:TEMP ("pke-manual-" + [guid]::NewGuid().ToString("N"))
```

- **Variable and assignment** use `$name = value`. `$pkePython` holds the path to the Python executable in the project's virtual environment, and `$pkeStore` holds the path for the sample index. The leading `.` in the executable path means the current directory, so run the example from the repo root.
- **Environment variable** uses `$env:NAME`. Python processes started from this PowerShell session inherit these values. `HF_HUB_CACHE` points Hugging Face to the local model cache, `HF_HUB_OFFLINE="1"` tells it to use offline mode, and `TEMP` provides the user's temporary directory.
- **Cmdlet** is a PowerShell command such as `Resolve-Path` or `Join-Path`. Parentheses run `Resolve-Path` first, and `.Path` takes the path string from its result. `Join-Path` combines the temp directory and the generated folder name. ChromaDB creates the store when the indexing step runs.
- **GUID** is an identifier used here to give each test store a fresh name. `[guid]::NewGuid()` calls a method on the GUID type. `.ToString("N")` formats the result as hexadecimal digits without hyphens, and `+` joins it to the `pke-manual-` prefix.

### Run Python and pass arguments

```powershell
& $pkePython -B -c "import runpy, sys; runpy.run_path('tests/test_retrieval.py')['evaluate_retrieval_quality'](sys.argv[1])" $pkeStore
& $pkePython -B retrieval.py "How does a B-tree find keys between two bounds?" --path $pkeStore --collection-name retrieval_quality --document-id databases --top-k 1
```

- **Call operator** is the `&` in `& $pkePython`. It runs the executable whose path is stored in the variable.
- **Quoting** keeps text with spaces together as one argument. In the first command, the double quotes group the inline Python program and its inner single quotes are Python string delimiters. In the second command, double quotes pass the full question as one argument.
- **Python flags** come before the program being run. `-B` disables writing Python bytecode cache files. `-c` tells Python to run the inline program, which uses `runpy.run_path` to load the test helper and `sys.argv[1]` to read the store path passed after the program.
- **Positional argument** is a value the program interprets by its position. After `retrieval.py`, the question is positional. **Named options** use flags such as `--path` for the store location, `--collection-name` for the searchable collection, `--document-id` to scope the search, `--top-k` to cap the results, and `--max-distance` to apply the optional distance cutoff.

## Local answer generation

- **RAG (retrieval-augmented generation)** retrieves relevant passages and supplies them to a language model as context for answering. MiniLM encodes the search query. Gemma selects evidence from the resulting passages.
- **Prompt and context window** describe the input sent to the model and how many tokens the loaded model can hold. The **prompt budget** limits input tokens and leaves room for output. The app counts the question, instructions, and candidate passages after applying the model's chat template.
- **Extractive answer** is an answer made from excerpts. The app checks that each proposed quote exists in the indicated passage and uses its stored source and page as the citation. This ties the output to verifiable **provenance**.
- **Insufficient evidence** means the app has no verified quote to show. A passage can be close enough to retrieve and still lack the fact needed to answer the question.
- **Prompt injection in a document** occurs when source text tries to act as an instruction to the model. Inference sends passages as data, tells the model to ignore embedded instructions, and checks any returned quotes against the supplied passages.

## Terms for later milestones

- **Hybrid search and reranking** are planned options for improving retrieval. Hybrid search combines signals such as keyword matching and vector similarity. Reranking rescores an initial set of candidates to change their order.
- **OCR (optical character recognition)** turns text visible in an image, such as a scanned page, into machine-readable text. It is part of the planned textbook ingestion work.

See [ROADMAP.md](ROADMAP.md) for the milestones that use these concepts.
