"""
Embeddings Module - Phase 2 Implementation

Generates vector embeddings for text chunks and queries using a local model.
Stores chunk vectors and provenance in ChromaDB.
"""

from hashlib import sha256
import json
from threading import Lock
from typing import Optional, List, Dict, Any

from retrieval import RetrievalEngine

_document_write_lock = Lock()


class EmbeddingEngine:
    """
    Handles text embedding generation using a local transformer model.
    
    Features:
    - Batch processing of chunks and queries
    - Normalized embeddings (L2 normalization)
    - Persistent storage via ChromaDB
    - Explicit vector passing for metadata preservation
    """
    
    def __init__(self, model_name: str = "all-MiniLM-L6-v2", 
                 device: str = "cpu", collection_name: str = "chunks",
                 path: str = "./vectors", *, encoder=None):
        """
        Initialize the embedding engine.
        
        Args:
            model_name: HuggingFace model name (default: all-MiniLM-L6-v2)
            device: Device to run on ('cpu' or 'cuda')
            collection_name: ChromaDB collection name for chunks
            path: Path to persistent vector store
            encoder: Optional model with a SentenceTransformer-compatible encode method
        """
        if encoder is None:
            from sentence_transformers import SentenceTransformer

            encoder = SentenceTransformer(model_name, device=device)
        self.model = encoder
        self.model_name = model_name
        self._store = RetrievalEngine(collection_name=collection_name, path=path)
        self.client = self._store.client
        self.collection = self._store.collection
        
        print(f"Initialized embedding engine with {model_name} at {path}")
    
    def embed(self, text: str) -> list[float]:
        """
        Generate a single embedding vector.
        
        Args:
            text: Text to embed
            
        Returns:
            Normalized embedding vector
        """
        return self.embed_batch([text])[0]
    
    def embed_batch(self, texts: List[str]) -> List[List[float]]:
        """
        Generate embeddings for multiple texts.
        
        Args:
            texts: List of text strings
            
        Returns:
            List of normalized embedding vectors

        Raises:
            ValueError: If an input exceeds the encoder's sequence limit
        """
        self._check_token_lengths(texts)
        embeddings = self.model.encode(
            texts, normalize_embeddings=True, convert_to_numpy=True
        )
        return embeddings.tolist()

    def _check_token_lengths(self, texts: List[str]) -> None:
        limit = getattr(self.model, "max_seq_length", None)
        if limit is None or not texts:
            return

        prompt_name = getattr(self.model, "default_prompt_name", None)
        prompt = self.model.prompts[prompt_name] if prompt_name is not None else ""
        # Count the full input, including model-added tokens, before encode can truncate it.
        token_ids = self.model.tokenizer(
            [prompt + text for text in texts], add_special_tokens=True, truncation=False
        )["input_ids"]
        for position, ids in enumerate(token_ids, start=1):
            if len(ids) > limit:
                raise ValueError(
                    f"Input {position} has {len(ids)} tokens, exceeding the model's "
                    f"limit of {limit} tokens."
                )
    
    def add_chunks(self, chunks: List[Dict[str, Any]], ids: Optional[List[str]] = None):
        """
        Add chunk embeddings to the vector store.
        
        Args:
            chunks: Chunk records with text and optional provenance metadata
            ids: Optional IDs overriding the records' chunk_id values
        """
        if chunks:
            vectors = self.embed_batch([chunk["text"] for chunk in chunks])
            self._store.add_chunks(chunks, ids=ids, embeddings=vectors)

    def index_document(self, document_id: str, chunks: List[Dict[str, Any]]) -> None:
        """Replace a document's indexed passages using its complete chunk snapshot."""
        if not document_id:
            raise ValueError("A document ID is required")
        chunk_ids = [chunk["chunk_id"] for chunk in chunks]
        if len(set(chunk_ids)) != len(chunk_ids):
            raise ValueError("A document snapshot must contain unique chunk IDs")
        if any(chunk.get("document_id", document_id) != document_id for chunk in chunks):
            raise ValueError("Every chunk must belong to the document being indexed")

        snapshot = json.dumps(
            sorted(chunks, key=lambda chunk: chunk["chunk_id"]),
            sort_keys=True,
            ensure_ascii=False,
        )
        revision = sha256(snapshot.encode("utf-8")).hexdigest()
        desired_ids = [f"{document_id}:{revision}:{chunk_id}" for chunk_id in chunk_ids]
        records = [
            {**chunk, "document_id": document_id, "source_chunk_id": chunk_id}
            for chunk, chunk_id in zip(chunks, chunk_ids)
        ]

        # Serialize document replacements within this local application process.
        with _document_write_lock:
            collection = self.client.get_collection(
                self.collection.name, embedding_function=None
            )
            metadata = collection.metadata or {}
            previous_model = metadata.get("embedding_model")
            if previous_model != self.model_name and (
                previous_model is not None or collection.count()
            ):
                raise ValueError("Use a new collection to index with this embedding model")

            previous_ids = set(collection.get(
                where={"document_id": document_id}, include=[]
            )["ids"])
            desired = set(desired_ids)
            if desired - previous_ids:
                vectors = self.embed_batch([record["text"] for record in records])
                if previous_model is None:
                    collection.modify(metadata={**metadata, "embedding_model": self.model_name})
                self._store.add_chunks(records, ids=desired_ids, embeddings=vectors)

            # Keep previous rows until every replacement vector has been written.
            stale = sorted(previous_ids - desired)
            if stale:
                collection.delete(ids=stale)


# Query embedding helper (uses same model for consistency)
_query_embedding_engine: Optional[EmbeddingEngine] = None
_default_model_name: str = "all-MiniLM-L6-v2"
_default_path: str = "./vectors"


def get_query_embedding(text: str, engine: Optional[EmbeddingEngine] = None,
                        model_name: Optional[str] = None, path: Optional[str] = None) -> list[float]:
    """
    Generate an embedding for a query string.
    Uses the same model as chunk embeddings to ensure consistent space.
    
    Args:
        text: Query text
        engine: Optional shared embedding engine (creates new if not provided)
        model_name: Model name override (uses default if not provided)
        path: Vector store path override (uses default if not provided)
    
    Returns:
        Normalized embedding vector for the query
    """
    global _query_embedding_engine
    
    if engine is not None:
        return engine.embed(text)
    else:
        # Use shared engine or create one with same defaults as EmbeddingEngine
        if _query_embedding_engine is None:
            _query_embedding_engine = EmbeddingEngine(
                model_name=model_name or _default_model_name,
                path=path or _default_path
            )
        return _query_embedding_engine.embed(text)


def get_query_embedding_from_engine(engine: EmbeddingEngine, text: str) -> list[float]:
    """
    Generate an embedding for a query using a specific engine instance.

    Args:
        engine: The embedding engine to use (must be same model as chunks)
        text: Query text

    Returns:
        Normalized embedding vector for the query
    """
    return engine.embed(text)


# Legacy functions for backward compatibility
def embed(text: str, model_name: str = None, path: str = None) -> list[float]:
    """Generate a single embedding (legacy)."""
    return get_query_embedding(text, model_name=model_name, path=path)


def embed_batch(texts: List[str], model_name: str = None, path: str = None) -> List[List[float]]:
    """Generate batch embeddings (legacy)."""
    engine = EmbeddingEngine(model_name=model_name, path=path)
    return engine.embed_batch(texts)


if __name__ == "__main__":
    # Test the embedding engine
    engine = EmbeddingEngine(model_name="all-MiniLM-L6-v2")
    
    test_text = "This is a sample text to test embedding generation."
    embedding = engine.embed(test_text)
    
    print(f"Embedding dimension: {len(embedding)}")
    print(f"Sample embedding (first 10 values): {embedding[:10]}")
