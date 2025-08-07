import re
from typing import List, Dict, Any, Tuple
import logging

logger = logging.getLogger(__name__)

class ImprovedSemanticChunker:
    """Advanced chunking for markdown documents with better structure preservation"""
    
    def __init__(self, 
                 chunk_size: int = 800,  # Increased from 512
                 overlap: int = 100,      # Increased overlap
                 min_chunk_size: int = 200,  # Increased minimum
                 max_chunk_size: int = 1500):  # Maximum to handle long code sections
        self.chunk_size = chunk_size
        self.overlap = overlap
        self.min_chunk_size = min_chunk_size
        self.max_chunk_size = max_chunk_size
    
    def chunk_document(self, content: str, file_path: str = "") -> List[Dict[str, Any]]:
        """Main chunking method with improved structure preservation"""
        
        # Extract document metadata
        title = self._extract_title(content)
        
        # Parse document structure
        sections = self._parse_markdown_structure(content)
        
        # Create chunks with proper hierarchy
        chunks = []
        
        for section in sections:
            section_chunks = self._chunk_section(section, title, file_path)
            chunks.extend(section_chunks)
        
        # Add chunk metadata and relationships
        self._add_chunk_metadata(chunks, file_path)
        
        logger.info(f"Created {len(chunks)} chunks from {file_path} (was creating only 3 before)")
        return chunks
    
    def _parse_markdown_structure(self, content: str) -> List[Dict[str, Any]]:
        """Parse markdown into hierarchical sections"""
        
        lines = content.split('\n')
        sections = []
        current_section = None
        current_content = []
        
        for line in lines:
            # Check if this is a header
            header_match = re.match(r'^(#{1,6})\s+(.+)', line.strip())
            
            if header_match:
                # Save previous section
                if current_section is not None:
                    current_section['content'] = '\n'.join(current_content)
                    sections.append(current_section)
                
                # Start new section
                level = len(header_match.group(1))
                title = header_match.group(2)
                
                current_section = {
                    'level': level,
                    'title': title,
                    'header_line': line,
                    'content': '',
                    'has_code': False,
                    'code_blocks': []
                }
                current_content = [line]  # Include the header in content
            else:
                if current_section is not None:
                    current_content.append(line)
                    
                    # Check for code blocks
                    if line.strip().startswith('```'):
                        current_section['has_code'] = True
                else:
                    # Content before first header - create introduction section
                    if not sections or sections[-1]['title'] != 'Introduction':
                        intro_section = {
                            'level': 1,
                            'title': 'Introduction',
                            'header_line': '',
                            'content': line,
                            'has_code': False,
                            'code_blocks': []
                        }
                        sections.append(intro_section)
                        current_section = intro_section
                        current_content = [line]
                    else:
                        current_content.append(line)
        
        # Add the last section
        if current_section is not None:
            current_section['content'] = '\n'.join(current_content)
            sections.append(current_section)
        
        return sections
    
    def _chunk_section(self, section: Dict[str, Any], doc_title: str, file_path: str) -> List[Dict[str, Any]]:
        """Chunk a single section intelligently"""
        
        content = section['content']
        section_title = section['title']
        
        # If section is small enough, keep as one chunk
        if len(content) <= self.max_chunk_size:
            return [{
                'content': content,
                'title': doc_title,
                'section': section_title,
                'level': section['level'],
                'has_code': section['has_code'],
                'chunk_type': 'complete_section',
                'file_path': file_path
            }]
        
        # For large sections, use intelligent splitting
        chunks = []
        
        if section['has_code']:
            # Special handling for code-heavy sections
            chunks = self._chunk_code_section(content, section_title, doc_title, file_path, section['level'])
        else:
            # Regular text chunking with overlap
            chunks = self._chunk_text_section(content, section_title, doc_title, file_path, section['level'])
        
        return chunks
    
    def _chunk_code_section(self, content: str, section_title: str, doc_title: str, 
                           file_path: str, level: int) -> List[Dict[str, Any]]:
        """Special chunking for sections with code blocks"""
        
        chunks = []
        
        # Split by code blocks but keep them with context
        parts = re.split(r'(```[\s\S]*?```)', content)
        
        current_chunk = ""
        current_has_code = False
        
        for part in parts:
            if part.strip().startswith('```'):
                # This is a code block
                code_with_context = current_chunk + "\n\n" + part
                
                if len(code_with_context) <= self.max_chunk_size:
                    current_chunk = code_with_context
                    current_has_code = True
                else:
                    # Save current chunk if it exists
                    if current_chunk.strip():
                        chunks.append({
                            'content': current_chunk.strip(),
                            'title': doc_title,
                            'section': section_title,
                            'level': level,
                            'has_code': current_has_code,
                            'chunk_type': 'code_section',
                            'file_path': file_path
                        })
                    
                    # Start new chunk with code block
                    current_chunk = part
                    current_has_code = True
            else:
                # Regular text
                if len(current_chunk + part) <= self.max_chunk_size:
                    current_chunk += part
                else:
                    # Save current chunk
                    if current_chunk.strip():
                        chunks.append({
                            'content': current_chunk.strip(),
                            'title': doc_title,
                            'section': section_title,
                            'level': level,
                            'has_code': current_has_code,
                            'chunk_type': 'code_section',
                            'file_path': file_path
                        })
                    
                    current_chunk = part
                    current_has_code = False
        
        # Add final chunk
        if current_chunk.strip():
            chunks.append({
                'content': current_chunk.strip(),
                'title': doc_title,
                'section': section_title,
                'level': level,
                'has_code': current_has_code,
                'chunk_type': 'code_section',
                'file_path': file_path
            })
        
        return chunks
    
    def _chunk_text_section(self, content: str, section_title: str, doc_title: str, 
                           file_path: str, level: int) -> List[Dict[str, Any]]:
        """Chunk regular text sections with overlap"""
        
        chunks = []
        
        # Split by paragraphs first
        paragraphs = content.split('\n\n')
        
        current_chunk = ""
        
        for paragraph in paragraphs:
            if len(current_chunk + paragraph) <= self.chunk_size:
                current_chunk += "\n\n" + paragraph if current_chunk else paragraph
            else:
                # Save current chunk
                if current_chunk.strip():
                    chunks.append({
                        'content': current_chunk.strip(),
                        'title': doc_title,
                        'section': section_title,
                        'level': level,
                        'has_code': False,
                        'chunk_type': 'text_section',
                        'file_path': file_path
                    })
                
                # Start new chunk with overlap
                if chunks:
                    # Add overlap from previous chunk
                    prev_content = chunks[-1]['content']
                    overlap_content = prev_content[-self.overlap:] if len(prev_content) > self.overlap else prev_content
                    current_chunk = overlap_content + "\n\n" + paragraph
                else:
                    current_chunk = paragraph
        
        # Add final chunk
        if current_chunk.strip():
            chunks.append({
                'content': current_chunk.strip(),
                'title': doc_title,
                'section': section_title,
                'level': level,
                'has_code': False,
                'chunk_type': 'text_section',
                'file_path': file_path
            })
        
        return chunks
    
    def _extract_title(self, content: str) -> str:
        """Extract document title from markdown"""
        lines = content.split('\n')
        for line in lines:
            if line.strip().startswith('# '):
                return line.strip()[2:].strip()
        return "Untitled"
    
    def _add_chunk_metadata(self, chunks: List[Dict[str, Any]], file_path: str):
        """Add metadata and relationships to chunks"""
        
        # First pass: add basic metadata
        for i, chunk in enumerate(chunks):
            chunk['chunk_id'] = f"{file_path}#{i}"
            chunk['chunk_index'] = i
            chunk['total_chunks'] = len(chunks)
        
        # Second pass: add navigation info
        for i, chunk in enumerate(chunks):
            if i > 0:
                chunk['prev_chunk'] = chunks[i-1]['chunk_id']
            if i < len(chunks) - 1:
                chunk['next_chunk'] = chunks[i+1]['chunk_id']


def test_improved_chunking():
    """Test the improved chunking on the API Gateway document"""
    
    chunker = ImprovedSemanticChunker()
    
    # Read the API Gateway document
    with open('output/E-Commerce-Microservice-master/02_api_gateway___dynamic_routing_.md', 'r') as f:
        content = f.read()
    
    chunks = chunker.chunk_document(content, '02_api_gateway___dynamic_routing_.md')
    
    print(f"Created {len(chunks)} chunks (vs 3 with old chunker)")
    
    for i, chunk in enumerate(chunks, 1):
        print(f"\n--- Chunk {i} ---")
        print(f"Section: {chunk['section']}")
        print(f"Has Code: {chunk['has_code']}")
        print(f"Type: {chunk['chunk_type']}")
        print(f"Size: {len(chunk['content'])} chars")
        
        # Check if this chunk contains the missing implementation details
        content = chunk['content']
        if "How It Works in Our Project" in content:
            print("🎯 FOUND: Contains 'How It Works in Our Project' section!")
        if "ApiGatewayApplication.java" in content:
            print("🎯 FOUND: Contains ApiGatewayApplication.java code!")
        if "application.yml" in content:
            print("🎯 FOUND: Contains application.yml config!")
        
        print(f"Preview: {content[:150]}...")

if __name__ == "__main__":
    test_improved_chunking() 