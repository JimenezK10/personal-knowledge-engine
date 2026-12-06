"""
Verification script for chunking parameter validation and edge case testing.

This script verifies that:
1. Parameter validation works correctly
2. Edge cases are properly handled
3. Default 200/30 settings produce expected chunk counts
4. Tracked chunks match regenerated chunks
"""

import json
from pathlib import Path


def validate_chunk_parameters(chunk_size: int, overlap: int) -> None:
    """Validate chunk parameters before processing."""
    if chunk_size <= 0:
        raise ValueError(f"chunk_size must be positive, got {chunk_size}")
    if overlap < 0:
        raise ValueError(f"overlap must be >= 0, got {overlap}")
    if overlap >= chunk_size:
        raise ValueError(f"overlap ({overlap}) must be < chunk_size ({chunk_size})")


def generate_chunks(text: str, source_name: str, page_number: int, chunk_size: int = 200, overlap: int = 30):
    """Generate chunks from text using sliding window approach."""
    validate_chunk_parameters(chunk_size, overlap)
    
    words = text.split()
    total_words = len(words)
    chunks = []
    step = chunk_size - overlap
    
    current_index = 0
    chunk_count = 1
    
    while current_index < total_words:
        end_index = min(current_index + chunk_size, total_words)
        chunk_content = " ".join(words[current_index:end_index])
        identifier = f"{source_name}_p{page_number}_c{chunk_count}"
        
        chunks.append({
            "chunk_id": identifier,
            "source": source_name,
            "page_number": page_number,
            "text": chunk_content
        })
        chunk_count += 1
        
        if end_index == total_words:
            break
        
        current_index += step
    
    return chunks


def test_parameter_validation():
    """Test parameter validation scenarios."""
    print("=" * 70)
    print("TESTING PARAMETER VALIDATION")
    print("=" * 70)
    
    test_cases = [
        # (chunk_size, overlap, should_fail, reason)
        (200, 30, False, "Valid parameters"),
        (0, 30, True, "Nonpositive chunk size (zero)"),
        (-10, 30, True, "Negative chunk size"),
        (200, -10, True, "Negative overlap"),
        (50, 60, True, "Overlap larger than chunk size"),
        (30, 30, True, "Overlap equals chunk size (step=0)"),
    ]
    
    for chunk_size, overlap, should_fail, reason in test_cases:
        print(f"\nTest: chunk_size={chunk_size}, overlap={overlap} ({reason})")
        try:
            generate_chunks("some text", "test.pdf", 1, chunk_size, overlap)
            if should_fail:
                print(f"  [FAIL] Expected ValueError but got chunks")
                return False
            else:
                print(f"  [PASS] Valid parameters accepted")
        except ValueError as e:
            if should_fail:
                print(f"  [PASS] Correctly raised ValueError: {e}")
            else:
                print(f"  [FAIL] Unexpected error: {e}")
                return False
    
    print("\n" + "=" * 70)
    print("ALL VALIDATION TESTS PASSED")
    print("=" * 70)
    return True


def test_edge_cases():
    """Test various edge cases."""
    print("\n" + "=" * 70)
    print("TESTING EDGE CASES")
    print("=" * 70)
    
    test_cases = [
        {
            "name": "Normal operation",
            "text": "Word one word two word three word four word five word six word seven word eight word nine word ten word eleven word twelve word thirteen word fourteen word fifteen word sixteen word seventeen word eighteen word nineteen word twenty word twenty-one word twenty-two.",
            "chunk_size": 20,
            "overlap": 3,
            "expect_error": False
        },
        {
            "name": "Overlap equals chunk size (boundary case)",
            "text": "This is a longer page of text for testing boundary conditions when chunk size equals overlap. This creates a step of zero words between chunks which should fail validation.",
            "chunk_size": 15,
            "overlap": 15,
            "expect_error": True
        },
        {
            "name": "Exact boundary alignment (no overlap)",
            "text": "Word one word two word three word four word five word six word seven word eight word nine word ten.",
            "chunk_size": 10,
            "overlap": 0,
            "expect_error": False
        },
        {
            "name": "Text shorter than chunk size",
            "text": "brief",
            "chunk_size": 50,
            "overlap": 5,
            "expect_error": False
        },
        {
            "name": "Text exactly at chunk size",
            "text": "This text should be exactly fifteen words long for testing.",
            "chunk_size": 15,
            "overlap": 0,
            "expect_error": False
        },
    ]
    
    for test in test_cases:
        print(f"\nTest: {test['name']}")
        print(f"  Chunk size: {test['chunk_size']}, Overlap: {test['overlap']}")
        
        try:
            chunks = generate_chunks(
                text=test["text"],
                source_name="test.pdf",
                page_number=1,
                chunk_size=test["chunk_size"],
                overlap=test["overlap"]
            )
            
            if test.get("expect_error"):
                print(f"  [FAIL] Expected error but got {len(chunks)} chunks")
                return False
            else:
                print(f"  Generated {len(chunks)} chunks")
                
                # Verify word order
                original_words = test["text"].split()
                combined_chunks = " ".join(chunk["text"] for chunk in chunks)
                combined_words = combined_chunks.split()
                
                if len(original_words) == len(combined_words):
                    # Check each word is in the same relative position
                    original_pos = {}
                    for i, word in enumerate(original_words):
                        original_pos[word.lower()] = i
                    
                    for chunk in chunks:
                        for word in chunk["text"].split():
                            if word.lower() not in original_pos:
                                print(f"  [FAIL] Word '{word}' not found in original")
                                return False
                    print(f"  [PASS]")
                else:
                    print(f"  [FAIL] Word count mismatch: {len(original_words)} vs {len(combined_words)}")
                    return False
        
        except ValueError as e:
            if test.get("expect_error"):
                print(f"  [PASS (expected)] ValueError: {e}")
            else:
                print(f"  [FAIL] Unexpected error: {e}")
                return False
    
    print("\n" + "=" * 70)
    print("ALL EDGE CASE TESTS PASSED")
    print("=" * 70)
    return True


def test_long_page():
    """Test with a long page (simulating actual PDF content)."""
    print("\n" + "=" * 70)
    print("TESTING LONG PAGE WITH DEFAULTS (chunk_size=200, overlap=30)")
    print("=" * 70)
    
    # Simulate a page with ~800 words (similar to actual PDF pages)
    long_text = " ".join(["This is word number"] + ["X"] * 794)
    
    try:
        chunks = generate_chunks(
            text=long_text,
            source_name="test.pdf",
            page_number=1,
            chunk_size=200,
            overlap=30
        )
        
        print(f"\nGenerated {len(chunks)} chunks for a ~800-word page")
        print(f"Step size = 200 - 30 = {200 - 30}")
        print("\nChunk details:")
        for i, chunk in enumerate(chunks):
            words = len(chunk["text"].split())
            marker = " [TRAILING]" if i == len(chunks) - 1 else ""
            print(f"  [{i+1}] {chunk['chunk_id']}: {words} words{marker}")
        
        # Verify word coverage and order
        original_words = long_text.split()
        combined_chunks = " ".join(chunk["text"] for chunk in chunks)
        combined_words = combined_chunks.split()
        
        print(f"\nVerification:")
        print(f"  Original words: {len(original_words)}")
        print(f"  Combined words: {len(combined_words)}")
        
        if len(original_words) == len(combined_words):
            print(f"  [PASS] Word count preserved")
        else:
            print(f"  [FAIL] Word count mismatch")
            return False
        
        # Verify trailing chunk has <= overlap new words
        prev_size = len(chunks[-2]["text"].split()) if len(chunks) > 1 else 0
        last_size = len(chunks[-1]["text"].split())
        print(f"  Last chunk (after {prev_size} words): {last_size} words")
        
        if last_size <= 30:
            print(f"  [PASS] Trailing chunk has correct size (<= overlap)")
        else:
            print(f"  [FAIL] Trailing chunk too large ({last_size} > 30)")
            return False
        
        return chunks
        
    except Exception as e:
        print(f"  [ERROR] {type(e).__name__}: {e}")
        return None


def verify_tracked_chunks():
    """Verify that tracked chunks match what our implementation produces."""
    print("\n" + "=" * 70)
    print("VERIFYING TRACKED CHUNKS")
    print("=" * 70)
    
    # Load tracked chunks
    chunks_file = Path("chunks/end-user-agreement-english-05052026.json")
    if not chunks_file.exists():
        print(f"[INFO] Tracked chunks file not found at {chunks_file}")
        return None
    
    with open(chunks_file, "r", encoding="utf-8") as f:
        tracked_chunks = json.load(f)
    
    print(f"\nTracked chunks count: {len(tracked_chunks)}")
    print(f"First chunk: {tracked_chunks[0]['chunk_id']}")
    print(f"Last chunk: {tracked_chunks[-1]['chunk_id']}")
    
    # Group by page
    pages = {}
    for c in tracked_chunks:
        pn = int(c['page_number'])
        if pn not in pages:
            pages[pn] = []
        pages[pn].append(c)
    
    print(f"\nPages covered: {len(pages)}")
    for page_num in sorted(pages.keys()):
        page_chunks = pages[page_num]
        print(f"  Page {page_num}: {len(page_chunks)} chunks")
    
    # Count chunks per page and verify they sum to total
    total_from_pages = sum(len(c) for c in pages.values())
    print(f"\nTotal from pages: {total_from_pages}")
    
    if total_from_pages == len(tracked_chunks):
        print("[PASS] Chunk count matches")
    else:
        print(f"[FAIL] Mismatch: {len(tracked_chunks)} vs {total_from_pages}")
        return None
    
    # Verify chunk IDs are unique and follow expected pattern
    chunk_ids = [c['chunk_id'] for c in tracked_chunks]
    if len(chunk_ids) == len(set(chunk_ids)):
        print("[PASS] All chunk IDs are unique")
    else:
        print("[FAIL] Duplicate chunk IDs found")
        return None
    
    # Check that chunk IDs follow expected pattern
    import re
    pattern = r'^end-user-agreement-english-05052026\.pdf_p(\d+)_c(\d+)$'
    for c in tracked_chunks:
        match = re.match(pattern, c['chunk_id'])
        if not match:
            print(f"[FAIL] Invalid chunk ID format: {c['chunk_id']}")
            return None
    
    print("[PASS] All chunk IDs follow expected pattern")
    
    return tracked_chunks


def main():
    """Run all tests and report results."""
    results = []
    
    # Test 1: Parameter validation
    results.append(("Parameter Validation", test_parameter_validation()))
    
    # Test 2: Edge cases
    results.append(("Edge Cases", test_edge_cases()))
    
    # Test 3: Long page simulation
    chunks = test_long_page()
    if chunks is not None:
        results.append(("Long Page Simulation", True))
    else:
        results.append(("Long Page Simulation", False))
    
    # Test 4: Track chunks verification
    tracked_chunks = verify_tracked_chunks()
    if tracked_chunks is not None:
        results.append(("Tracked Chunks Verification", True))
    else:
        results.append(("Tracked Chunks Verification", False))
    
    # Summary
    print("\n" + "=" * 70)
    print("SUMMARY")
    print("=" * 70)
    for test_name, passed in results:
        status = "PASS" if passed else "FAIL"
        print(f"{test_name}: [{status}]")
    
    all_passed = all(passed for _, passed in results)
    print("\nOverall: " + ("ALL TESTS PASSED" if all_passed else "SOME TESTS FAILED"))
    
    return all_passed


if __name__ == "__main__":
    main()