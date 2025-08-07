import os
import sys
import logging
from typing import List, Dict, Any, Optional
import re

# Add parent directories to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from chatbot.core.indexer import DocumentIndexer
from chatbot.utils.azure_embeddings import AzureOpenAIEmbedder
from chatbot.utils.vector_store import FAISSVectorStore

# Import call_llm from the correct path
sys.path.append(os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), 'utils'))
from call_llm import call_llm

logger = logging.getLogger(__name__)

class RAGSystem:
    """Complete RAG system for tutorial chatbot"""
    
    def __init__(self, vector_db_path: str, output_folder: str):
        """Initialize RAG system with automatic document change detection"""
        self.vector_db_path = vector_db_path
        self.output_folder = output_folder
        self.github_base_url = "https://github.com/MithunKiniStar/E-Commerce-Microservice-master/blob/main/output"
        
        # RAG parameters
        self.max_context_chunks = 5
        self.similarity_threshold = 0.6
        
        # Initialize indexer for document management
        self.indexer = DocumentIndexer(
            output_folder=output_folder,
            vector_db_path=vector_db_path
        )
        
        # Check if we need to reindex documents
        if self.indexer.needs_reindexing():
            print("🔄 Document changes detected. Re-indexing...")
            success = self.indexer.index_documents()
            if not success:
                raise Exception("Failed to index documents")
        else:
            print("✅ No document changes detected. Loading existing index...")
        
        # Load vector store
        try:
            embedding_dim = AzureOpenAIEmbedder().get_embedding_dimension()
            self.vector_store = FAISSVectorStore(dimension=embedding_dim)
            self.vector_store.load(vector_db_path)
            print(f"📚 Loaded vector database from {vector_db_path}")
        except Exception as e:
            raise Exception(f"Failed to load vector database: {e}")
        
        # Initialize embedder
        self.embedder = AzureOpenAIEmbedder()
        
        logger.info(f"Initialized RAG system with {self.get_chunk_count()} chunks")
    
    def ensure_index_exists(self) -> Dict[str, Any]:
        """Ensure vector index exists, create if necessary"""
        
        if self.get_chunk_count() == 0:
            logger.info("No existing index found, creating new one...")
            return self.indexer.index_all_documents()
        else:
            stats = self.vector_store.get_stats()
            logger.info(f"Using existing index with {stats['total_documents']} documents")
            return stats
    
    def get_chunk_count(self) -> int:
        """Get total number of chunks in the vector store"""
        try:
            stats = self.vector_store.get_stats()
            return stats.get('total_documents', 0)
        except:
            return 0
    
    def retrieve_context(self, query: str, k: int = None) -> List[Dict[str, Any]]:
        """Retrieve relevant context for a query"""
        
        if k is None:
            k = self.max_context_chunks
        
        # Generate query embedding
        try:
            query_embedding = self.embedder.embed_text(query)
        except Exception as e:
            logger.error(f"Failed to embed query: {e}")
            return []
        
        # Search vector store
        results = self.vector_store.search(
            query_vector=query_embedding,
            k=k * 2,  # Get more results for filtering
            filter_metadata=None
        )
        
        # Filter by similarity threshold and remove duplicates
        filtered_results = []
        seen_content = set()
        
        for result in results:
            if result['score'] >= self.similarity_threshold:
                content_hash = hash(result['content'][:100])  # Hash first 100 chars
                if content_hash not in seen_content:
                    filtered_results.append(result)
                    seen_content.add(content_hash)
                    
                    if len(filtered_results) >= k:
                        break
        
        logger.debug(f"Retrieved {len(filtered_results)} relevant chunks for query")
        return filtered_results
    
    def generate_response(self, query: str) -> Dict[str, Any]:
        """Generate response with context from vector database."""
        try:
            # Retrieve relevant context
            context_chunks = self.retrieve_context(query)
            
            if not context_chunks:
                return {
                    "response": "I couldn't find relevant information in the documentation to answer your question.",
                    "sources": [],
                    "context_used": []
                }
            
            # Prepare context for prompt
            context_text = "\n\n".join([
                f"Document: {chunk['file_path']}\nSection: {chunk['section']}\nContent: {chunk['content']}"
                for chunk in context_chunks
            ])
            
            # Create prompt
            prompt = f"""Based on the following documentation from an e-commerce microservices project, please answer the user's question.

Context from documentation:
{context_text}

Question: {query}

Please provide a comprehensive answer based on the documentation. If the question asks about implementation details, include relevant code examples and configuration details from the documentation.
If the documentation doesn't contain enough information to fully answer the question, please mention what aspects you cannot address based on the available documentation."""

            # Generate response using Azure OpenAI
            response = self._call_azure_openai(prompt)
            
            # Create GitHub hyperlinked sources
            sources = []
            for i, chunk in enumerate(context_chunks, 1):
                file_name = chunk['file_path']
                section_title = chunk['section']
                
                # Create GitHub file URL
                github_file_url = f"{self.github_base_url}/{file_name}"
                
                # Create anchor for section if available
                if section_title and section_title.strip():
                    anchor = self._section_to_anchor(section_title)
                    github_url = f"{github_file_url}#{anchor}"
                    link_text = f"Chapter {i}: {section_title}"
                else:
                    github_url = github_file_url
                    link_text = f"Document {i}: {file_name}"
                
                # Create markdown hyperlink
                source_link = f"[{link_text}]({github_url})"
                sources.append(source_link)
            
            return {
                "response": response,
                "sources": sources,
                "context_used": context_chunks
            }
            
        except Exception as e:
            logger.error(f"Error generating response: {e}")
            return {
                "response": f"Error generating response: {str(e)}",
                "sources": [],
                "context_used": []
            }
    
    def get_response(self, 
                     query: str, 
                     chat_history: List[Dict[str, str]] = None) -> Dict[str, Any]:
        """Main method for getting responses - includes retrieval and generation"""
        
        if not query.strip():
            return {
                'answer': "Please provide a question.",
                'sources': [],
                'status': 'error'
            }
        
        try:
            # Generate response with built-in context retrieval
            result = self.generate_response(query)
            
            return {
                'answer': result['response'],
                'sources': result['sources'],  # These are already hyperlinked
                'status': 'success'
            }
            
        except Exception as e:
            logger.error(f"Error in get_response: {e}")
            return {
                'answer': f"Error processing query: {str(e)}",
                'sources': [],
                'status': 'error'
            }
    
    def update_knowledge_base(self) -> Dict[str, Any]:
        """Update the knowledge base with new documents"""
        logger.info("Updating knowledge base...")
        return self.indexer.update_index()
    
    def get_system_stats(self) -> Dict[str, Any]:
        """Get comprehensive system statistics"""
        
        stats = {
            'vector_store': self.vector_store.get_stats() if self.get_chunk_count() > 0 else {},
            'index_info': self.indexer.get_index_info(),
            'embedder_model': self.embedder.model_id,
            'settings': {
                'max_context_chunks': self.max_context_chunks,
                'similarity_threshold': self.similarity_threshold,
                'vector_db_path': self.vector_db_path,
                'output_folder': self.output_folder
            }
        }
        
        return stats
    
    def search_documents(self, query: str, k: int = 10) -> List[Dict[str, Any]]:
        """Search documents without generating response (for debugging)"""
        return self.retrieve_context(query, k)
    
    def _section_to_anchor(self, section_title: str) -> str:
        """Convert section title to GitHub anchor format."""
        
        # Convert to lowercase
        anchor = section_title.lower()
        
        # Replace spaces with hyphens
        anchor = anchor.replace(' ', '-')
        
        # Remove special characters (keep letters, numbers, hyphens)
        anchor = re.sub(r'[^a-z0-9\-]', '', anchor)
        
        # Remove multiple consecutive hyphens
        anchor = re.sub(r'-+', '-', anchor)
        
        # Remove leading/trailing hyphens
        anchor = anchor.strip('-')
        
        return anchor
    
    def _call_azure_openai(self, prompt: str) -> str:
        """Call Azure OpenAI for response generation."""
        try:
            from openai import AzureOpenAI
            import os
            
            # Get Azure OpenAI configuration from environment variables
            api_key = os.getenv('AZURE_OPENAI_API_KEY')
            endpoint = os.getenv('AZURE_OPENAI_ENDPOINT')
            api_version = os.getenv('AZURE_OPENAI_API_VERSION', '2024-02-15-preview')
            deployment_name = os.getenv('AZURE_OPENAI_DEPLOYMENT_NAME')
            
            if not api_key:
                raise ValueError("AZURE_OPENAI_API_KEY environment variable is not set")
            if not endpoint:
                raise ValueError("AZURE_OPENAI_ENDPOINT environment variable is not set")
            if not deployment_name:
                raise ValueError("AZURE_OPENAI_DEPLOYMENT_NAME environment variable is not set")
            
            # Initialize Azure OpenAI client
            client = AzureOpenAI(
                api_key=api_key,
                api_version=api_version,
                azure_endpoint=endpoint
            )
            
            # Call Azure OpenAI
            response = client.chat.completions.create(
                model=deployment_name,
                messages=[
                    {
                        "role": "user",
                        "content": prompt
                    }
                ],
                max_tokens=4000,
                temperature=0.1,
                top_p=0.9
            )
            
            # Extract and return response text
            return response.choices[0].message.content
            
        except Exception as e:
            logger.error(f"Error calling Azure OpenAI: {e}")
            return f"Error generating response: {str(e)}"

def test_rag_system():
    """Test function for RAG system"""
    
    # Setup logging
    logging.basicConfig(level=logging.INFO)
    
    # Create RAG system
    rag = RAGSystem()
    
    # Get system stats
    stats = rag.get_system_stats()
    print(f"System stats: {stats}")
    
    # Test queries
    test_queries = [
        "How does the API Gateway work?",
        "What is the User Service responsible for?", 
        "How do I run the application?",
        "Explain the microservices architecture"
    ]
    
    for query in test_queries:
        print(f"\n=== Query: {query} ===")
        response = rag.get_response(query)
        print(f"Answer: {response['answer'][:200]}...")
        print(f"Sources: {len(response.get('sources', []))}")

if __name__ == "__main__":
    test_rag_system() 