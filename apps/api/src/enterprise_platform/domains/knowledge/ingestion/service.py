"""Document ingestion pipeline for the Knowledge domain.

Handles PDF, DOCX, TXT, and Markdown extraction with validation,
normalization, chunking, and embedding generation.
"""

import hashlib
import io
import os
import re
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


def validate_file(filename: str, content: bytes) -> tuple[bool, str | None]:
    """Validate extension, size and detected content type (never the browser's claim)."""
    ext = os.path.splitext(filename.lower())[1]
    if ext not in ALLOWED_EXTENSIONS:
        allowed = ", ".join(sorted(ALLOWED_EXTENSIONS))
        return False, f"Unsupported file extension: {ext or '(none)'}. Allowed: {allowed}"
    if not content:
        return False, "Empty file"
    if len(content) > MAX_FILE_SIZE:
        return False, "File too large (maximum 50 MB)"
    detected = magic.from_buffer(content[:8192], mime=True)
    if ext == ".pdf":
        matches = detected == "application/pdf"
    elif ext == ".docx":
        matches = detected in ALLOWED_MIME_TYPES | {"application/zip"}
    else:
        matches = detected.startswith("text/") or detected == "application/markdown"
    if not matches:
        return False, f"File content does not match its extension: {detected}"
    return True, None


def extract_text(filename: str, content: bytes) -> str:
    """Extract text from PDF, DOCX, TXT or Markdown. Raises ValueError."""
    ext = os.path.splitext(filename.lower())[1]
    try:
        if ext == ".pdf":
            pages = pypdf.PdfReader(io.BytesIO(content)).pages
            text = "\n\n".join(page.extract_text() or "" for page in pages)
        elif ext == ".docx":
            document = docx.Document(io.BytesIO(content))
            text = "\n".join(p.text for p in document.paragraphs)
        else:
            text = content.decode("utf-8", errors="replace").removeprefix("\ufeff")
    except Exception as exc:
        raise ValueError(f"Text extraction failed ({type(exc).__name__})") from exc
    if not text.strip():
        raise ValueError("No extractable text found")
    return text


def normalize_text(text: str) -> str:
    """Drop control characters and extra spaces, keeping line and paragraph breaks."""
    text = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]", "", text.replace("\r\n", "\n"))
    text = re.sub(r"[^\S\n]+", " ", text)
    return re.sub(r"\n{3,}", "\n\n", text).strip()


def chunk_text(
    text: str,
    chunk_size: int = 350,  # words
    overlap: int = 60,  # words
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
            chunk_body = " ".join(current_chunk)
            heading = _extract_heading(chunk_body)
            chunks.append({
                "text": chunk_body,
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
        chunk_body = " ".join(current_chunk)
        heading = _extract_heading(chunk_body)
        chunks.append({
            "text": chunk_body,
            "chunk_index": chunk_index,
            "page_number": None,
            "section_heading": heading,
        })
    
    return chunks


def _segment_sentences(text: str) -> list[str]:
    """Segment text into sentences using simple heuristics."""
    # Split on sentence-ending punctuation followed by whitespace
    # This is a simplified approach; for production, use nltk or spaCy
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


def detect_language(text: str) -> str:
    """Rough heuristic: Portuguese diacritics imply "pt", otherwise "en"."""
    return "pt" if any(c in "áàâãçéêíóôõúÁÀÂÃÇÉÊÍÓÔÕÚ" for c in text) else "en"
