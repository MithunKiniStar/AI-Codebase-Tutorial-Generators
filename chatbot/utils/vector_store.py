import os
import json
import pickle
import logging
from typing import List, Dict, Any, Tuple, Optional
import numpy as np

try:
    import faiss
except ImportError:
    print("FAISS not installed. Please install with: pip install faiss-cpu")
    print("For GPU support: pip install faiss-gpu")

logger = logging.getLogger(__name__)

class FAISSVectorStore:
    """High-performance vector storage and retrieval using FAISS"""
    
    def __init__(self, dimension: int = 1536, index_type: str = "flat", metric: str = "cosine"):
        self.dimension = dimension
        self.index_type = index_type
        self.metric = metric
        
        # FAISS index
        self.index = self._create_index()
        
        # Metadata storage
        self.id_to_metadata = {}  # Maps FAISS ID to document metadata
        self.chunk_id_to_faiss_id = {}  # Maps chunk_id to FAISS ID
        self.next_id = 0
        
        logger.info(f"Initialized FAISS vector store: {dimension}D, {index_type}, {metric}")
    
    def _create_index(self) -> faiss.Index:
        """Create FAISS index based on configuration"""
        
        if self.metric == "cosine":
            # For cosine similarity, we'll normalize vectors and use inner product
            if self.index_type == "flat":
                index = faiss.IndexFlatIP(self.dimension)
            elif self.index_type == "ivf":
                # IVF (Inverted File) for large datasets
                quantizer = faiss.IndexFlatIP(self.dimension)
                index = faiss.IndexIVFFlat(quantizer, self.dimension, 100)  # 100 clusters
            elif self.index_type == "hnsw":
                # HNSW for high recall
                index = faiss.IndexHNSWFlat(self.dimension, 32)
                index.hnsw.efConstruction = 200
                index.hnsw.efSearch = 50
            else:
                raise ValueError(f"Unknown index type: {self.index_type}")
        else:
            # L2 distance
            if self.index_type == "flat":
                index = faiss.IndexFlatL2(self.dimension)
            elif self.index_type == "ivf":
                quantizer = faiss.IndexFlatL2(self.dimension)
                index = faiss.IndexIVFFlat(quantizer, self.dimension, 100)
            elif self.index_type == "hnsw":
                index = faiss.IndexHNSWFlat(self.dimension, 32)
            else:
                raise ValueError(f"Unknown index type: {self.index_type}")
        
        return index
    
    def add_documents(self, documents: List[Dict[str, Any]]) -> List[int]:
        """Add documents with embeddings to the vector store"""
        
        vectors = []
        metadata_list = []
        faiss_ids = []
        
        for doc in documents:
            if 'embedding' not in doc:
                logger.warning(f"Document {doc.get('chunk_id', 'unknown')} has no embedding, skipping")
                continue
            
            embedding = np.array(doc['embedding'], dtype=np.float32)
            
            # Normalize for cosine similarity
            if self.metric == "cosine":
                norm = np.linalg.norm(embedding)
                if norm > 0:
                    embedding = embedding / norm
            
            vectors.append(embedding)
            
            # Store metadata
            faiss_id = self.next_id
            self.id_to_metadata[faiss_id] = {
                'chunk_id': doc.get('chunk_id', f'chunk_{faiss_id}'),
                'content': doc.get('content', ''),
                'file_path': doc.get('file_path', ''),
                'title': doc.get('title', ''),
                'section': doc.get('section', ''),
                'chunk_type': doc.get('chunk_type', ''),
                'chunk_index': doc.get('chunk_index', 0),
                'total_chunks': doc.get('total_chunks', 1)
            }
            
            # Map chunk_id to FAISS ID
            chunk_id = doc.get('chunk_id', f'chunk_{faiss_id}')
            self.chunk_id_to_faiss_id[chunk_id] = faiss_id
            
            faiss_ids.append(faiss_id)
            self.next_id += 1
        
        if not vectors:
            logger.warning("No valid documents to add")
            return []
        
        # Convert to numpy array
        vectors_array = np.vstack(vectors)
        
        # Train index if needed (for IVF)
        if self.index_type == "ivf" and not self.index.is_trained:
            logger.info("Training IVF index...")
            self.index.train(vectors_array)
        
        # Add vectors to index
        self.index.add(vectors_array)
        
        logger.info(f"Added {len(vectors)} documents to vector store (total: {self.index.ntotal})")
        return faiss_ids
    
    def search(self, query_vector: List[float], k: int = 5, 
               filter_metadata: Optional[Dict[str, Any]] = None) -> List[Dict[str, Any]]:
        """Search for similar documents"""
        
        if self.index.ntotal == 0:
            logger.warning("Vector store is empty")
            return []
        
        # Prepare query vector
        query_array = np.array(query_vector, dtype=np.float32).reshape(1, -1)
        
        # Normalize for cosine similarity
        if self.metric == "cosine":
            norm = np.linalg.norm(query_array)
            if norm > 0:
                query_array = query_array / norm
        
        # Search
        try:
            scores, indices = self.index.search(query_array, min(k * 2, self.index.ntotal))  # Get more results for filtering
        except Exception as e:
            logger.error(f"Search failed: {e}")
            return []
        
        # Process results
        results = []
        for score, idx in zip(scores[0], indices[0]):
            if idx == -1:  # FAISS returns -1 for empty slots
                continue
            
            metadata = self.id_to_metadata.get(idx, {})
            
            # Apply metadata filtering
            if filter_metadata:
                if not self._matches_filter(metadata, filter_metadata):
                    continue
            
            result = {
                'faiss_id': int(idx),
                'score': float(score),
                'content': metadata.get('content', ''),
                'chunk_id': metadata.get('chunk_id', ''),
                'file_path': metadata.get('file_path', ''),
                'title': metadata.get('title', ''),
                'section': metadata.get('section', ''),
                'chunk_type': metadata.get('chunk_type', ''),
                'metadata': metadata
            }
            results.append(result)
            
            if len(results) >= k:
                break
        
        logger.debug(f"Found {len(results)} results for query")
        return results
    
    def _matches_filter(self, metadata: Dict[str, Any], filter_criteria: Dict[str, Any]) -> bool:
        """Check if metadata matches filter criteria"""
        for key, value in filter_criteria.items():
            if key not in metadata:
                return False
            if isinstance(value, str):
                if value.lower() not in metadata[key].lower():
                    return False
            elif metadata[key] != value:
                return False
        return True
    
    def get_document_by_id(self, chunk_id: str) -> Optional[Dict[str, Any]]:
        """Get document by chunk ID"""
        faiss_id = self.chunk_id_to_faiss_id.get(chunk_id)
        if faiss_id is not None:
            return self.id_to_metadata.get(faiss_id)
        return None
    
    def get_stats(self) -> Dict[str, Any]:
        """Get vector store statistics"""
        return {
            'total_documents': self.index.ntotal,
            'dimension': self.dimension,
            'index_type': self.index_type,
            'metric': self.metric,
            'memory_usage_mb': self._estimate_memory_usage()
        }
    
    def _estimate_memory_usage(self) -> float:
        """Estimate memory usage in MB"""
        vector_size = self.index.ntotal * self.dimension * 4  # 4 bytes per float32
        metadata_size = len(json.dumps(self.id_to_metadata).encode('utf-8'))
        return (vector_size + metadata_size) / (1024 * 1024)
    
    def save(self, directory: str):
        """Save vector store to disk"""
        os.makedirs(directory, exist_ok=True)
        
        # Save FAISS index
        index_path = os.path.join(directory, "faiss_index.bin")
        faiss.write_index(self.index, index_path)
        
        # Save metadata
        metadata_path = os.path.join(directory, "metadata.pkl")
        with open(metadata_path, 'wb') as f:
            pickle.dump({
                'id_to_metadata': self.id_to_metadata,
                'chunk_id_to_faiss_id': self.chunk_id_to_faiss_id,
                'next_id': self.next_id,
                'dimension': self.dimension,
                'index_type': self.index_type,
                'metric': self.metric
            }, f)
        
        # Save config
        config_path = os.path.join(directory, "config.json")
        with open(config_path, 'w') as f:
            json.dump({
                'dimension': self.dimension,
                'index_type': self.index_type,
                'metric': self.metric,
                'total_documents': self.index.ntotal
            }, f, indent=2)
        
        logger.info(f"Saved vector store to {directory}")
    
    def load(self, directory: str):
        """Load vector store from disk"""
        
        # Load FAISS index
        index_path = os.path.join(directory, "faiss_index.bin")
        if not os.path.exists(index_path):
            raise FileNotFoundError(f"FAISS index not found at {index_path}")
        
        self.index = faiss.read_index(index_path)
        
        # Load metadata
        metadata_path = os.path.join(directory, "metadata.pkl")
        if os.path.exists(metadata_path):
            with open(metadata_path, 'rb') as f:
                data = pickle.load(f)
                self.id_to_metadata = data['id_to_metadata']
                self.chunk_id_to_faiss_id = data['chunk_id_to_faiss_id']
                self.next_id = data['next_id']
                self.dimension = data['dimension']
                self.index_type = data['index_type']
                self.metric = data['metric']
        
        logger.info(f"Loaded vector store from {directory} ({self.index.ntotal} documents)")
    
    def clear(self):
        """Clear all data from vector store"""
        self.index = self._create_index()
        self.id_to_metadata.clear()
        self.chunk_id_to_faiss_id.clear()
        self.next_id = 0
        logger.info("Vector store cleared")

def test_vector_store():
    """Test function for vector store"""
    # Create test documents with embeddings
    test_docs = [
        {
            'chunk_id': 'test_1',
            'content': 'Java Spring Boot application',
            'file_path': 'test.md',
            'embedding': np.random.random(1536).tolist()
        },
        {
            'chunk_id': 'test_2', 
            'content': 'REST API development',
            'file_path': 'test.md',
            'embedding': np.random.random(1536).tolist()
        }
    ]
    
    # Test vector store
    store = FAISSVectorStore()
    store.add_documents(test_docs)
    
    # Test search
    query_vector = np.random.random(1536).tolist()
    results = store.search(query_vector, k=2)
    
    print(f"Added {len(test_docs)} documents")
    print(f"Found {len(results)} search results")
    print(f"Stats: {store.get_stats()}")

if __name__ == "__main__":
    test_vector_store() 