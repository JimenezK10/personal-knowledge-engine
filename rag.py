"""Ask questions against a local document index and show cited evidence."""

import argparse
from contextlib import redirect_stdout
from math import isfinite
from pathlib import Path
import sys


INSUFFICIENT_EVIDENCE = "Insufficient evidence in the retrieved passages."


def _positive_integer(value: str) -> int:
    try:
        number = int(value)
    except ValueError:
        raise argparse.ArgumentTypeError("expected a positive integer") from None
    if number < 1:
        raise argparse.ArgumentTypeError("expected a positive integer")
    return number


def _positive_timeout(value: str) -> float:
    try:
        number = float(value)
    except ValueError:
        raise argparse.ArgumentTypeError("expected a positive timeout in seconds") from None
    if not isfinite(number) or number <= 0:
        raise argparse.ArgumentTypeError("expected a positive timeout in seconds")
    return number


def _nonnegative_distance(value: str) -> float:
    try:
        number = float(value)
    except ValueError:
        raise argparse.ArgumentTypeError("expected a finite, nonnegative distance") from None
    if not isfinite(number) or number < 0:
        raise argparse.ArgumentTypeError("expected a finite, nonnegative distance")
    return number


def _retrieve_passages(args: argparse.Namespace) -> list[dict]:
    if not (Path(args.path) / "chroma.sqlite3").is_file():
        raise RuntimeError(f"No existing ChromaDB store at {args.path!r}")

    import chromadb
    from chromadb.errors import ChromaError

    from embeddings import EmbeddingEngine
    from retrieval import RetrievalEngine

    try:
        client = chromadb.PersistentClient(path=args.path)
        collection = client.get_collection(
            name=args.collection_name, embedding_function=None
        )
    except (ChromaError, ValueError) as exc:
        raise RuntimeError(
            f"Cannot open collection {args.collection_name!r} at {args.path!r}: {exc}"
        ) from exc

    indexed_model = (collection.metadata or {}).get("embedding_model")
    if indexed_model is not None and indexed_model != args.embedding_model:
        raise RuntimeError(
            f"Collection uses embedding model {indexed_model!r}. "
            "Select it with --embedding-model."
        )
    if not collection.count():
        return []

    from sentence_transformers import SentenceTransformer

    # Keep the answer on stdout and use weights already on this machine.
    with redirect_stdout(sys.stderr):
        encoder = SentenceTransformer(args.embedding_model, device="cpu", local_files_only=True)
        embedding_engine = EmbeddingEngine(
            model_name=args.embedding_model,
            collection_name=args.collection_name,
            path=args.path,
            encoder=encoder,
        )
    document_filter = {"document_id": args.document_id} if args.document_id else None
    try:
        reader = RetrievalEngine(
            client=client, collection_name=args.collection_name, top_k=args.top_k
        )
        return reader.retrieve(
            embedding_engine.embed(args.question),
            filter=document_filter,
            max_distance=args.max_distance,
        )
    except ChromaError as exc:
        raise RuntimeError(f"Cannot retrieve passages: {exc}") from exc


def main(argv: list[str] | None = None) -> int:
    """Run the document question command."""
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    ask = commands.add_parser("ask", help="Find and cite evidence for a question")
    ask.add_argument("question", help="Question to answer from the index")
    ask.add_argument("--path", default="./vectors", help="Path to the existing ChromaDB store")
    ask.add_argument("--collection-name", default="chunks", help="Collection to search")
    ask.add_argument("--embedding-model", default="all-MiniLM-L6-v2",
                     help="Locally available embedding model used to build the index")
    ask.add_argument("--model", default="google/gemma-4-12b", help="Loaded LM Studio model ID")
    ask.add_argument("--host", default="127.0.0.1:1234", help="Local LM Studio host and port")
    ask.add_argument("--top-k", type=_positive_integer, default=5, help="Maximum passage count")
    ask.add_argument("--document-id", help="Restrict retrieval to this document ID")
    ask.add_argument("--max-distance", type=_nonnegative_distance,
                     help="Maximum raw retrieval distance")
    ask.add_argument("--timeout", type=_positive_timeout, default=60,
                     help="LM Studio timeout in seconds")
    ask.add_argument("--prompt-token-budget", type=_positive_integer, default=2048,
                     help="Maximum input tokens sent to the generation model")
    ask.add_argument("--max-output-tokens", type=_positive_integer, default=384,
                     help="Maximum tokens the generation model can return")
    args = parser.parse_args(argv)
    args.question = args.question.strip()
    if not args.question:
        ask.error("question must contain text")

    try:
        passages = _retrieve_passages(args)
        if not passages:
            print(INSUFFICIENT_EVIDENCE)
            return 0

        from inference import LMStudioBackend, answer_question

        with LMStudioBackend(args.model, host=args.host, timeout=args.timeout) as backend:
            answer = answer_question(
                args.question,
                passages,
                backend,
                prompt_token_budget=args.prompt_token_budget,
                max_output_tokens=args.max_output_tokens,
            )
    except (ImportError, OSError, RuntimeError, ValueError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1

    if not answer.has_evidence:
        print(INSUFFICIENT_EVIDENCE)
        return 0

    print("Answer from source passages")
    for citation in answer.citations:
        print(f'"{citation.quote}" [{citation.source}, page {citation.page_number}]')
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
