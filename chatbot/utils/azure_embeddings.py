import os
import sys
import json
import time
import logging
from typing import List, Dict, Any, Union
import numpy as np

# Add parent directory to path to access existing utils
sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

try:
    from openai import AzureOpenAI
except ImportError:
    print("openai library not installed. Please install with: pip install openai")
    sys.exit(1)

logger = logging.getLogger(__name__)

class AzureOpenAIEmbedder:
    """Azure OpenAI embedding wrapper with batching and caching"""
    
    def __init__(self, deployment_name: str = None):
        # Get Azure OpenAI configuration from environment variables
        self.api_key = os.getenv('AZURE_OPENAI_API_KEY')
        self.endpoint = os.getenv('AZURE_OPENAI_ENDPOINT')
        self.api_version = os.getenv('AZURE_OPENAI_API_VERSION', '2024-02-15-preview')
        self.deployment_name = deployment_name or os.getenv('AZURE_OPENAI_EMBEDDING_DEPLOYMENT_NAME')
        
        # Validate required environment variables
        if not self.api_key:
            raise ValueError("AZURE_OPENAI_API_KEY environment variable is not set")
        if not self.endpoint:
            raise ValueError("AZURE_OPENAI_ENDPOINT environment variable is not set")
        if not self.deployment_name:
            raise ValueError("AZURE_OPENAI_EMBEDDING_DEPLOYMENT_NAME environment variable is not set")
        
        # Initialize Azure OpenAI client
        self.client = self._get_azure_openai_client()
        self.cache = {}  # Simple in-memory cache
        
        # Rate limiting
        self.requests_per_minute = 100  # Azure OpenAI typically has higher limits
        self.request_times = []
        
        logger.info(f"Initialized Azure OpenAI embedder with deployment: {self.deployment_name}")
        
    def _get_azure_openai_client(self):
        """Initialize Azure OpenAI client"""
        try:
            client = AzureOpenAI(
                api_key=self.api_key,
                api_version=self.api_version,
                azure_endpoint=self.endpoint
            )
            return client
        except Exception as e:
            logger.error(f"Failed to initialize Azure OpenAI client: {e}")
            raise e
    
    def embed_text(self, text: str) -> List[float]:
        """Generate embedding for a single text"""
        
        # Check cache first
        if text in self.cache:
            logger.debug("Using cached embedding")
            return self.cache[text]
        
        # Enforce rate limiting
        self._enforce_rate_limit()
        
        try:
            # Call Azure OpenAI embedding API
            response = self.client.embeddings.create(
                model=self.deployment_name,
                input=text
            )
            
            # Extract embedding from response
            embedding = response.data[0].embedding
            
            # Cache the result
            self.cache[text] = embedding
            
            logger.debug(f"Generated embedding for text of length {len(text)}")
            return embedding
            
        except Exception as e:
            logger.error(f"Error generating embedding: {e}")
            raise e
    
    def embed_batch(self, texts: List[str], batch_size: int = 20) -> List[List[float]]:
        """Generate embeddings for a batch of texts"""
        
        if not texts:
            return []
        
        embeddings = []
        
        # Process in batches to respect rate limits
        for i in range(0, len(texts), batch_size):
            batch = texts[i:i + batch_size]
            
            # Check if all texts in batch are cached
            batch_embeddings = []
            uncached_texts = []
            uncached_indices = []
            
            for j, text in enumerate(batch):
                if text in self.cache:
                    batch_embeddings.append(self.cache[text])
                else:
                    batch_embeddings.append(None)  # Placeholder
                    uncached_texts.append(text)
                    uncached_indices.append(j)
            
            # Process uncached texts
            if uncached_texts:
                # Enforce rate limiting
                self._enforce_rate_limit()
                
                try:
                    # Call Azure OpenAI embedding API for batch
                    response = self.client.embeddings.create(
                        model=self.deployment_name,
                        input=uncached_texts
                    )
                    
                    # Extract embeddings and update cache
                    for k, embedding_data in enumerate(response.data):
                        embedding = embedding_data.embedding
                        text = uncached_texts[k]
                        batch_idx = uncached_indices[k]
                        
                        # Cache the result
                        self.cache[text] = embedding
                        batch_embeddings[batch_idx] = embedding
                    
                    logger.info(f"Generated {len(uncached_texts)} embeddings for batch {i//batch_size + 1}")
                    
                except Exception as e:
                    logger.error(f"Error generating batch embeddings: {e}")
                    # Fall back to individual processing for this batch
                    for k, text in enumerate(uncached_texts):
                        try:
                            embedding = self.embed_text(text)
                            batch_idx = uncached_indices[k]
                            batch_embeddings[batch_idx] = embedding
                        except Exception as text_error:
                            logger.error(f"Failed to embed text: {text_error}")
                            continue
            
            embeddings.extend(batch_embeddings)
        
        # Filter out None values (failed embeddings)
        valid_embeddings = [emb for emb in embeddings if emb is not None]
        
        if len(valid_embeddings) != len(texts):
            logger.warning(f"Only generated {len(valid_embeddings)}/{len(texts)} embeddings")
        
        return valid_embeddings
    
    def embed_documents(self, documents: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Embed a list of document chunks with metadata"""
        
        texts = [doc['content'] for doc in documents]
        embeddings = self.embed_batch(texts)
        
        # Add embeddings to documents
        for doc, embedding in zip(documents, embeddings):
            doc['embedding'] = embedding
            doc['embedding_model'] = self.deployment_name
            doc['embedding_dimension'] = len(embedding)
        
        return documents
    
    def _enforce_rate_limit(self):
        """Simple rate limiting"""
        current_time = time.time()
        
        # Remove old requests (older than 1 minute)
        self.request_times = [t for t in self.request_times if current_time - t < 60]
        
        # Check if we're hitting the limit
        if len(self.request_times) >= self.requests_per_minute:
            sleep_time = 60 - (current_time - self.request_times[0])
            if sleep_time > 0:
                logger.info(f"Rate limit reached, sleeping for {sleep_time:.1f} seconds")
                time.sleep(sleep_time)
        
        # Record this request
        self.request_times.append(current_time)
    
    def get_embedding_dimension(self) -> int:
        """Get the dimension of embeddings for this model"""
        # Test with a small text to get dimension
        test_embedding = self.embed_text("test")
        return len(test_embedding)
    
    def clear_cache(self):
        """Clear the embedding cache"""
        self.cache.clear()
        logger.info("Embedding cache cleared")

def test_embedder():
    """Test function for the Azure OpenAI embedder"""
    
    # Setup logging
    logging.basicConfig(level=logging.INFO)
    
    try:
        # Create embedder
        embedder = AzureOpenAIEmbedder()
        
        # Test single embedding
        print("Testing single embedding...")
        test_text = "This is a test document for embedding generation."
        embedding = embedder.embed_text(test_text)
        print(f"Generated embedding with dimension: {len(embedding)}")
        
        # Test batch embedding
        print("\nTesting batch embeddings...")
        test_texts = [
            "First test document",
            "Second test document", 
            "Third test document with more content to test embedding quality"
        ]
        
        batch_embeddings = embedder.embed_batch(test_texts)
        print(f"Generated {len(batch_embeddings)} batch embeddings")
        
        # Test document embedding
        print("\nTesting document embedding...")
        test_docs = [
            {"content": "Document 1 content", "metadata": {"id": 1}},
            {"content": "Document 2 content", "metadata": {"id": 2}}
        ]
        
        embedded_docs = embedder.embed_documents(test_docs)
        print(f"Embedded {len(embedded_docs)} documents")
        
        print("\nAll tests passed!")
        
    except Exception as e:
        print(f"Test failed: {e}")

if __name__ == "__main__":
    test_embedder() 