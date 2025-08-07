import re
from typing import List, Dict, Any
import logging

logger = logging.getLogger(__name__)

class SemanticChunker:
    """Advanced chunking for markdown documents with code awareness"""
    
    def __init__(self, chunk_size: int = 512, overlap: int = 50, min_chunk_size: int = 100):
        self.chunk_size = chunk_size
        self.overlap = overlap
        self.min_chunk_size = min_chunk_size
    
    def chunk_document(self, content: str, file_path: str = "") -> List[Dict[str, Any]]:
        """Main chunking method that preserves document structure"""
        
        # Extract metadata
        title = self._extract_title(content)
        
        # Try different chunking strategies
        chunks = []
        
        # Strategy 1: Chunk by headers (preserves structure)
        header_chunks = self._chunk_by_headers(content)
        if header_chunks:
            chunks.extend(header_chunks)
        
        # Strategy 2: Chunk long sections that didn't fit in headers
        for chunk in chunks.copy():
            if len(chunk["content"]) > self.chunk_size * 2:
                chunks.remove(chunk)
                sub_chunks = self._chunk_by_sentences(chunk["content"])
                for sub_chunk in sub_chunks:
                    chunks.append({
                        "content": sub_chunk,
                        "file_path": file_path,
                        "title": title,
                        "chunk_type": "sentence_split",
                        "parent_section": chunk.get("section", "")
                    })
        
        # Add metadata and IDs
        for i, chunk in enumerate(chunks):
            chunk["chunk_id"] = f"{file_path}#{i}"
            chunk["chunk_index"] = i
            chunk["total_chunks"] = len(chunks)
        
        logger.info(f"Created {len(chunks)} chunks from {file_path}")
        return chunks
    
    def _extract_title(self, content: str) -> str:
        """Extract document title from markdown"""
        lines = content.split('\n')
        for line in lines:
            if line.strip().startswith('# '):
                return line.strip()[2:].strip()
        return "Untitled"
    
    def _chunk_by_headers(self, content: str) -> List[Dict[str, Any]]:
        """Chunk by markdown headers, preserving hierarchy"""
        chunks = []
        
        # Split by headers (##, ###, etc.)
        sections = re.split(r'\n(#{2,6}\s+.*?)\n', content)
        
        current_section = ""
        current_header = ""
        
        for i, section in enumerate(sections):
            if re.match(r'^#{2,6}\s+', section):
                # Save previous section if it exists
                if current_section.strip() and len(current_section.strip()) > self.min_chunk_size:
                    chunks.append({
                        "content": current_section.strip(),
                        "section": current_header,
                        "chunk_type": "header_section"
                    })
                
                # Start new section
                current_header = section.strip()
                current_section = section + "\n"
            else:
                current_section += section
        
        # Add the last section
        if current_section.strip() and len(current_section.strip()) > self.min_chunk_size:
            chunks.append({
                "content": current_section.strip(),
                "section": current_header,
                "chunk_type": "header_section"
            })
        
        return chunks
    
    def _chunk_by_sentences(self, text: str) -> List[str]:
        """Chunk text by sentences with overlap"""
        
        # Preserve code blocks
        code_blocks = []
        code_pattern = r'```[\s\S]*?```'
        
        def replace_code_block(match):
            code_blocks.append(match.group(0))
            return f"[CODE_BLOCK_{len(code_blocks)-1}]"
        
        text_with_placeholders = re.sub(code_pattern, replace_code_block, text)
        
        # Split by sentences
        sentences = re.split(r'(?<=[.!?])\s+', text_with_placeholders)
        
        chunks = []
        current_chunk = ""
        
        for sentence in sentences:
            if len(current_chunk + sentence) > self.chunk_size:
                if current_chunk:
                    # Restore code blocks
                    restored_chunk = current_chunk
                    for i, code_block in enumerate(code_blocks):
                        restored_chunk = restored_chunk.replace(f"[CODE_BLOCK_{i}]", code_block)
                    chunks.append(restored_chunk.strip())
                
                current_chunk = sentence
            else:
                current_chunk += " " + sentence if current_chunk else sentence
        
        # Add remaining chunk
        if current_chunk:
            restored_chunk = current_chunk
            for i, code_block in enumerate(code_blocks):
                restored_chunk = restored_chunk.replace(f"[CODE_BLOCK_{i}]", code_block)
            chunks.append(restored_chunk.strip())
        
        return chunks
    
    def _preserve_code_blocks(self, text: str) -> str:
        """Ensure code blocks aren't split"""
        # This is handled in _chunk_by_sentences
        return text 