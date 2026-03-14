from sentence_transformers import SentenceTransformer
import logging
from typing import List

logger = logging.getLogger(__name__)

class TextEmbedder:
    """Singleton wrapper for generating text embeddings using local SentenceTransformers."""
    
    _instance = None
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(TextEmbedder, cls).__new__(cls)
            cls._instance._initialized = False
        return cls._instance
        
    def __init__(self):
        if self._initialized:
            return
            
        logger.info("Initializing SentenceTransformer model 'all-MiniLM-L6-v2'...")
        # A fast, lightweight model suitable for semantic search and SEO text comparison.
        # Outputs 384-dimensional vectors.
        self.model = SentenceTransformer("all-MiniLM-L6-v2")
        self._initialized = True

    def get_embedding_dimension(self) -> int:
        return 384

    def embed_text(self, text: str) -> List[float]:
        """Generates a dense vector embedding for a single string of text."""
        try:
            embedding = self.model.encode(text, convert_to_numpy=True)
            return embedding.tolist()
        except Exception as e:
            logger.error(f"Error generating embedding: {str(e)}")
            # Return zero vector fallback to prevent pipeline crashes
            return [0.0] * self.get_embedding_dimension()

    def embed_batch(self, texts: List[str]) -> List[List[float]]:
        """Generates dense vector embeddings for a list of strings."""
        if not texts:
            return []
            
        try:
            embeddings = self.model.encode(texts, convert_to_numpy=True)
            return [emb.tolist() for emb in embeddings]
        except Exception as e:
            logger.error(f"Error generating batch embeddings: {str(e)}")
            return [[0.0] * self.get_embedding_dimension() for _ in texts]
