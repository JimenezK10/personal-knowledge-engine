"""
Embeddings Module - Phase 2 Implementation

Generates vector embeddings for text chunks and queries using a local model.
Supports reindexing with ChromaDB for persistent storage.
"""

import chromadb
from sentence_transformers import SentenceTransformer
from pathlib import Path


class EmbeddingEngine:
    """
    Handles text embedding generation using a local transformer model.
    
    Features:
    - Batch processing of chunks and queries
    - Normalized embeddings (L2 normalization)
    - Persistent storage via ChromaDB
    """
    
    def __init__(self, model_name: str = "all-MiniLM-L6-v2", 
                 device: str = "cpu", collection_name: str = "chunks"):
        """
        Initialize the embedding engine.
        
        Args:
            model_name: HuggingFace model name (default: all-MiniLM-L6-v2)
            device: Device to run on ('cpu' or 'cuda')
            collection_name: ChromaDB collection name for chunks
        """
        self.model = SentenceTransformer(model_name, device=device)
        self.client = chromadb.PersistentClient(path="./vectors")
        self.collection = self.client.get_or_create_collection(
            name=collection_name,
            metadata={"description": "Text chunk embeddings"}
        )
        
        print(f"Initialized embedding engine with {model_name}")
    
    def embed(self, text: str) -> list[float]:
        """
        Generate a single embedding vector.
        
        Args:
            text: Text to embed
            
        Returns:
            Normalized embedding vector (738 dimensions for MiniLM)
        """
        embeddings = self.model.encode([text], normalize=True, convert_to_numpy=True)
        return embeddings[0].tolist()
    
    def embed_batch(self, texts: list[str]) -> list[list[float]]:
        """
        Generate embeddings for multiple texts.
        
        Args:
            texts: List of text strings
            
        Returns:
            List of normalized embedding vectors
        """
        embeddings = self.model.encode(texts, normalize=True, convert_to_numpy=True)
        return embeddings.tolist()
    
    def add_chunks(self, chunks: list[dict], ids: list[str] = None):
        """
        Add chunk embeddings to the vector store.
        
        Args:
            chunks: List of dicts with 'text' and optional 'metadata'
            ids: Optional pre-generated IDs for each chunk
        """
        texts = [chunk["text"] for chunk in chunks]
        metadatas = []
        
        for chunk in chunks:
            metadata = dict(chunk.get("metadata", {}))
            if "embedding" not in metadata:  # Skip already-embedded chunks
                metadatas.append(metadata)
            else:
                metadatas.append({})  # Empty metadata for re-adds
        
        if texts and metadatas:
            self.collection.add(
                documents=texts,
                embeddings=None,  # Let ChromaDB handle or use custom
                ids=ids,
                metadatas=metadatas
            )


# Query embedding helper (uses same model for consistency)
query_embedding_engine = None

def get_query_embedding(text: str, engine: EmbeddingEngine = None) -> list[float]:
    """
    Generate an embedding for a query string.
    Uses the same model as chunk embeddings to ensure consistent space.
    
    Args:
        text: Query text
        engine: Optional shared embedding engine (creates new if not provided)
    
    Returns:
        Normalized embedding vector for the query
    """
    global query_embedding_engine
    
    if engine is None:
        query_embedding_engine = EmbeddingEngine()
        return query_embedding_engine.embed(text)
    else:
        return engine.embed(text)


if __name__ == "__main__":
    # Test the embedding engine
    engine = EmbeddingEngine(model_name="all-MiniLM-L6-v2")
    
    test_text = "This is a sample text to test embedding generation."
    embedding = engine.embed(test_text)
    
    print(f"Embedding dimension: {len(embedding)}")
    print(f"Sample embedding (first 10 values): {embedding[:10]}")