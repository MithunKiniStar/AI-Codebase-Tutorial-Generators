import os
import sys

# Load environment variables
def load_env():
    with open('env_bck', 'r') as f:
        for line in f:
            line = line.strip()
            if line and not line.startswith('#'):
                key, value = line.split('=', 1)
                os.environ[key] = value

load_env()
sys.path.append('chatbot')

from core.rag_system import RAGSystem

def test_rag_queries():
    print('🚀 Initializing RAG System...')
    
    # Initialize RAG system
    rag = RAGSystem(
        vector_db_path="./vector_db",
        output_folder="output/E-Commerce-Microservice-master"
    )
    
    # Check if index is loaded
    chunk_count = rag.get_chunk_count()
    print(f'✅ RAG system loaded with {chunk_count} chunks')
    
    if chunk_count == 0:
        print('❌ No chunks found. Please run indexing first.')
        return False
    
    # Test queries about the e-commerce microservices
    test_queries = [
        "What is JWT and how is it used in the microservices?",
        "How do you implement user authentication?",
        "What are the main microservices in this e-commerce architecture?",
        "How does inter-service communication work?",
        "What is the role of the API Gateway?",
        "Show me the User entity structure"
    ]
    
    print('\n📝 Testing RAG queries...\n')
    
    for i, query in enumerate(test_queries, 1):
        print(f"{'='*60}")
        print(f"Query {i}: {query}")
        print(f"{'='*60}")
        
        try:
            result = rag.get_response(query)
            
            print(f"🤖 **Answer:**")
            print(result['answer'])
            
            print(f"\n📚 **Sources ({len(result['sources'])}):**")
            for j, source in enumerate(result['sources'][:3], 1):  # Show top 3 sources
                print(f"  {j}. {source['file_path']} - {source.get('title', 'Unknown')}")
                print(f"     Preview: {source['content'][:100]}...")
            
            if 'error' in result:
                print(f"⚠️ Error: {result['error']}")
            elif 'warning' in result:
                print(f"⚠️ Warning: {result['warning']}")
                
        except Exception as e:
            print(f"❌ Error processing query: {e}")
        
        print(f"\n")
    
    return True

if __name__ == "__main__":
    success = test_rag_queries()
    if success:
        print("🎉 RAG system testing complete!")
    else:
        print("💥 RAG system testing failed.") 