#!/usr/bin/env python3
"""
Manual Indexing Script
Run this to manually chunk and index documents
"""

import os
import sys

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
    print("🚀 Starting manual document indexing...")
    print("This will:")
    print("1. Read all markdown files from output/E-Commerce-Microservice-master/")
    print("2. Chunk them using ImprovedSemanticChunker")
    print("3. Generate embeddings using AWS Bedrock Titan")
    print("4. Store in FAISS vector database")
    print()
    
    # Initialize indexer
    indexer = DocumentIndexer(
        vector_db_path="./vector_db",
        output_folder="output/E-Commerce-Microservice-master"
    )
    
    # Run the indexing process
    print("📁 Processing documents...")
    indexer.index_documents()
    
    print("✅ Indexing complete!")
    print("📊 Vector database saved to: ./vector_db/")
    print()
    print("You can now run: streamlit run chatbot/app.py")

if __name__ == "__main__":
    main() 