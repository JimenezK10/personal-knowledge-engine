"""Regression tests for the production chunking module."""

from importlib.util import find_spec
import json
import os
from pathlib import Path
import tempfile
import unittest

from chunking import generate_chunks, process_data_directory


FIXTURES = Path(__file__).resolve().parent / "fixtures"
ROOT = FIXTURES.parents[1]
FIXTURE = "end-user-agreement-english-05052026.json"


class ChunkingTests(unittest.TestCase):
    def test_invalid_settings(self):
        text = "one two three four five six seven"
        for size, overlap in [(0, 0), (-1, 0), (5, -1), (5, 5), (5, 6)]:
            with self.subTest(size=size, overlap=overlap):
                with self.assertRaises(ValueError):
                    generate_chunks(text, "test.pdf", 1, size, overlap)

    def test_empty_and_short_pages(self):
        for text, expected in [("", []), (" \n\t ", []), ("one", ["one"])]:
            with self.subTest(text=text):
                chunks = generate_chunks(text, "test.pdf", 1, 5, 2)
                self.assertEqual([chunk["text"] for chunk in chunks], expected)

    def test_exact_window_boundaries(self):
        cases = [
            ("one two three four five", 2, ["one two three four five"]),
            ("one two three four five six", 2, ["one two three four five", "four five six"]),
            ("one two three four five six seven eight", 2,
             ["one two three four five", "four five six seven eight"]),
            ("one two three four five six seven eight nine ten", 0,
             ["one two three four five", "six seven eight nine ten"]),
        ]
        for text, overlap, expected in cases:
            with self.subTest(text=text, overlap=overlap):
                chunks = generate_chunks(text, "test.pdf", 1, 5, overlap)
                self.assertEqual([chunk["text"] for chunk in chunks], expected)

    def test_overlap_preserves_repeated_words_and_metadata(self):
        text = "Go go stop go wait wait stop go"
        chunks = generate_chunks(text, "test.pdf", 7, 4, 2)
        self.assertEqual(
            chunks,
            [
                {"chunk_id": "test.pdf_p7_c1", "source": "test.pdf",
                 "page_number": 7, "text": "Go go stop go"},
                {"chunk_id": "test.pdf_p7_c2", "source": "test.pdf",
                 "page_number": 7, "text": "stop go wait wait"},
                {"chunk_id": "test.pdf_p7_c3", "source": "test.pdf",
                 "page_number": 7, "text": "wait wait stop go"},
            ],
        )
        words = [chunk["text"].split() for chunk in chunks]
        self.assertEqual(words[0] + words[1][2:] + words[2][2:], text.split())

    def test_default_output_matches_synthetic_fixture(self):
        name = "sample.json"
        actual = self.process_fixture(FIXTURES / "extracted" / name)
        expected = json.loads((FIXTURES / "expected" / name).read_text(encoding="utf-8"))
        self.assertEqual(actual, expected)

    @unittest.skipUnless(find_spec("pymupdf"), "PyMuPDF is required for ingestion")
    def test_same_named_documents_keep_distinct_ids_through_chunking(self):
        from ingestion import save_to_json

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            library = root / "library"
            data = root / "data"
            chunks = root / "chunks"
            first = library / "course-a" / "manual.pdf"
            second = library / "course-b" / "manual.pdf"
            for source in (first, second):
                source.parent.mkdir(parents=True)
                source.touch()

            save_to_json({1: "Original first manual."}, first,
                         library_root=library, data_dir=data)
            save_to_json({1: "Second manual."}, second,
                         library_root=library, data_dir=data)
            process_data_directory(data, chunks)
            original = self.read_indexable_chunks(chunks)

            save_to_json({1: "Edited first manual."}, first,
                         library_root=library, data_dir=data)
            process_data_directory(data, chunks)
            updated = self.read_indexable_chunks(chunks)

            process_data_directory(data, chunks, chunk_size=2, overlap=0)
            first_document_id = updated["course-a/manual.pdf"]["document_id"]
            rechunked = json.loads(
                (chunks / f"{first_document_id}.json").read_text(encoding="utf-8")
            )

        self.assertEqual(set(original), {"course-a/manual.pdf", "course-b/manual.pdf"})
        self.assertEqual(original.keys(), updated.keys())
        self.assertEqual(len({chunk["document_id"] for chunk in original.values()}), 2)
        self.assertEqual(len({chunk["chunk_id"] for chunk in original.values()}), 2)
        self.assertEqual({chunk["source"] for chunk in original.values()}, {"manual.pdf"})
        for path, original_chunk in original.items():
            self.assertEqual(original_chunk["document_id"], updated[path]["document_id"])
        self.assertEqual(updated["course-a/manual.pdf"]["text"], "Edited first manual.")
        self.assertEqual(updated["course-b/manual.pdf"], original["course-b/manual.pdf"])
        self.assertEqual([chunk["text"] for chunk in rechunked], ["Edited first", "manual."])
        self.assertEqual({chunk["document_id"] for chunk in rechunked}, {first_document_id})

    def read_indexable_chunks(self, directory):
        records = [
            record for path in directory.glob("*.json")
            for record in json.loads(path.read_text(encoding="utf-8"))
        ]
        self.assertEqual(len(records), 2)
        return {record["source_path"]: record for record in records}

    @unittest.skipUnless(os.environ.get("PSE_TEST_LOCAL_SAMPLE") == "1",
                         "Set PSE_TEST_LOCAL_SAMPLE=1 to check the local extraction")
    def test_default_output_matches_local_sample(self):
        extraction = ROOT / "data" / FIXTURE
        self.assertTrue(extraction.is_file(), f"Missing local extraction fixture: {extraction}")
        pages = json.loads(extraction.read_text(encoding="utf-8"))["content"]
        self.assertEqual(len(pages), 28)
        expected = json.loads((FIXTURES / "local" / FIXTURE).read_text(encoding="utf-8"))
        actual = self.process_fixture(extraction)
        self.assertEqual(len(actual), 94)
        self.assertEqual(actual, expected)
        self.assertEqual(len({chunk["chunk_id"] for chunk in actual}), 94)

    def process_fixture(self, extraction):
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "source"
            source.mkdir()
            (source / extraction.name).write_bytes(extraction.read_bytes())
            target = Path(directory) / "output"
            process_data_directory(str(source), str(target))
            return json.loads((target / extraction.name).read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main(verbosity=2)
