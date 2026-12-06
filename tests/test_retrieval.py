"""Integration checks for the embedding and retrieval handoff."""

from copy import deepcopy
from importlib.util import find_spec
import json
import math
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch


CHUNKS = [
    {
        "chunk_id": "guide.pdf_p8_c1",
        "text": "Persistent storage works.",
        "source": "guide.pdf",
        "page_number": "8",
        "reviewed": True,
    },
    {
        "chunk_id": "manual.pdf_p2_c1",
        "text": "A competing passage.",
        "metadata": {"source": "manual.pdf", "page_number": 2},
    },
    {
        "chunk_id": "notes.pdf_p4_c1",
        "text": "An explicitly identified passage.",
        "source": "notes.pdf",
        "page_number": 4,
    },
]
VECTORS = [[1.0, 0.0], [0.0, 1.0], [-1.0, 0.0]]
COLLECTION = "restart_test"
QUALITY_COLLECTION = "retrieval_quality"
QUALITY_FIXTURE = Path(__file__).parent / "fixtures" / "retrieval_quality.json"


class DeterministicEncoder:
    def __init__(self):
        self.by_text = {
            chunk["text"]: vector for chunk, vector in zip(CHUNKS, VECTORS)
        }

    def encode(self, texts, *, normalize_embeddings, convert_to_numpy):
        import numpy as np

        assert normalize_embeddings and convert_to_numpy
        return np.array([self.by_text[text] for text in texts], dtype=np.float32)


def write_store(path):
    from embeddings import EmbeddingEngine, get_query_embedding_from_engine

    chunks = deepcopy(CHUNKS)
    engine = EmbeddingEngine(
        path=path, collection_name=COLLECTION, encoder=DeterministicEncoder()
    )
    engine.add_chunks(chunks[:2])
    engine.add_chunks(chunks[2:], ids=["override_id"])
    assert chunks == CHUNKS
    return [get_query_embedding_from_engine(engine, chunk["text"]) for chunk in chunks]


def read_store(path, query_vectors):
    from retrieval import RetrievalEngine

    reader = RetrievalEngine(path=path, collection_name=COLLECTION, top_k=1)
    return [reader.retrieve(vector) for vector in query_vectors]


def check_retrieval_controls(path):
    from retrieval import RetrievalEngine, retrieve

    check = unittest.TestCase()
    reader = RetrievalEngine(path=path, collection_name=COLLECTION, top_k=2)
    check.assertEqual(reader.retrieve(VECTORS[0]), [])
    reader.add_chunks([
        {"text": "first", "chunk_id": "a", "document_id": "doc-a", "page_number": 1},
        {"text": "second", "chunk_id": "b", "document_id": "doc-b", "page_number": 2},
    ], embeddings=VECTORS[:2])
    reader.collection.add(ids=["legacy"], embeddings=[VECTORS[2]], documents=["legacy"])

    check.assertEqual([hit["chunk_id"] for hit in reader.retrieve(VECTORS[0])], ["a", "b"])
    hits = reader.retrieve_top_k(VECTORS[0], 1, filter={"document_id": "doc-b"})
    check.assertEqual([hit["chunk_id"] for hit in hits], ["b"])
    check.assertNotIn("distance", hits[0])
    check.assertEqual(hits[0]["score"], -2.0)
    check.assertEqual(reader.retrieve(VECTORS[0], {"document_id": "missing"}), [])
    check.assertEqual(reader.retrieve(VECTORS[1], {"document_id": "doc-a"}, max_distance=1), [])
    exact = retrieve(VECTORS[0], reader.client, COLLECTION, max_distance=0)
    check.assertEqual([hit["chunk_id"] for hit in exact], ["a"])
    check.assertEqual(reader.retrieve(VECTORS[2], max_distance=0)[0]["metadata"], {})

    for invalid in (0, -1, True, 1.5):
        with check.assertRaises(ValueError):
            RetrievalEngine(client=reader.client, collection_name=COLLECTION, top_k=invalid)
        with check.assertRaises(ValueError):
            reader.retrieve_top_k(VECTORS[0], invalid)
    for invalid in (-1, math.nan, math.inf):
        with check.assertRaises(ValueError):
            reader.retrieve(VECTORS[0], max_distance=invalid)

    rounded = {
        "ids": [["a"]], "documents": [["first"]],
        "metadatas": [[{}]], "distances": [[0.10000004]],
    }
    with patch.object(reader.collection, "query", return_value=rounded):
        check.assertEqual(reader.retrieve(VECTORS[0], max_distance=0.1), [])
        check.assertEqual(len(reader.retrieve(VECTORS[0], max_distance=0.10000004)), 1)


def evaluate_retrieval_quality(path):
    from embeddings import EmbeddingEngine
    from retrieval import RetrievalEngine

    fixture = json.loads(QUALITY_FIXTURE.read_text(encoding="utf-8"))
    engine = EmbeddingEngine(path=path, collection_name=QUALITY_COLLECTION)
    for document in fixture["documents"]:
        source_path = document["source_path"]
        records = [
            {
                "chunk_id": passage["id"], "text": passage["text"],
                "source": Path(source_path).name, "source_path": source_path,
                "page_number": passage["page"],
            }
            for passage in document["passages"]
        ]
        engine.index_document(document["document_id"], records)

    reader = RetrievalEngine(path=path, collection_name=QUALITY_COLLECTION, top_k=3)
    groups = [fixture[name] for name in ("calibration", "holdout", "diagnostic")]
    cases = [case for group in groups for case in group]
    vectors = dict(zip(
        (case["id"] for case in cases),
        engine.embed_batch([case["question"] for case in cases]),
    ))
    baseline = {case["id"]: reader.retrieve(vectors[case["id"]]) for case in cases}
    supporting_distances = [
        hit["distance"] for case in fixture["calibration"] if case["support"] is not None
        for hit in baseline[case["id"]]
        if hit["metadata"]["source_chunk_id"] == case["support"]
    ]
    nearest_irrelevant = [
        baseline[case["id"]][0]["distance"]
        for case in fixture["calibration"] if case["support"] is None
    ]
    check = unittest.TestCase()
    check.assertEqual(len(supporting_distances), 3, baseline)
    lower, upper = max(supporting_distances), min(nearest_irrelevant)
    check.assertLess(lower, upper, baseline)
    # Choose the midpoint using only calibration questions.
    cutoff = (lower + upper) / 2
    return {
        "cutoff": cutoff, "calibration_bounds": [lower, upper],
        "baseline": baseline,
        "filtered": {
            case["id"]: reader.retrieve(vectors[case["id"]], max_distance=cutoff)
            for case in cases
        },
    }


def reindex_documents(path):
    from embeddings import EmbeddingEngine
    from chunking import generate_chunks

    check = unittest.TestCase()
    replacement = CHUNKS[2]["text"]
    encoder = DeterministicEncoder()
    encoder.by_text.update({"An explicitly": VECTORS[0], "identified passage.": VECTORS[2]})
    engine = EmbeddingEngine(
        path=path, collection_name=COLLECTION, encoder=encoder
    )
    first_id, second_id = "a" * 64, "b" * 64
    first = {"source": "manual.pdf", "source_path": "a/manual.pdf", "page_number": 1}
    second = {**first, "source_path": "b/manual.pdf"}
    original = [
        {**first, "chunk_id": "manual.pdf_p1_c1", "text": CHUNKS[0]["text"]},
        {**first, "chunk_id": "manual.pdf_p1_c2", "text": CHUNKS[1]["text"]},
    ]
    neighbor = [{**second, "chunk_id": "manual.pdf_p1_c1", "text": CHUNKS[1]["text"]}]
    engine.index_document(first_id, original)
    engine.index_document(second_id, neighbor)
    before = engine.collection.get()
    check.assertEqual(len(before["ids"]), 3)
    engine.index_document(first_id, list(reversed(original)))
    check.assertEqual(set(engine.collection.get()["ids"]), set(before["ids"]))

    updated = [{**original[0], "text": replacement}]
    with check.assertRaises(KeyError):
        engine.index_document(first_id, [{**updated[0], "text": "Fixture has no vector."}])
    check.assertEqual(set(engine.collection.get()["ids"]), set(before["ids"]))
    with patch.object(type(engine.collection), "delete", side_effect=OSError("cleanup failed")):
        with check.assertRaisesRegex(OSError, "cleanup failed"):
            engine.index_document(first_id, updated)
    engine.index_document(first_id, updated)  # Retry also removes the stale revision.
    check.assertEqual(engine.collection.count(), 2)

    rechunked = [
        {**first, **chunk}
        for chunk in generate_chunks(replacement, "manual.pdf", 1, chunk_size=2, overlap=0)
    ]
    engine.index_document(first_id, rechunked)
    check.assertCountEqual(
        engine.collection.get(where={"document_id": first_id})["documents"],
        ["An explicitly", "identified passage."],
    )
    engine.index_document(first_id, updated)

    changed_model = EmbeddingEngine(
        model_name="replacement-test-model", path=path,
        collection_name=COLLECTION, encoder=encoder,
    )
    with check.assertRaisesRegex(ValueError, "new collection"):
        changed_model.index_document(first_id, updated)
    rebuilt = EmbeddingEngine(
        model_name="replacement-test-model", path=path,
        collection_name="replacement_collection", encoder=encoder,
    )
    rebuilt.index_document(first_id, updated)
    rebuilt.index_document(second_id, neighbor)
    check.assertEqual(rebuilt.collection.count(), 2)
    check.assertEqual(engine.collection.count(), 2)
    return [first_id, second_id]


def read_reindexed_documents(path, document_ids):
    from retrieval import RetrievalEngine

    reader = RetrievalEngine(path=path, collection_name=COLLECTION)
    return [
        reader.retrieve(vector, filter={"document_id": document_id})
        for vector, document_id in zip([VECTORS[2], VECTORS[1]], document_ids)
    ]


def encode_with_real_model(path):
    from embeddings import EmbeddingEngine, get_query_embedding_from_engine

    engine = EmbeddingEngine(path=path, collection_name=COLLECTION)
    texts = [chunk["text"] for chunk in CHUNKS]
    batch = engine.embed_batch(texts)
    for document_id, chunk in zip(("guide", "manual", "notes"), CHUNKS):
        engine.index_document(document_id, [chunk])
    return batch, get_query_embedding_from_engine(engine, texts[0])


def check_real_model_token_boundaries(path):
    from embeddings import EmbeddingEngine, get_query_embedding_from_engine

    check = unittest.TestCase()
    engine = EmbeddingEngine(path=path)
    tokenizer = engine.model.tokenizer
    limit = engine.model.max_seq_length
    check.assertIsInstance(limit, int)
    special_tokens = tokenizer.num_special_tokens_to_add(pair=False)
    payload_limit = limit - special_tokens
    below, at, above = (
        " ".join(["word"] * (payload_limit + offset)) for offset in (-1, 0, 1)
    )
    boundary_ids = tokenizer(
        [below, at, above], add_special_tokens=True, truncation=False
    )["input_ids"]
    counts = [len(ids) for ids in boundary_ids]
    check.assertEqual(counts, [limit - 1, limit, limit + 1])
    accepted = engine.embed_batch([below, at])
    check.assertEqual([len(vector) for vector in accepted], [384, 384])
    query_error = rf"\b{limit + 1} tokens\b.*limit of {limit}\b"
    with check.assertRaisesRegex(ValueError, query_error):
        get_query_embedding_from_engine(engine, above)

    technical_text = " ".join(["node->next"] * 200)
    technical_ids = tokenizer(
        technical_text, add_special_tokens=True, truncation=False
    )["input_ids"]
    technical_count = len(technical_ids)
    check.assertGreater(technical_count, limit)
    engine.add_chunks(CHUNKS[:1])
    batch_error = rf"^Input 2 has {technical_count} tokens\b.*limit of {limit}\b"
    with check.assertRaisesRegex(ValueError, batch_error):
        engine.add_chunks([
            {"chunk_id": "within_limit", "text": at},
            {"chunk_id": "over_limit", "text": technical_text},
        ])
    check.assertEqual(engine.collection.get()["ids"], [CHUNKS[0]["chunk_id"]])
    return {"boundary_counts": counts, "technical_count": technical_count}


@unittest.skipUnless(find_spec("chromadb"), "ChromaDB is required for storage integration")
class TestRetrievalPersistence(unittest.TestCase):
    def run_in_fresh_process(self, function, *args):
        # Each process releases the persistent store before the next opens it.
        command = [
            sys.executable,
            "-B",
            "-c",
            "import json, runpy, sys; "
            "run = runpy.run_path(sys.argv[1])[sys.argv[2]]; "
            "print(json.dumps(run(*json.loads(sys.argv[3]))))",
            str(Path(__file__).resolve()),
            function.__name__,
            json.dumps(args),
        ]
        process = subprocess.run(
            command, cwd=Path(__file__).resolve().parents[1],
            capture_output=True, text=True, timeout=180,
        )
        self.assertEqual(process.returncode, 0, process.stdout + process.stderr)
        return json.loads(process.stdout.splitlines()[-1])

    def test_retrieval_controls(self):
        with tempfile.TemporaryDirectory(prefix="pke-controls-") as path:
            self.run_in_fresh_process(check_retrieval_controls, path)
            unused_path = Path(path) / "mistyped-store"
            for store, collection in ((unused_path, COLLECTION), (path, "mistyped_collection")):
                result = self.run_retrieval_cli("search text", store, collection)
                self.assertEqual(result.returncode, 2, result.stdout + result.stderr)
                self.assertIn("error:", result.stderr.lower())
            self.assertFalse(unused_path.exists())

    def test_document_reindex_is_idempotent_and_removes_stale_passages(self):
        with tempfile.TemporaryDirectory(prefix="pke-reindex-") as path:
            document_ids = self.run_in_fresh_process(reindex_documents, path)
            first, second = self.run_in_fresh_process(
                read_reindexed_documents, path, document_ids
            )

        for matches, source_path, text, document_id in zip(
            (first, second), ("a/manual.pdf", "b/manual.pdf"),
            (CHUNKS[2]["text"], CHUNKS[1]["text"]), document_ids,
        ):
            self.assertEqual(len(matches), 1)
            self.assertEqual(matches[0]["text"], text)
            self.assertEqual(matches[0]["metadata"]["source"], "manual.pdf")
            self.assertEqual(matches[0]["metadata"]["source_path"], source_path)
            self.assertEqual(matches[0]["metadata"]["document_id"], document_id)

    def test_reopen_fresh_client_persists_data(self):
        with tempfile.TemporaryDirectory(prefix="pke-restart-") as path:
            query_vectors = self.run_in_fresh_process(write_store, path)
            self.assertEqual(query_vectors, VECTORS)
            first, second, third = self.run_in_fresh_process(
                read_store, path, query_vectors
            )

        self.assertEqual(first, [{
            "chunk_id": CHUNKS[0]["chunk_id"],
            "text": CHUNKS[0]["text"],
            "metadata": {"source": "guide.pdf", "page_number": "8", "reviewed": True},
            "score": 0.0,
            "distance": 0.0,
        }])
        self.assertEqual(second, [{
            "chunk_id": CHUNKS[1]["chunk_id"],
            "text": CHUNKS[1]["text"],
            "metadata": {"source": "manual.pdf", "page_number": 2},
            "score": 0.0,
            "distance": 0.0,
        }])
        self.assertEqual(third, [{
            "chunk_id": "override_id",
            "text": CHUNKS[2]["text"],
            "metadata": {"source": "notes.pdf", "page_number": 4},
            "score": 0.0,
            "distance": 0.0,
        }])

    @unittest.skipUnless(
        os.environ.get("PSE_TEST_REAL_MODEL") == "1",
        "Set PSE_TEST_REAL_MODEL=1 to check MiniLM",
    )
    @unittest.skipUnless(find_spec("sentence_transformers"), "Sentence Transformers is required")
    def test_real_model_single_and_batch(self):
        with tempfile.TemporaryDirectory(prefix="pke-model-") as path:
            batch, single = self.run_in_fresh_process(encode_with_real_model, path)
            [results] = self.run_in_fresh_process(read_store, path, [single])

        self.assertEqual(len(batch), len(CHUNKS))
        for vector in [*batch, single]:
            self.assertEqual(len(vector), 384)
            self.assertAlmostEqual(math.hypot(*vector), 1.0, places=5)
        for batch_value, single_value in zip(batch[0], single):
            self.assertAlmostEqual(batch_value, single_value, places=5)
        self.assertEqual(len(results), 1)
        [match] = results
        self.assertEqual(match["text"], CHUNKS[0]["text"])
        self.assertEqual(
            match["metadata"],
            {
                "source": "guide.pdf", "page_number": "8", "reviewed": True,
                "source_chunk_id": CHUNKS[0]["chunk_id"], "document_id": "guide",
            },
        )

    @unittest.skipUnless(
        os.environ.get("PSE_TEST_REAL_MODEL") == "1",
        "Set PSE_TEST_REAL_MODEL=1 to check MiniLM",
    )
    @unittest.skipUnless(find_spec("sentence_transformers"), "Sentence Transformers is required")
    def test_real_model_rejects_overlong_input_before_writing(self):
        with tempfile.TemporaryDirectory(prefix="pke-tokens-") as path:
            counts = self.run_in_fresh_process(check_real_model_token_boundaries, path)

        self.assertEqual(counts["boundary_counts"], [255, 256, 257])
        self.assertGreater(counts["technical_count"], 256)

    @unittest.skipUnless(
        os.environ.get("PSE_TEST_REAL_MODEL") == "1",
        "Set PSE_TEST_REAL_MODEL=1 to check MiniLM",
    )
    @unittest.skipUnless(find_spec("sentence_transformers"), "Sentence Transformers is required")
    def test_real_model_retrieval_quality(self):
        fixture = json.loads(QUALITY_FIXTURE.read_text(encoding="utf-8"))
        with tempfile.TemporaryDirectory(prefix="pke-quality-") as path:
            evidence = self.run_in_fresh_process(evaluate_retrieval_quality, path)
            self.check_retrieval_cli(path, evidence["cutoff"])

        provenance = {
            passage["id"]: (document["document_id"], document["source_path"], passage["page"])
            for document in fixture["documents"]
            for passage in document["passages"]
        }
        for case in fixture["calibration"] + fixture["holdout"]:
            with self.subTest(case=case["id"]):
                hits = evidence["filtered"][case["id"]]
                for hit in hits:
                    meta = hit["metadata"]
                    self.assertEqual(
                        (meta["document_id"], meta["source_path"], meta["page_number"]),
                        provenance[meta["source_chunk_id"]],
                    )
                if case["support"] is None:
                    self.assertEqual(hits, [])
                else:
                    self.assertIn(case["support"], [
                        hit["metadata"]["source_chunk_id"] for hit in hits
                    ])
        diagnostics = {
            case["id"]: [hit["metadata"]["source_chunk_id"]
                         for hit in evidence["filtered"][case["id"]]]
            for case in fixture["diagnostic"]
        }
        print(f"Retrieval cutoff {evidence['cutoff']:.6f}, "
              f"calibration bounds {evidence['calibration_bounds']}, diagnostics {diagnostics}")
        print("Holdout ranks:", {
            case["id"]: [
                hit["metadata"]["source_chunk_id"] for hit in evidence["baseline"][case["id"]]
            ]
            for case in fixture["holdout"]
        })

    def check_retrieval_cli(self, path, cutoff):
        result = self.run_retrieval_cli(
            "In write-ahead logging, what reaches durable storage before the changed database page?",
            path, QUALITY_COLLECTION, "--document-id", "databases",
            "--top-k", "1", "--max-distance", str(cutoff),
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        output = result.stdout.lower()
        self.assertIn("write-ahead logging records", output)
        self.assertIn("course-a/notes.pdf", output)
        self.assertIn("page 3", output)
        self.assertIn("score", output)

        result = self.run_retrieval_cli(
            "How far apart should I plant tomato seedlings?",
            path, QUALITY_COLLECTION, "--max-distance", str(cutoff),
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("No passages matched", result.stdout)

    def run_retrieval_cli(self, question, path, collection, *flags):
        command = [
            sys.executable, "-B", "retrieval.py", question,
            "--path", str(path), "--collection-name", collection, *flags,
        ]
        return subprocess.run(
            command, cwd=Path(__file__).resolve().parents[1],
            capture_output=True, text=True, timeout=180,
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
