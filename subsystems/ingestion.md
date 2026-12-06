# Ingestion

## Purpose and dependencies

Extract PDF text and produce rebuildable, page-local chunks with source provenance. [ingestion.py](../ingestion.py) uses PyMuPDF. [chunking.py](../chunking.py) uses the Python standard library and consumes extraction JSON. Retrieval consumes the resulting chunk files.

## Contracts and configuration

- `extract_text_from_pdf(path)` returns a mapping of 1-based integer page numbers to text. Missing files raise `FileNotFoundError`. Extraction failures raise `ValueError`.
- `save_to_json(pages, original_path)` writes UTF-8 `data/<stem>.json` with `filename` and `content`. JSON page keys are strings.
- `generate_chunks(text, source_name, page_number, chunk_size=200, overlap=30)` returns records with `chunk_id`, `source`, `page_number`, and `text`. IDs follow `<source>_p<page>_c<sequence>` with a 1-based sequence. The directory processor passes JSON page keys through as strings. Direct calls preserve the supplied page number.
- `process_data_directory(source_dir="data", target_dir="chunks")` writes one JSON array per input JSON with the same filename. These paths are relative to the working directory.

## Status and decisions

Baseline ingestion and chunking are implemented. Extraction and chunking are independently callable. Chunking splits on whitespace, stays within each page, and stops once a window reaches the end of the page. Raw extraction is kept separately from derived chunks.

## Limitations and pending work

- Basename-based paths and IDs can collide across documents. The roadmap assigns stable document identity to Milestone 2.
- Structure-aware extraction, OCR, textbook content types, and printed page labels are planned under Milestone 5.

## Verification and recent changes

On December 6, 2026, the reviewer matched the local PDF's 28 extracted pages to saved JSON and regenerated all 94 tracked chunks. IDs were unique and removing known overlap reproduced each page's ordered words. This checks consistency against PyMuPDF output for one PDF. It does not establish page-by-page fidelity to the rendered PDF.

The working-tree implementation now rejects nonpositive chunk sizes and overlaps outside the valid range with `ValueError`. The [regression suite](../tests/test_chunking.py) verified those cases, including equal size and overlap on a longer page, plus exact boundaries and ordered coverage with repeated words. The default run passed five tests with one opt-in check skipped. The opt-in run passed all six and reproduced the 94 expected chunks exactly. The [archived edge-case report](../docs/archive/EDGE_CASE_VERIFICATION.md) records the earlier run.

The latest committed change added the chunking baseline and tail handling. Last verified source commit: `1d8118dc139ed67ec53303f86ab479c6f1d35712` (the supplemental test evidence came from the working tree).
