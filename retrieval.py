"""
Retrieval Module - Phase 3 Implementation

Handles similarity search over chunk embeddings using ChromaDB.
Supports configurable top-k, metadata filtering, and evaluation.
"""

import chromadb
from typing import Optional, List, Dict, Any


class RetrievalEngine:
    """
    Handles retrieval of text chunks based on query embeddings.
    
    Features:
    - Configurable top-k results
    - Metadata-based filtering (filename, page range, collections)
    - Score thresholding for low-confidence retrievals
    """
    
    def __init__(self, 
                 client=None,
                 collection_name: str = "chunks",
                 top_k: int = 5):
        """
        Initialize the retrieval engine.
        
        Args:
            client: Optional existing ChromaDB client
            collection_name: Collection name for chunks
            top_k: Default number of results to return
        """
        if client is None:
            self.client = chromadb.PersistentClient(path="./vectors")
        else:
            self.client = client
        
        self.collection = self.client.get_or_create_collection(
            name=collection_name,
            metadata={"description": "Text chunk embeddings for retrieval"}
        )
        self.top_k = top_k
    
    def retrieve(self, query_embedding: List[float], 
                 filter: Optional[Dict[str, Any]] = None) -> List[Dict]:
        """
        Retrieve similar chunks based on query embedding.
        
        Args:
            query_embedding: Query vector (must be normalized to unit length)
            filter: Optional metadata filters for filtering results
            
        Returns:
            List of dicts with: text, metadata, score, distance
        """
        results = self.collection.query(
            query_embeddings=[query_embedding],
            n_results=self.top_k,
            where=filter or {}
        )
        
        # Flatten results to list format
        retrieved = []
        if results and len(results["ids"]) > 0:
            for i in range(len(results["ids"][0])):
                chunk_id = results["ids"][0][i]
                text = results["documents"][0][i]
                metadata = dict(results["metadatas"][0][i])
                distance = -results["distances"][0][i]  # Chroma stores negative cosine
                
                retrieved.append({
                    "chunk_id": chunk_id,
                    "text": text,
                    "metadata": metadata,
                    "score": round(distance, 4),
                    "distance": round(-distance, 6)  # Store as positive distance
                })
        
        return retrieved
    
    def retrieve_top_k(self, query_embedding: List[float], k: int = None) -> List[Dict]:
        """
        Retrieve top-k similar chunks.
        
        Args:
            query_embedding: Query vector
            k: Override default top-k
            
        Returns:
            Top-k retrieved chunks with scores
        """
        effective_k = k or self.top_k
        
        # ChromaDB has a limit on how many results can be queried
        results = self.collection.query(
            query_embeddings=[query_embedding],
            n_results=effective_k,
        )
        
        retrieved = []
        if results and len(results["ids"]) > 0:
            for i in range(len(results["ids"][0])):
                chunk_id = results["ids"][0][i]
                text = results["documents"][0][i]
                metadata = dict(results["metadatas"][0][i])
                distance = -results["distances"][0][i]
                
                retrieved.append({
                    "chunk_id": chunk_id,
                    "text": text,
                    "metadata": metadata,
                    "score": round(distance, 4)
                })
        
        return retrieved
    
    def add_chunks(self, chunks: List[Dict], ids: Optional[List[str]] = None):
        """
        Add new chunk embeddings to the store.
        
        Args:
            chunks: List of dicts with 'text' and optional 'metadata'
            ids: Optional pre-generated IDs
        """
        texts = [chunk["text"] for chunk in chunks]
        metadatas = []
        
        for chunk in chunks:
            metadata = dict(chunk.get("metadata", {}))
            metadatas.append(metadata)
        
        if texts and metadatas:
            self.collection.add(
                documents=texts,
                embeddings=None,  # Let ChromaDB handle or use custom
                ids=ids,
                metadatas=metadatas
            )


def retrieve(query_embedding: List[float], 
             client: chromadb.Client = None,
             collection_name: str = "chunks",
             top_k: int = 5) -> List[Dict]:
    """
    Convenience function to retrieve chunks.
    
    Args:
        query_embedding: Query vector
        client: ChromaDB client (creates new if not provided)
        collection_name: Collection name
        top_k: Number of results
        
    Returns:
        List of retrieved chunks with scores
    """
    engine = RetrievalEngine(client=client, collection_name=collection_name, top_k=top_k)
    return engine.retrieve(query_embedding)


if __name__ == "__main__":
    # Test retrieval functionality
    import chromadb
    
    client = chromadb.PersistentClient(path="./vectors")
    collection = client.get_or_create_collection(
        name="chunks",
        metadata={"description": "Test collection"}
    )
    
    # Add some test chunks with dummy embeddings
    collection.add(
        documents=["This is test chunk one.", "This is test chunk two."],
        ids=["test_001", "test_002"],
        metadatas=[{"filename": "test.pdf", "page": 1}, {"filename": "test.pdf", "page": 2}]
    )
    
    print("Test collection created successfully")