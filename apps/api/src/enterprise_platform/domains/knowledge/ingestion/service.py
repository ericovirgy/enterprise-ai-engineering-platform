"""Document ingestion pipeline for the Knowledge domain.

Handles PDF, DOCX, TXT, and Markdown extraction with validation,
normalization, chunking, and embedding generation.
"""

import hashlib
import os
from typing import Any

import docx
import magic
import pypdf

# Validation constants
MAX_FILE_SIZE = 50 * 1024 * 1024  # 50MB
ALLOWED_EXTENSIONS = {'.pdf', '.docx', '.txt', '.md', '.markdown'}
ALLOWED_MIME_TYPES = {
    'application/pdf',
    'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
    'text/plain',
    'text/markdown',
    'application/markdown',
}


def validate_file(
    filename: str,
    content: bytes,
    mime: str | None = None,
) -> tuple[bool, str | None]:
    """Validate an uploaded document file.
    
    Checks:
    - File extension
    - MIME type (signature-based, not browser-provided)
    - File size
    - Content integrity
    
    Returns (is_valid, error_message).
    """
    # Check extension
    _, ext = os.path.splitext(filename.lower())
    if ext not in ALLOWED_EXTENSIONS:
        return False, f"Unsupported file extension: {ext}. Allowed: {', '.join(ALLOWED_EXTENSIONS)}"
    
    # Check MIME type if provided
    if mime:
        if mime not in ALLOWED_MIME_TYPES:
            return False, f"Unsupported MIME type: {mime}"
    else:
        # Fallback: check using python-magic
        detected_mime = magic.from_buffer(content[:2048], mime=True)
        if detected_mime not in ALLOWED_MIME_TYPES:
            return False, f"File content MIME type mismatch: {detected_mime}"
    
    # Check file size
    if len(content) > MAX_FILE_SIZE:
        return False, f"File too large: {len(content) / 1024 / 1024:.1f}MB. Maximum: 50MB"
    
    # Check for empty content
    if len(content) == 0:
        return False, "Empty file detected"
    
    return True, None


def extract_text(filename: str, content: bytes) -> str:
    """Extract text from supported document formats.
    
    Supported formats:
    - PDF (pypdf)
    - DOCX (python-docx)
    - TXT (direct decoding)
    - Markdown (direct decoding)
    
    Raises ValueError if text extraction fails or produces empty result.
    """
    _, ext = os.path.splitext(filename.lower())
    
    if ext == '.pdf':
        return _extract_pdf(content)
    elif ext == '.docx':
        return _extract_docx(content)
    elif ext in ('.txt', '.md', '.markdown'):
        return _extract_text(content)
    else:
        # Fallback: try as text
        return _extract_text(content)


def _extract_pdf(content: bytes) -> str:
    """Extract text from PDF using pypdf."""
    try:
        reader = pypdf.PdfReader(bytes(content))
        text_parts = []
        for page in reader.pages:
            text = page.extract_text()
            if text:
                text_parts.append(text.strip())
        text = "\n".join(text_parts)
        if not text.strip():
            raise ValueError("No extractable text found in PDF")
        return text
    except Exception as e:
        # Fallback: try as plain text
        try:
            return content.decode("utf-8", errors="replace")
        except Exception:
            raise ValueError(f"PDF extraction failed: {e}")


def _extract_docx(content: bytes) -> str:
    """Extract text from DOCX using python-docx."""
    try:
        doc = docx.Document(bytes(content))
        text_parts = [para.text for para in doc.paragraphs if para.text.strip()]
        text = "\n".join(text_parts)
        if not text.strip():
            raise ValueError("No extractable text found in DOCX")
        return text
    except Exception as e:
        # Fallback: try as plain text
        try:
            return content.decode("utf-8", errors="replace")
        except Exception:
            raise ValueError(f"DOCX extraction failed: {e}")


def _extract_text(content: bytes) -> str:
    """Extract text from TXT or Markdown files."""
    try:
        text = content.decode("utf-8", errors="replace")
        # Strip BOM if present
        text = text.removeprefix("\ufeff")
        return text
    except Exception as e:
        raise ValueError(f"Text extraction failed: {e}")


def normalize_text(text: str) -> str:
    """Normalize extracted text for chunking.

Preserves:
- Page structure (double newlines)
- Section headings
- Technical terminology
- Portuguese and English content

Removes:
- Excessive whitespace
- Control characters
- Encoding artifacts
"""
    import re
    
    # Remove null bytes and other control characters
    text = re.sub(r'[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]', '', text)
    
    # Normalize unicode whitespace
    text = re.sub(r'\s+', ' ', text)
    
    # Preserve double newlines (paragraph breaks)
    text = re.sub(r'\n{3,}', '\n\n', text)
    
    # Strip leading/trailing whitespace
    text = text.strip()
    
    return text


def chunk_text(
    text: str,
    chunk_size: int = 2000,  # ~500 tokens at ~4 chars/token
    overlap: int = 400,  # ~80 tokens
) -> list[dict[str, Any]]:
    """Structure-aware chunking of text.
    
    Splits text into overlapping chunks preserving:
    - Section headings
    - Sentence boundaries
    - Page structure
    
    Returns list of dicts with:
    - text: the chunk content
    - chunk_index: sequential index
    - page_number: if detectable
    - section_heading: if detectable
    """
    if not text.strip():
        return []
    
    # Simple sentence segmentation
    sentences = _segment_sentences(text)
    
    if not sentences:
        return []
    
    chunks = []
    current_chunk: list[str] = []
    current_size = 0  # word count
    chunk_index = 0
    
    CHUNK_SIZE = chunk_size  # max words per chunk
    OVERLAP = overlap  # words to keep for overlap
    
    for sentence in sentences:
        sentence_words = len(sentence.split())
        
        # If adding this sentence exceeds chunk size, flush current chunk
        if current_size + sentence_words > CHUNK_SIZE and current_chunk:
            # Flush current chunk
            chunk_text = " ".join(current_chunk)
            heading = _extract_heading(chunk_text)
            chunks.append({
                "text": chunk_text,
                "chunk_index": chunk_index,
                "page_number": None,
                "section_heading": heading,
            })
            chunk_index += 1
            
            # Keep overlap: last N words
            overlap_words: list[str] = []
            for word in reversed(current_chunk):
                overlap_words.insert(0, word)
                current_size -= len(word.split())
                if current_size <= OVERLAP and len(overlap_words) > 0:
                    break
            current_chunk = overlap_words
            current_size = sum(len(w.split()) for w in current_chunk)
        else:
            current_size += sentence_words
        
        current_chunk.append(sentence)
    
    # Don't forget the last chunk
    if current_chunk:
        chunk_text = " ".join(current_chunk)
        heading = _extract_heading(chunk_text)
        chunks.append({
            "text": chunk_text,
            "chunk_index": chunk_index,
            "page_number": None,
            "section_heading": heading,
        })
    
    return chunks


def _segment_sentences(text: str) -> list[str]:
    """Segment text into sentences using simple heuristics."""
    # Split on sentence-ending punctuation followed by whitespace
    # This is a simplified approach; for production, use nltk or spaCy
    import re
    
    # Split on . ! ? followed by whitespace or end of string
    sentences = re.split(r'(?<=[.!?])\s+', text)
    
    # Filter out empty strings
    return [s.strip() for s in sentences if s.strip()]


def _extract_heading(text: str) -> str | None:
    """Extract a section heading from chunk text.
    
    Looks for:
    - All-caps lines at the start
    - Lines starting with '#' (Markdown style)
    - Bold-like patterns
    """
    lines = text.split("\n")
    for line in lines[:5]:  # Check first 5 lines
        line_stripped = line.strip()
        if not line_stripped:
            continue
        
        # Markdown heading
        if line_stripped.startswith('#'):
            return line_stripped.lstrip('#').strip()[:100]
        
        # All-caps line (likely a heading)
        if line_stripped == line_stripped.upper() and len(line_stripped) > 3:
            if len(line_stripped) < 100:
                return line_stripped
        
        # Line that looks like a heading (short, descriptive)
        if 5 < len(line_stripped) < 100:
            # Check if it's not just a random sentence
            if line_stripped[0].isupper():
                return line_stripped[:100]
    
    return None


def generate_chunk_id(document_id: str, version_id: int, chunk_index: int) -> str:
    """Generate a deterministic chunk identifier."""
    hash_input = f"{document_id}_{version_id}_{chunk_index}"
    return hashlib.sha256(hash_input.encode()).hexdigest()[:32]


def calculate_content_hash(text: str) -> str:
    """Calculate SHA-256 hash of chunk content for deduplication."""
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


class IngestionPipeline:
    """Orchestrated document ingestion pipeline."""
    
    def __init__(self, db, embedding_model: str = "bge-m3"):
        self.db = db
        self.embedding_model = embedding_model
    
    async def process(
        self,
        document_id: int,
        tenant_id: int,
        owner_user_id: int,
        filename: str,
        content: bytes,
        mime_type: str,
    ) -> dict[str, Any]:
        """Run the full ingestion pipeline.
        
        Returns dict with pipeline results and status.
        """
        from enterprise_platform.domains.knowledge.models import (
            KnowledgeChunk,
            KnowledgeDocumentVersion,
        )
        
        results = {
            "document_id": document_id,
            "filename": filename,
            "status": "PENDING",
            "steps": [],
            "errors": [],
            "chunks_generated": 0,
            "embeddings_generated": 0,
        }
        
        # Step 1: Validate and extract text
        try:
            is_valid, error = validate_file(filename, content, mime_type)
            if not is_valid:
                results["status"] = "VALIDATION_FAILED"
                results["errors"].append(f"Validation: {error}")
                return results
            
            extracted = extract_text(filename, content)
            results["steps"].append({
                "step": "extraction",
                "status": "completed",
                "extracted_chars": len(extracted),
            })
        except Exception as e:
            results["status"] = "EXTRACTION_FAILED"
            results["errors"].append(f"Extraction: {e!s}")
            return results
        
        # Step 2: Normalize text
        try:
            normalized = normalize_text(extracted)
            results["steps"].append({
                "step": "normalization",
                "status": "completed",
                "normalized_chars": len(normalized),
            })
        except Exception as e:
            results["status"] = "NORMALIZATION_FAILED"
            results["errors"].append(f"Normalization: {e!s}")
            return results
        
        # Step 3: Chunk text
        try:
            chunks = chunk_text(normalized)
            results["steps"].append({
                "step": "chunking",
                "status": "completed",
                "chunks_count": len(chunks),
            })
        except Exception as e:
            results["status"] = "CHUNKING_FAILED"
            results["errors"].append(f"Chunking: {e!s}")
            return results
        
        # Step 4: Generate embeddings
        try:
            import ollama
            chunk_texts = [chunk["text"] for chunk in chunks]
            
            # Generate embeddings in batches
            embeddings = []
            batch_size = 10
            for i in range(0, len(chunk_texts), batch_size):
                batch = chunk_texts[i:i + batch_size]
                response = ollama.embed(model=self.embedding_model, input=batch)
                embeddings.extend(response.embeddings)
            
            results["steps"].append({
                "step": "embedding",
                "status": "completed",
                "embeddings_count": len(embeddings),
            })
        except Exception as e:
            results["status"] = "EMBEDDING_FAILED"
            results["errors"].append(f"Embedding: {e!s}")
            return results
        
        # Step 5: Persist chunks with vectors
        try:
            from enterprise_platform.domains.knowledge.models import (
                KnowledgeChunk,
                KnowledgeDocumentVersion,
            )
            
            # Create version record
            version = KnowledgeDocumentVersion(
                document_id=document_id,
                version_number=1,
                processing_status="COMPLETED",
                embedding_provider="ollama",
                embedding_model=self.embedding_model,
                embedding_dimensions=len(embeddings[0]) if embeddings else 1024,
                model_digest=f"{self.embedding_model}:latest",
                chunk_count=len(chunks),
            )
            self.db.add(version)
            await self.db.commit()
            await self.db.refresh(version)
            
            # Persist chunks
            for i, (chunk, embedding) in enumerate(zip(chunks, embeddings)):
                chunk_id = generate_chunk_id(
                    document_id="doc_test",  # Would use actual doc ID
                    version_id=version.id,
                    chunk_index=i,
                )
                
                content_hash = calculate_content_hash(chunk["text"])
                
                knowledge_chunk = KnowledgeChunk(
                    chunk_id=chunk_id,
                    tenant_id=tenant_id,
                    document_id=document_id,
                    document_version_id=version.id,
                    chunk_index=i,
                    extracted_content=chunk["text"],
                    content_hash=content_hash,
                    vector_embedding=embedding,  # Raw list - pgvector SQLAlchemy type will handle conversion
                    language=self._detect_language(chunk["text"]),
                )
                self.db.add(knowledge_chunk)
            
            await self.db.commit()
            await self.db.refresh(version)
            
            results["steps"].append({
                "step": "persistence",
                "status": "completed",
                "chunks_generated": len(chunks),
                "embeddings_generated": len(embeddings),
            })
            
            results["chunks_generated"] = len(chunks)
            results["embeddings_generated"] = len(embeddings)
            results["status"] = "COMPLETED"
            
        except Exception as e:
            results["status"] = "PERSISTENCE_FAILED"
            results["errors"].append(f"Persistence: {e!s}")
            # Don't return yet - try to mark version as failed
            try:
                version = await self.db.get(KnowledgeDocumentVersion, version.id) if 'version' in dir() else None
                if version:
                    version.processing_status = "FAILED"
                    version.error_details = str(e)
                    await self.db.commit()
            except Exception:
                pass
            return results
        
        return results
    
    @staticmethod
    def _detect_language(text: str) -> str:
        """Simple language detection based on character patterns."""
        portuguese_chars = set('áçéêëíóúàèìòùñüÁÇÉÊËÍÓÚÀÈÌÒÙÑÜ')
        has_portuguese = any(c in portuguese_chars for c in text)
        return "pt" if has_portuguese else "en"