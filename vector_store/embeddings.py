# vector_store/embeddings.py

from sentence_transformers import SentenceTransformer
import numpy as np
from typing import List, Union, Optional
import torch

class EmbeddingGenerator:
    """Generate embeddings for text using sentence transformers"""
    
    def __init__(self, model_name: str = "all-MiniLM-L6-v2", device: Optional[str] = None):
        """
        Initialize the embedding generator
        
        Args:
            model_name: Name of the sentence-transformers model
            device: Device to run the model on ('cuda', 'cpu', or None for auto-detect)
        """
        self.model_name = model_name
        
        # Auto-detect device
        if device is None:
            self.device = 'cuda' if torch.cuda.is_available() else 'cpu'
        else:
            self.device = device
        
        print(f"🔄 Loading embedding model: {model_name} on {self.device}")
        self.model = SentenceTransformer(model_name)
        self.model.to(self.device)
        
        # Get embedding dimension
        self.dimension = self.model.get_sentence_embedding_dimension()
        print(f"✅ Model loaded. Embedding dimension: {self.dimension}")
    
    def generate(self, texts: Union[str, List[str]], batch_size: int = 32) -> np.ndarray:
        """
        Generate embeddings for text(s)
        
        Args:
            texts: Single text string or list of texts
            batch_size: Batch size for processing
            
        Returns:
            numpy array of embeddings
        """
        if isinstance(texts, str):
            texts = [texts]
        
        # Generate embeddings
        embeddings = self.model.encode(
            texts,
            batch_size=batch_size,
            show_progress_bar=False,
            convert_to_numpy=True,
            normalize_embeddings=True  # Important for cosine similarity
        )
        
        return embeddings.astype('float32')
    
    def generate_single(self, text: str) -> np.ndarray:
        """Generate embedding for a single text"""
        return self.generate([text])[0]
    
    def similarity(self, text1: str, text2: str) -> float:
        """Calculate cosine similarity between two texts"""
        emb1 = self.generate_single(text1)
        emb2 = self.generate_single(text2)
        
        # Cosine similarity
        similarity = np.dot(emb1, emb2) / (np.linalg.norm(emb1) * np.linalg.norm(emb2))
        return float(similarity)
    
    def batch_similarity(self, source_texts: List[str], target_texts: List[str]) -> np.ndarray:
        """Calculate similarity matrix between two sets of texts"""
        source_embs = self.generate(source_texts)
        target_embs = self.generate(target_texts)
        
        # Normalize
        source_embs = source_embs / np.linalg.norm(source_embs, axis=1, keepdims=True)
        target_embs = target_embs / np.linalg.norm(target_embs, axis=1, keepdims=True)
        
        # Cosine similarity matrix
        similarity_matrix = np.dot(source_embs, target_embs.T)
        return similarity_matrix

# For backward compatibility and easy import
def get_embedding_model(model_name: str = "all-MiniLM-L6-v2"):
    """Factory function to get embedding generator"""
    return EmbeddingGenerator(model_name)

# Global instance for convenience
_default_generator = None

def get_default_generator():
    """Get or create default embedding generator"""
    global _default_generator
    if _default_generator is None:
        _default_generator = EmbeddingGenerator()
    return _default_generator
