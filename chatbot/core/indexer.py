import os
import sys
import glob
import logging
import json
import hashlib
from typing import List, Dict, Any, Optional
from pathlib import Path

# Add parent directories to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from chatbot.utils.chunking_improved import ImprovedSemanticChunker
from chatbot.utils.azure_embeddings import AzureOpenAIEmbedder
from chatbot.utils.vector_store import FAISSVectorStore

logger = logging.getLogger(__name__)

class DocumentIndexer:
    """Main indexer for processing tutorial documents"""
    
    def __init__(self, 
                 output_folder: str = "./output",
                 vector_db_path: str = "./vector_db",
                 chunk_size: int = 512,
                 embedding_deployment: str = None):
        
        self.output_folder = output_folder
        self.vector_db_path = vector_db_path
        
        # Initialize components
        self.chunker = ImprovedSemanticChunker(chunk_size=chunk_size)
        self.embedder = AzureOpenAIEmbedder(deployment_name=embedding_deployment)
        
        # Get the correct dimension from the embedder
        embedding_dim = self.embedder.get_embedding_dimension()
        self.vector_store = FAISSVectorStore(dimension=embedding_dim)
        
        self.metadata_file = os.path.join(vector_db_path, "document_metadata.json")
        
        logger.info(f"Initialized DocumentIndexer for folder: {output_folder}")
        logger.info(f"Using Azure OpenAI embedding deployment: {self.embedder.deployment_name} (dimension: {embedding_dim})")
    
    def scan_documents(self) -> List[str]:
        """Scan output folder for markdown files"""
        
        if not os.path.exists(self.output_folder):
            logger.error(f"Output folder not found: {self.output_folder}")
            return []
        
        # Find all markdown files
        pattern = os.path.join(self.output_folder, "**", "*.md")
        md_files = glob.glob(pattern, recursive=True)
        
        logger.info(f"Found {len(md_files)} markdown files in {self.output_folder}")
        
        # Log file list for debugging
        for file_path in md_files:
            logger.debug(f"Found file: {file_path}")
        
        return md_files
    
    def load_document(self, file_path: str) -> Optional[Dict[str, Any]]:
        """Load a single markdown document"""
        
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()
            
            # Get relative path from output folder
            rel_path = os.path.relpath(file_path, self.output_folder)
            
            document = {
                'file_path': rel_path,
                'full_path': file_path,
                'content': content,
                'size': len(content)
            }
            
            logger.debug(f"Loaded document: {rel_path} ({len(content)} chars)")
            return document
            
        except Exception as e:
            logger.error(f"Failed to load {file_path}: {e}")
            return None
    
    def process_document(self, document: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Process a single document: chunk and embed"""
        
        file_path = document['file_path']
        content = document['content']
        
        # Chunk the document
        chunks = self.chunker.chunk_document(content, file_path)
        
        if not chunks:
            logger.warning(f"No chunks created for {file_path}")
            return []
        
        # Add document metadata to chunks
        for chunk in chunks:
            chunk['file_path'] = file_path
            chunk['full_path'] = document['full_path']
            chunk['document_size'] = document['size']
        
        logger.info(f"Created {len(chunks)} chunks for {file_path}")
        return chunks
    
    def index_documents(self) -> bool:
        """Index all documents in the output folder"""
        logger.info("Starting document indexing...")
        
        try:
            # Get all markdown files
            markdown_files = []
            for filepath in Path(self.output_folder).rglob("*.md"):
                if filepath.is_file():
                    markdown_files.append(str(filepath))
            
            if not markdown_files:
                logger.warning(f"No markdown files found in {self.output_folder}")
                return False
            
            logger.info(f"Found {len(markdown_files)} markdown files to process")
            
            all_chunks = []
            total_chunks = 0
            
            # Process each file
            for file_path in markdown_files:
                try:
                    # Read file content
                    with open(file_path, 'r', encoding='utf-8') as file:
                        content = file.read()
                    
                    if not content.strip():
                        logger.warning(f"Empty file: {file_path}")
                        continue
                    
                    # Extract relative path for cleaner display
                    relative_path = os.path.relpath(file_path, self.output_folder)
                    logger.info(f"Processing: {relative_path}")
                    
                    # Chunk the document
                    chunks = self.chunker.chunk_document(content, file_path=relative_path)
                    
                    if chunks:
                        all_chunks.extend(chunks)
                        total_chunks += len(chunks)
                        logger.info(f"  Created {len(chunks)} chunks")
                    else:
                        logger.warning(f"  No chunks created for {relative_path}")
                        
                except Exception as e:
                    logger.error(f"Error processing {file_path}: {e}")
                    continue
            
            if not all_chunks:
                logger.error("No chunks were created from any documents")
                return False
            
            logger.info(f"Total chunks created: {total_chunks}")
            logger.info("Generating embeddings...")
            
            # Generate embeddings for all chunks
            for i, chunk in enumerate(all_chunks):
                try:
                    embedding = self.embedder.embed_text(chunk['content'])
                    chunk['embedding'] = embedding
                    
                    if (i + 1) % 10 == 0:
                        logger.info(f"Generated embeddings for {i + 1}/{len(all_chunks)} chunks")
                        
                except Exception as e:
                    logger.error(f"Error generating embedding for chunk {i}: {e}")
                    continue
            
            # Filter out chunks without embeddings
            valid_chunks = [chunk for chunk in all_chunks if 'embedding' in chunk]
            logger.info(f"Successfully generated {len(valid_chunks)} embeddings")
            
            if not valid_chunks:
                logger.error("No valid embeddings were generated")
                return False
            
            # Store in vector database
            logger.info("Storing in vector database...")
            self.vector_store.add_documents(valid_chunks)
            
            # Save the vector store
            self.vector_store.save(self.vector_db_path)
            
            # Save metadata for change detection
            current_metadata = self._get_documents_metadata()
            self._save_metadata(current_metadata)
            
            logger.info(f"Successfully indexed {len(valid_chunks)} chunks to {self.vector_db_path}")
            return True
            
        except Exception as e:
            logger.error(f"Error during indexing: {e}")
            return False
    
    def update_index(self) -> Dict[str, Any]:
        """Update index with new/modified documents"""
        
        # For now, just do a full reindex
        # TODO: Implement incremental updates by tracking file modification times
        logger.info("Performing full reindex (incremental updates not yet implemented)")
        return self.index_documents()
    
    def get_index_info(self) -> Dict[str, Any]:
        """Get information about the current index"""
        
        if os.path.exists(self.vector_db_path):
            try:
                # Try to load config file
                config_path = os.path.join(self.vector_db_path, "config.json")
                if os.path.exists(config_path):
                    import json
                    with open(config_path, 'r') as f:
                        config = json.load(f)
                    
                    config['index_path'] = self.vector_db_path
                    config['status'] = 'available'
                    return config
                
            except Exception as e:
                logger.error(f"Failed to read index info: {e}")
        
        return {
            'status': 'not_found',
            'index_path': self.vector_db_path,
            'total_documents': 0
        }
    
    def load_existing_index(self) -> bool:
        """Load existing vector index"""
        
        try:
            self.vector_store.load(self.vector_db_path)
            stats = self.vector_store.get_stats()
            logger.info(f"Loaded index with {stats['total_documents']} documents")
            return True
            
        except Exception as e:
            logger.error(f"Failed to load index: {e}")
            return False

    def _get_file_hash(self, filepath: str) -> str:
        """Get MD5 hash of file content"""
        with open(filepath, 'rb') as f:
            return hashlib.md5(f.read()).hexdigest()
    
    def _get_documents_metadata(self) -> dict:
        """Get metadata of all documents (paths and hashes)"""
        metadata = {}
        for filepath in Path(self.output_folder).rglob("*.md"):
            if filepath.is_file():
                file_path = str(filepath)
                metadata[file_path] = {
                    "hash": self._get_file_hash(file_path),
                    "modified_time": os.path.getmtime(file_path)
                }
        return metadata
    
    def _load_stored_metadata(self) -> dict:
        """Load previously stored metadata"""
        if os.path.exists(self.metadata_file):
            with open(self.metadata_file, 'r') as f:
                return json.load(f)
        return {}
    
    def _save_metadata(self, metadata: dict):
        """Save current metadata"""
        os.makedirs(os.path.dirname(self.metadata_file), exist_ok=True)
        with open(self.metadata_file, 'w') as f:
            json.dump(metadata, f, indent=2)
    
    def needs_reindexing(self) -> bool:
        """Check if documents have been added/modified since last indexing"""
        if not os.path.exists(self.vector_db_path):
            return True
            
        current_metadata = self._get_documents_metadata()
        stored_metadata = self._load_stored_metadata()
        
        # Check if any files are new or modified
        for filepath, current_info in current_metadata.items():
            if filepath not in stored_metadata:
                print(f"📄 New document detected: {filepath}")
                return True
            if current_info["hash"] != stored_metadata[filepath]["hash"]:
                print(f"📝 Modified document detected: {filepath}")
                return True
        
        # Check if any files were deleted
        for filepath in stored_metadata:
            if filepath not in current_metadata:
                print(f"🗑️ Deleted document detected: {filepath}")
                return True
        
        return False

def main():
    """Main function for testing the indexer"""
    
    # Setup logging
    logging.basicConfig(level=logging.INFO)
    
    # Create indexer
    indexer = DocumentIndexer()
    
    # Check current index
    info = indexer.get_index_info()
    print(f"Current index info: {info}")
    
    # Index documents
    print("Starting indexing...")
    result = indexer.index_documents()
    print(f"Indexing result: {result}")

if __name__ == "__main__":
    main() 