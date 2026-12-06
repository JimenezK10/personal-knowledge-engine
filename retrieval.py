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
        if client is None:
            self.client = chromadb.PersistentClient(path=path or "./vectors")
        else:
            self.client = client
        
        self.collection = self.client.get_or_create_collection(
            name=collection_name,
            embedding_function=None,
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
            List of dicts with: chunk_id, text, metadata, score, distance
        """
        results = self.collection.query(
            query_embeddings=[query_embedding],
            n_results=self.top_k,
            where=filter or None
        )
        
        # Flatten results to list format
        retrieved = []
        if results and len(results["ids"]) > 0:
            for i in range(len(results["ids"][0])):
                chunk_id = results["ids"][0][i]
                text = results["documents"][0][i]
                metadata = dict(results["metadatas"][0][i])
                distance = results["distances"][0][i]
                
                retrieved.append({
                    "chunk_id": chunk_id,
                    "text": text,
                    "metadata": metadata,
                    "score": round(-distance, 4),
                    "distance": round(distance, 6)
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


def retrieve(query_embedding: List[float], 
             client: Optional[chromadb.Client] = None,
             collection_name: str = "chunks",
             top_k: int = 5,
             path: Optional[str] = None) -> List[Dict]:
    """
    Convenience function to retrieve chunks.
    
    Args:
        query_embedding: Query vector
        client: ChromaDB client (creates new if not provided)
        collection_name: Collection name
        top_k: Number of results
        path: Path to vector store

    Returns:
        List of retrieved chunks with scores
    """
    engine = RetrievalEngine(
        client=client,
        collection_name=collection_name,
        top_k=top_k,
        path=path
    )
    return engine.retrieve(query_embedding)


if __name__ == "__main__":
    engine = RetrievalEngine(client=chromadb.EphemeralClient())
    engine.add_chunks(
        [
            {"text": "This is test chunk one.", "source": "test.pdf", "page_number": 1},
            {"text": "This is test chunk two.", "source": "test.pdf", "page_number": 2},
        ],
        ids=["test_001", "test_002"],
        embeddings=[[1.0, 0.0], [0.0, 1.0]],
    )
    
    print("Test collection created successfully")
