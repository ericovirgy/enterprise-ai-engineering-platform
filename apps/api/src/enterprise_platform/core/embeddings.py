"""Embedding provider adapter for Ollama.

Supports batch embedding generation with configurable model,
base URL, timeout, retry policy, and dimension validation.
"""

import time
from typing import Any

import ollama

from enterprise_platform.core.config import get_settings


class OllamaEmbeddingProvider:
    """Ollama embedding provider adapter."""

    def __init__(
        self,
        model: str = "bge-m3",
        base_url: str = "http://localhost:11434",
        timeout: int = 30,
        max_retries: int = 3,
        batch_size: int = 20,
    ):
        self.model = model
        self.base_url = base_url
        self.timeout = timeout
        self.max_retries = max_retries
        self.batch_size = batch_size
        self._client = ollama.Client(host=base_url)

    def embed(
        self, texts: list[str], validate_dimensions: bool = True
    ) -> list[list[float]]:
        """Generate embeddings for a list of texts.
        
        Args:
            texts: List of text strings to embed
            validate_dimensions: If True, validate that all embeddings have the same dimension
            
        Returns:
            List of embedding vectors (each is a list of floats)
            
        Raises:
            ValueError: If texts is empty or contains empty strings
            RuntimeError: If embedding generation fails after retries
        """
        if not texts:
            raise ValueError("Empty text list provided for embedding")
        
        # Validate inputs
        for i, text in enumerate(texts):
            if not isinstance(text, str) or not text.strip():
                raise ValueError(f"Empty or invalid text at index {i}")
        
        # Limit batch size
        if len(texts) > self.batch_size:
            raise ValueError(f"Batch size exceeds limit ({self.batch_size})")
        
        # Generate embeddings with retry
        embeddings = []
        for attempt in range(self.max_retries):
            try:
                response = self._client.embed(model=self.model, input=texts)
                embeddings = response.embeddings
                
                if not embeddings or len(embeddings) != len(texts):
                    raise RuntimeError(
                        f"Embedding count mismatch: expected {len(texts)}, got {len(embeddings)}"
                    )
                
                # Validate dimensions
                if validate_dimensions:
                    dims = {len(e) for e in embeddings}
                    if len(dims) > 1:
                        raise RuntimeError(f"Inconsistent embedding dimensions: {dims}")
                
                return embeddings
                
            except Exception as e:
                if attempt < self.max_retries - 1:
                    time.sleep(2 ** attempt)  # Exponential backoff
                    continue
                else:
                    raise RuntimeError(
                        f"Embedding generation failed after {self.max_retries} attempts: {e}"
                    )
        
        raise RuntimeError("Embedding generation failed unexpectedly")

    def embed_single(self, text: str) -> list[float]:
        """Generate embedding for a single text."""
        return self.embed([text])[0]

    def get_model_info(self) -> dict[str, Any]:
        """Get information about the embedding model."""
        try:
            response = self._client.show(model=self.model)
            return {
                "model": self.model,
                "digest": response.get("digest", "unknown"),
                "details": response.get("details", {}),
            }
        except Exception:
            return {
                "model": self.model,
                "digest": "unknown",
                "details": {},
            }


def get_embedding(
    text: str,
    model: str = "bge-m3",
    base_url: str | None = None,
) -> list[float]:
    """Convenience function to get a single embedding.
    
    Args:
        text: Text to embed
        model: Model name (default: bge-m3)
        base_url: Ollama base URL (default: from settings or localhost)
    
    Returns:
        Embedding vector as list of floats
    """
    if base_url is None:
        settings = get_settings()
        base_url = getattr(settings, "ollama_base_url", "http://localhost:11434")
    
    provider = OllamaEmbeddingProvider(
        model=model,
        base_url=base_url,
    )
    return provider.embed_single(text)


def get_embeddings(
    texts: list[str],
    model: str = "bge-m3",
    base_url: str | None = None,
) -> list[list[float]]:
    """Convenience function to get multiple embeddings.
    
    Args:
        texts: List of texts to embed
        model: Model name (default: bge-m3)
        base_url: Ollama base URL (default: from settings or localhost)
    
    Returns:
        List of embedding vectors
    """
    if base_url is None:
        settings = get_settings()
        base_url = getattr(settings, "ollama_base_url", "http://localhost:11434")
    
    provider = OllamaEmbeddingProvider(
        model=model,
        base_url=base_url,
    )
    return provider.embed(texts)