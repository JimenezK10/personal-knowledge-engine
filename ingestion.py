import pymupdf
import json
from hashlib import sha256
from os.path import normcase
from pathlib import Path
from tempfile import NamedTemporaryFile
from typing import Dict

def extract_text_from_pdf(file_path: str) -> Dict[int, str]:
    """
    Extracts text from a PDF document and returns it as a dictionary.
    The keys are 1-based page numbers and values are the corresponding text content.

    Args:
        file_path (str): The path to the PDF file.

    Returns:
        Dict[int, str]: A dictionary mapping page numbers to extracted text.

    Raises:
        FileNotFoundError: If the provided path is not a valid file.
        ValueError: If an error occurs during the extraction process from PyMuPDF.
    """
    path = Path(file_path)
    if not path.is_file():
        raise FileNotFoundError(f"The path provided is not a file: {file_path}")

    extracted_data: Dict[int, str] = {}

    try:
        # Use PyMuPDF to open the document. 
        # Note: pymupdf is the modern package name for what was previously 'fitz'.
        with pymupdf.open(str(path)) as doc:
            # Iterate through each page in the document.
            for i, page in enumerate(doc):
                # Extract text from the current page.
                page_text = page.get_text()
                # Use 1-based indexing for page numbers to be human-friendly.
                extracted_data[i + 1] = page_text
    except Exception as e:
        # Provide context about what went wrong during the extraction process.
        raise ValueError(f"Failed to extract text from PDF at {file_path}. Error: {str(e)}")

    return extracted_data


def save_to_json(data: Dict[int, str], original_path: str | Path, *,
                 library_root: str | Path = ".", data_dir: str | Path = "data") -> None:
    """Save extracted pages with a document ID derived from the source's library path."""
    source = Path(original_path).resolve()
    relative_path = source.relative_to(Path(library_root).resolve())
    source_path = relative_path.as_posix()
    document_key = Path(normcase(str(relative_path))).as_posix()
    document_id = sha256(document_key.encode("utf-8")).hexdigest()

    data_dir = Path(data_dir)
    data_dir.mkdir(parents=True, exist_ok=True)
    output_payload = {
        "filename": source.name,
        "source_path": source_path,
        "document_id": document_id,
        "content": data,
    }

    target_path = data_dir / f"{document_id}.json"
    writer = NamedTemporaryFile("w", encoding="utf-8", dir=data_dir, delete=False)
    temporary_path = Path(writer.name)
    try:
        with writer:
            json.dump(output_payload, writer, indent=4, ensure_ascii=False)
        temporary_path.replace(target_path)
    finally:
        temporary_path.unlink(missing_ok=True)

    print(f"Successfully saved extracted data to {target_path}")


if __name__ == "__main__":
    # Example path for local testing.
    input_pdf = "end-user-agreement-english-05052026.pdf"
    
    try:
        # 1. Extract the text from the PDF.
        extracted_data = extract_text_from_pdf(input_pdf)
        
        # Log some information for verification during manual execution.
        print(f"Successfully extracted {len(extracted_data)} pages.")

        # 2. Persist the results to a JSON file in the 'data' folder.
        save_to_json(extracted_data, input_pdf)
    except Exception as e:
        print(f"An error occurred during processing: {e}")
