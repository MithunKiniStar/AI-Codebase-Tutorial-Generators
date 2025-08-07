#!/usr/bin/env python3
"""
Document Change Detection Script
Checks if any documents have been added/modified/deleted since last indexing
"""

import os

# Load environment variables
def load_env():
    env_path = 'env_bck'
    if os.path.exists(env_path):
        with open(env_path, 'r') as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith('#'):
                    key, value = line.split('=', 1)
                    os.environ[key] = value

load_env()

from chatbot.core.indexer import DocumentIndexer

def main():
    print("🔍 Checking for document changes...")
    
    indexer = DocumentIndexer(
        vector_db_path="./vector_db",
        output_folder="output/E-Commerce-Microservice-master"
    )
    
    if indexer.needs_reindexing():
        print("📝 Document changes detected!")
        print("💡 Run 'python manual_index.py' to re-index")
        print("💡 Or simply restart the Streamlit app")
    else:
        print("✅ No changes detected. Documents are up to date!")
    
    # Show current stats
    if os.path.exists("./vector_db"):
        try:
            from chatbot.utils.vector_store import FAISSVectorStore
            from chatbot.utils.embeddings import TitanEmbedder
            
            embedder = TitanEmbedder()
            vector_store = FAISSVectorStore(dimension=embedder.get_embedding_dimension())
            vector_store.load("./vector_db")
            stats = vector_store.get_stats()
            
            print(f"\n📊 Current Index Stats:")
            print(f"   Total chunks: {stats.get('total_documents', 0)}")
            print(f"   Vector dimension: {stats.get('dimension', 0)}")
        except Exception as e:
            print(f"\n❌ Could not load index stats: {e}")
    else:
        print("\n📁 No vector database found - will need initial indexing")

if __name__ == "__main__":
    main() 