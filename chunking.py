import json
from pathlib import Path
from typing import List, Dict, Any


def validate_chunk_parameters(chunk_size: int, overlap: int) -> None:
    """
    Validate chunk parameters before processing.

    Args:
        chunk_size: The target number of words per chunk.
        overlap: The number of words to overlap between consecutive chunks.

    Raises:
        ValueError: If chunk_size is not positive or if overlap is invalid.
    """
    if chunk_size <= 0:
        raise ValueError(f"chunk_size must be positive, got {chunk_size}")
    
    if overlap < 0:
        raise ValueError(f"overlap must be >= 0, got {overlap}")
    
    if overlap >= chunk_size:
        raise ValueError(f"overlap ({overlap}) must be < chunk_size ({chunk_size})")


def generate_chunks(
    text: str, 
    source_name: str, 
    page_number: int, 
    chunk_size: int = 200, 
    overlap: int = 30
) -> List[Dict[str, Any]]:
    """
    Splits a single page of text into multiple chunks using a sliding window approach.

    The algorithm ensures that chunking is done based on word count to avoid cutting off words.
    A "sliding window" with overlap ensures that context is preserved across the boundary 
    of two adjacent chunks.

    Args:
        text (str): The raw text extracted from a single page of a document.
        source_name (str): The original filename (e.g., 'manual.pdf').
        page_number (int): The 1-based index of the page.
        chunk_size (int): The target number of words per chunk.
        overlap (int): The number of words to overlap between consecutive chunks.

    Returns:
        List[Dict[str, Any]]: A list of dictionaries, where each dictionary represents a 
                               chunk with its metadata and content.

    Raises:
        ValueError: If chunk_size or overlap are invalid.
    """
    # Validate parameters before processing
    validate_chunk_parameters(chunk_size, overlap)

    # Split the text into individual words based on whitespace.
    words = text.split()
    total_words = len(words)
    chunks = []

    # The step size is determined by subtracting the overlap from the chunk size.
    # This ensures that each new chunk starts at a position that overlaps with 
    # the end of the previous one by exactly 'overlap' words.
    step = chunk_size - overlap

    current_index = 0
    chunk_count = 1
    
    while current_index < total_words:
        # Select the slice of words for the current chunk.
        end_index = min(current_index + chunk_size, total_words)
        chunk_content = " ".join(words[current_index:end_index])
        
        # Construct a unique identifier based on source name, page number, and sequence.
        # For example: manual_p1_c1
        identifier = f"{source_name}_p{page_number}_c{chunk_count}"
        
        chunks.append({
            "chunk_id": identifier,
            "source": source_name,
            "page_number": page_number,
            "text": chunk_content
        })
        chunk_count += 1

        # If this chunk already reached the end of the page, stop.
        # This prevents creating a redundant trailing chunk that would
        # contain only overlap / a few new words beyond the previous window.
        if end_index == total_words:
            break

        # Increment the index by the step size to move to the next window.
        current_index += step

    return chunks


def process_data_directory(source_dir: str | Path = "data", target_dir: str | Path = "chunks",
                           *, chunk_size: int = 200, overlap: int = 30) -> None:
    """
    Iterates through all JSON files in a source directory, processes the content
    into chunks, and saves the result into a target directory.

    Args:
        source_dir: Directory containing raw extracted text (JSON).
        target_dir: Directory for the chunk JSON files.
        chunk_size: Maximum words per chunk.
        overlap: Words shared by consecutive chunks on a page.
    """
    validate_chunk_parameters(chunk_size, overlap)
    source_path = Path(source_dir)
    target_path = Path(target_dir)

    # Ensure target directory exists.
    target_path.mkdir(parents=True, exist_ok=True)

    # Process every .json file in the source folder.
    for json_file in sorted(source_path.glob("*.json")):
        with open(json_file, "r", encoding="utf-8") as f:
            data = json.load(f)
        
        original_filename = data.get("filename", "unknown_file")
        content_map = data.get("content", {})
        document_id = data.get("document_id")

        all_chunks = []
        # Process each page in the content map.
        for page_num, text in content_map.items():
            # Generate chunks for this specific page.
            page_chunks = generate_chunks(
                text=text, 
                source_name=original_filename, 
                page_number=page_num,
                chunk_size=chunk_size,
                overlap=overlap,
            )
            if document_id is not None:
                for chunk in page_chunks:
                    chunk["chunk_id"] = f"{document_id}:{chunk['chunk_id']}"
                    chunk["document_id"] = document_id
                    chunk["source_path"] = data["source_path"]
            all_chunks.extend(page_chunks)

        # Define the output file name (same as input but in chunks folder).
        output_filename = json_file.name
        target_file = target_path / output_filename

        # Save the list of chunk objects to the new location.
        with open(target_file, "w", encoding="utf-8") as f:
            json.dump(all_chunks, f, indent=4, ensure_ascii=False)
        
        print(f"Processed {original_filename}: Created {len(all_chunks)} chunks in {target_file}")


if __name__ == "__main__":
    # Entry point for running the chunking process manually or from CLI.
    print("Starting chunk processing...")
    process_data_directory()
    print("Chunk processing complete.")
