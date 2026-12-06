import pymupdf
import json
from pathlib import Path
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


def save_to_json(data: Dict[int, str], original_path: str) -> None:
    """
    Persists extracted data to a JSON file in the 'data' directory.

    The saved structure includes the filename and the mapping of page numbers to text content.

    Args:
        data (Dict[int, str]): The dictionary of {page_number: text}.
        original_path (str): The original path of the PDF file for metadata extraction.
    """
    # Create 'data' directory if it doesn't exist.
    data_dir = Path("data")
    data_dir.mkdir(parents=True, exist_ok=True)

    # Prepare the final data structure for JSON serialization.
    output_payload = {
        "filename": str(Path(original_path).name),
        "content": data
    }

    # Determine the destination path (e.g., data/sample.json).
    file_stem = Path(original_path).stem
    target_path = data_dir / f"{file_stem}.json"

    # Write the content to a file using Python's built-in json library.
    # ensure_ascii=False allows for non-ASCII characters (like symbols or foreign languages) 
    # to be saved in their original form rather than escaped sequences.
    with open(target_path, "w", encoding="utf-8") as f:
        json.dump(output_payload, f, indent=4, ensure_ascii=False)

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
