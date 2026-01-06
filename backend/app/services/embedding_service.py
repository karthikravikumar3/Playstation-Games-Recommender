"""Embedding service using SentenceTransformers."""
from typing import List
import logging
from sentence_transformers import SentenceTransformer

logger = logging.getLogger(__name__)


class EmbeddingService:
    """Service for generating vector embeddings using SentenceTransformers."""
    
    def __init__(self, model_name: str = "sentence-transformers/all-MiniLM-L6-v2"):
        """Initialize the embedding service.
        
        Args:
            model_name: Name of the SentenceTransformers model to use
        """
        self.model_name = model_name
        self.model: SentenceTransformer | None = None
        self._load_model()
        
    def _load_model(self):
        """Load the SentenceTransformers model."""
        try:
            logger.info(f"Loading embedding model: {self.model_name}")
            self.model = SentenceTransformer(self.model_name)
            logger.info("Embedding model loaded successfully")
        except Exception as e:
            logger.error(f"Error loading embedding model: {e}")
            raise
            
    def encode(self, texts: List[str]) -> List[List[float]]:
        """Generate embeddings for a list of texts.
        
        Args:
            texts: List of text strings to embed
            
        Returns:
            List of embedding vectors (each is a list of floats)
        """
        if not self.model:
            raise RuntimeError("Embedding model not loaded")
            
        if not texts:
            return []
            
        try:
            embeddings = self.model.encode(texts, convert_to_numpy=False, show_progress_bar=False)
            # Convert to list of lists
            if isinstance(embeddings, list):
                return [emb.tolist() if hasattr(emb, 'tolist') else emb for emb in embeddings]
            else:
                return embeddings.tolist()
        except Exception as e:
            logger.error(f"Error generating embeddings: {e}")
            raise
            
    def encode_single(self, text: str) -> List[float]:
        """Generate embedding for a single text.
        
        Args:
            text: Text string to embed
            
        Returns:
            Embedding vector as a list of floats
        """
        embeddings = self.encode([text])
        return embeddings[0] if embeddings else []
        
    def get_dimension(self) -> int:
        """Get the dimension of the embeddings.
        
        Returns:
            Dimension of the embedding vectors
        """
        if not self.model:
            raise RuntimeError("Embedding model not loaded")
        return self.model.get_sentence_embedding_dimension()

