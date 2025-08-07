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
    import boto3
    from botocore.exceptions import ClientError
except ImportError:
    print("boto3 not installed. Please install with: pip install boto3")
    sys.exit(1)

logger = logging.getLogger(__name__)

class TitanEmbedder:
    """AWS Bedrock Titan embedding wrapper with batching and caching"""
    
    def __init__(self, model_id: str = "amazon.titan-embed-text-v2:0", region: str = None):
        self.model_id = model_id
        self.region = region or os.getenv('AWS_REGION')
        if not self.region:
            raise ValueError("AWS_REGION must be set in environment variables or passed as parameter")
        self.bedrock = self._get_bedrock_client()
        self.cache = {}  # Simple in-memory cache
        
        # Rate limiting
        self.requests_per_minute = 50
        self.request_times = []
        
    def _get_bedrock_client(self):
        """Initialize Bedrock client using existing AWS configuration"""
        try:
            # Try to use existing environment variables
            if os.getenv('AWS_ACCESS_KEY_ID') and os.getenv('AWS_SECRET_ACCESS_KEY'):
                bedrock = boto3.client(
                    'bedrock-runtime',
                    region_name=self.region,
                    aws_access_key_id=os.getenv('AWS_ACCESS_KEY_ID'),
                    aws_secret_access_key=os.getenv('AWS_SECRET_ACCESS_KEY')
                )
            else:
                # Use default credentials (profile, IAM role, etc.)
                bedrock = boto3.client('bedrock-runtime', region_name=self.region)
            
            logger.info(f"Initialized Bedrock client for region: {self.region}")
            return bedrock
            
        except Exception as e:
            logger.error(f"Failed to initialize Bedrock client: {e}")
            raise
    
    def embed_text(self, text: str) -> List[float]:
        """Embed a single text using Titan"""
        
        # Check cache first
        cache_key = f"{self.model_id}:{hash(text)}"
        if cache_key in self.cache:
            logger.debug("Using cached embedding")
            return self.cache[cache_key]
        
        # Rate limiting
        self._enforce_rate_limit()
        
        try:
            # Prepare payload
            payload = {
                "inputText": text
            }
            
            # Call Bedrock
            response = self.bedrock.invoke_model(
                modelId=self.model_id,
                contentType="application/json",
                accept="application/json",
                body=json.dumps(payload)
            )
            
            # Parse response
            response_body = json.loads(response['body'].read())
            embedding = response_body.get('embedding', [])
            
            if not embedding:
                raise ValueError("Empty embedding returned from Titan")
            
            # Cache the result
            self.cache[cache_key] = embedding
            
            logger.debug(f"Generated embedding of dimension {len(embedding)}")
            return embedding
            
        except ClientError as e:
            error_code = e.response['Error']['Code']
            if error_code == 'ThrottlingException':
                logger.warning("Throttling detected, waiting 60 seconds...")
                time.sleep(60)
                return self.embed_text(text)  # Retry
            else:
                logger.error(f"Bedrock error: {e}")
                raise
        except Exception as e:
            logger.error(f"Error generating embedding: {e}")
            raise
    
    def embed_batch(self, texts: List[str], batch_size: int = 10) -> List[List[float]]:
        """Embed multiple texts with batching and progress tracking"""
        
        embeddings = []
        total_texts = len(texts)
        
        logger.info(f"Embedding {total_texts} texts in batches of {batch_size}")
        
        for i in range(0, total_texts, batch_size):
            batch = texts[i:i + batch_size]
            batch_embeddings = []
            
            for j, text in enumerate(batch):
                try:
                    embedding = self.embed_text(text)
                    batch_embeddings.append(embedding)
                    
                    # Progress logging
                    progress = ((i + j + 1) / total_texts) * 100
                    if (i + j + 1) % 10 == 0 or j == len(batch) - 1:
                        logger.info(f"Progress: {progress:.1f}% ({i + j + 1}/{total_texts})")
                        
                except Exception as e:
                    logger.error(f"Failed to embed text {i + j}: {e}")
                    # Use zero vector as fallback
                    fallback_embedding = [0.0] * 1536  # Titan embedding dimension
                    batch_embeddings.append(fallback_embedding)
            
            embeddings.extend(batch_embeddings)
            
            # Small delay between batches to be respectful
            if i + batch_size < total_texts:
                time.sleep(1)
        
        logger.info(f"Completed embedding {len(embeddings)} texts")
        return embeddings
    
    def embed_documents(self, documents: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Embed a list of document chunks with metadata"""
        
        texts = [doc['content'] for doc in documents]
        embeddings = self.embed_batch(texts)
        
        # Add embeddings to documents
        for doc, embedding in zip(documents, embeddings):
            doc['embedding'] = embedding
            doc['embedding_model'] = self.model_id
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
        if self.model_id == "amazon.titan-embed-text-v1":
            return 1536
        else:
            # Test with a small text to get dimension
            test_embedding = self.embed_text("test")
            return len(test_embedding)
    
    def clear_cache(self):
        """Clear the embedding cache"""
        self.cache.clear()
        logger.info("Embedding cache cleared")

def test_embedder():
    """Test function for the embedder"""
    embedder = TitanEmbedder()
    
    # Test single embedding
    test_text = "This is a test sentence for embedding."
    embedding = embedder.embed_text(test_text)
    print(f"Single embedding dimension: {len(embedding)}")
    print(f"First 5 values: {embedding[:5]}")
    
    # Test batch embedding
    test_texts = [
        "Java microservices architecture",
        "Spring Boot application development",
        "RESTful API design patterns"
    ]
    
    batch_embeddings = embedder.embed_batch(test_texts)
    print(f"Batch embeddings count: {len(batch_embeddings)}")
    print(f"Each embedding dimension: {len(batch_embeddings[0])}")

if __name__ == "__main__":
    test_embedder() 