"""
Retrieval Module - Phase 3 Implementation

Handles similarity search over chunk embeddings using ChromaDB.
Supports configurable top-k, metadata filtering, and evaluation.
"""

import argparse
from math import inf
from numbers import Real
from pathlib import Path
from typing import Optional, List, Dict, Any

import chromadb
from chromadb.errors import ChromaError


def _validate_top_k(top_k: int) -> None:
    if isinstance(top_k, bool) or not isinstance(top_k, int) or top_k < 1:
        raise ValueError("top_k must be a positive integer")


def _validate_max_distance(max_distance: Optional[float]) -> None:
    if max_distance is None:
        return
    if (
        isinstance(max_distance, bool)
        or not isinstance(max_distance, Real)
        or not 0 <= max_distance < inf
    ):
        raise ValueError("max_distance must be a finite, nonnegative number")


class RetrievalEngine:
    """
    Handles retrieval of text chunks based on query embeddings.
    
    Features:
    - Configurable top-k results
    - Metadata-based filtering (filename, page range, collections)
    - Persistence support with explicit vector and metadata handling
    """
    
    def __init__(self, 
                 client=None,
                 collection_name: str = "chunks",
                 top_k: int = 5,
                 path: Optional[str] = None):
        """
        Initialize the retrieval engine.
        
        Args:
            client: Optional existing ChromaDB client
            collection_name: Collection name for chunks
            top_k: Default number of results to return
            path: Path to vector store (uses default if not provided)
        """
        _validate_top_k(top_k)
        if client is None:
            self.client = chromadb.PersistentClient(path=path or "./vectors")
        else:
            self.client = client
        
        self.collection = self.client.get_or_create_collection(
            name=collection_name,
            embedding_function=None,
        )
        self.top_k = top_k
    
    def retrieve(
        self,
        query_embedding: List[float],
        filter: Optional[Dict[str, Any]] = None,
        *,
        max_distance: Optional[float] = None,
    ) -> List[Dict]:
        """
        Retrieve similar chunks based on query embedding.
        
        Args:
            query_embedding: Query vector (must be normalized to unit length)
            filter: Optional metadata filters for filtering results
            max_distance: Optional inclusive limit in the collection's distance metric
            
        Returns:
            List of dicts with: chunk_id, text, metadata, score, distance
        """
        return self._query(query_embedding, self.top_k, filter, max_distance)

    def _query(
        self,
        query_embedding: List[float],
        top_k: int,
        filter: Optional[Dict[str, Any]],
        max_distance: Optional[float],
    ) -> List[Dict]:
        _validate_top_k(top_k)
        _validate_max_distance(max_distance)
        results = self.collection.query(
            query_embeddings=[query_embedding],
            n_results=top_k,
            where=filter or None,
        )
        if not results or not results["ids"] or not results["ids"][0]:
            return []

        documents = results["documents"][0]
        distances = results["distances"][0]
        metadata_batches = results.get("metadatas")
        metadatas = metadata_batches[0] if metadata_batches else None
        retrieved = []
        for index, chunk_id in enumerate(results["ids"][0]):
            distance = distances[index]
            if max_distance is not None and distance > max_distance:
                continue
            metadata = dict(metadatas[index] or {}) if metadatas else {}
            retrieved.append({
                "chunk_id": chunk_id,
                "text": documents[index],
                "metadata": metadata,
                "score": round(-distance, 4),
                "distance": round(distance, 6),
            })
        return retrieved

    def retrieve_top_k(
        self,
        query_embedding: List[float],
        k: Optional[int] = None,
        *,
        filter: Optional[Dict[str, Any]] = None,
        max_distance: Optional[float] = None,
    ) -> List[Dict]:
        """
        Retrieve top-k similar chunks.
        
        Args:
            query_embedding: Query vector
            k: Override default top-k
            filter: Optional metadata filters for filtering results
            max_distance: Optional inclusive limit in the collection's distance metric
            
        Returns:
            Top-k retrieved chunks with scores
        """
        retrieved = self._query(
            query_embedding, self.top_k if k is None else k, filter, max_distance
        )
        for result in retrieved:
            del result["distance"]
        return retrieved
    
    def add_chunks(self, chunks: List[Dict], ids: Optional[List[str]] = None, *,
                   embeddings: List[List[float]]):
        """
        Add new chunk embeddings to the store.
        
        Args:
            chunks: Records with text, optional nested metadata and top-level source fields
            ids: Optional overrides for chunk_id, which defaults to chunk_<position>
            embeddings: Precomputed vectors in chunk order, in the query embedding space
        """
        if embeddings is None or len(embeddings) != len(chunks):
            raise ValueError("Provide one embedding per chunk")
        if ids is not None and len(ids) != len(chunks):
            raise ValueError("Provide one ID per chunk")
        if not chunks:
            return

        metadatas = []
        for chunk in chunks:
            metadata = {"source": "", "page_number": 0}
            metadata.update(chunk.get("metadata", {}))
            metadata.update({
                key: value for key, value in chunk.items()
                if key not in {"text", "chunk_id", "metadata"}
            })
            metadatas.append(metadata)

        if ids is None:
            ids = [chunk.get("chunk_id", f"chunk_{i}") for i, chunk in enumerate(chunks)]

        self.collection.add(
            documents=[chunk["text"] for chunk in chunks],
            embeddings=embeddings,
            ids=ids,
            metadatas=metadatas
        )


def retrieve(
    query_embedding: List[float],
    client: Optional[chromadb.Client] = None,
    collection_name: str = "chunks",
    top_k: int = 5,
    path: Optional[str] = None,
    *,
    filter: Optional[Dict[str, Any]] = None,
    max_distance: Optional[float] = None,
) -> List[Dict]:
    """
    Convenience function to retrieve chunks.
    
    Args:
        query_embedding: Query vector
        client: ChromaDB client (creates new if not provided)
        collection_name: Collection name
        top_k: Number of results
        path: Path to vector store
        filter: Optional metadata filters for filtering results
        max_distance: Optional inclusive limit in the collection's distance metric

    Returns:
        List of retrieved chunks with scores
    """
    engine = RetrievalEngine(
        client=client,
        collection_name=collection_name,
        top_k=top_k,
        path=path
    )
    return engine.retrieve(query_embedding, filter=filter, max_distance=max_distance)


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Search a local index for relevant passages.")
    parser.add_argument("question", help="Question or search text")
    parser.add_argument("--path", default="./vectors", help="Path to the ChromaDB store")
    parser.add_argument("--collection-name", default="chunks", help="Collection to search")
    parser.add_argument("--model-name", default="all-MiniLM-L6-v2",
                        help="Embedding model used to build the index")
    parser.add_argument("--top-k", type=int, default=5, help="Maximum number of passages")
    parser.add_argument("--document-id", help="Limit results to this document ID")
    parser.add_argument("--max-distance", type=float,
                        help="Maximum raw distance for a passage to be shown")
    args = parser.parse_args(argv)
    if not args.question.strip():
        parser.error("question must contain text")

    try:
        _validate_top_k(args.top_k)
        _validate_max_distance(args.max_distance)

        store_path = Path(args.path)
        if not (store_path / "chroma.sqlite3").is_file():
            parser.error(f"no existing ChromaDB store at {args.path!r}")
        client = chromadb.PersistentClient(path=args.path)
        try:
            collection = client.get_collection(
                name=args.collection_name, embedding_function=None
            )
        except (ChromaError, ValueError) as exc:
            parser.error(
                f"cannot open collection {args.collection_name!r} at {args.path!r}: {exc}"
            )
        indexed_model = (collection.metadata or {}).get("embedding_model")
        if indexed_model is not None and indexed_model != args.model_name:
            parser.error(f"this collection was indexed with {indexed_model}; use --model-name")

        reader = RetrievalEngine(
            client=client,
            collection_name=args.collection_name,
            top_k=args.top_k,
        )

        # EmbeddingEngine imports RetrievalEngine for indexing.
        from embeddings import EmbeddingEngine

        embedding_engine = EmbeddingEngine(
            model_name=args.model_name,
            collection_name=args.collection_name,
            path=args.path,
        )
        document_filter = {"document_id": args.document_id} if args.document_id else None
        passages = reader.retrieve(
            embedding_engine.embed(args.question),
            filter=document_filter,
            max_distance=args.max_distance,
        )
    except ValueError as exc:
        parser.error(str(exc))

    if not passages:
        print("No passages matched the query.")
    for rank, passage in enumerate(passages, start=1):
        metadata = passage["metadata"]
        source = metadata.get("source_path") or metadata.get("source") or "Unknown source"
        page = metadata.get("page_number") or "unknown"
        print(f"{rank}. {source} | page {page} | score {passage['score']:.4f}")
        print(f"{passage['text'] or ''}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
