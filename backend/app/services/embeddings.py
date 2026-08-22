import numpy as np

class EmbeddingService:
    def __init__(self, model_name: str): self.model_name, self._model = model_name, None
    def embed(self, texts: list[str]) -> np.ndarray:
        if not texts: return np.empty((0,0))
        if self._model is None:
            from sentence_transformers import SentenceTransformer
            self._model=SentenceTransformer(self.model_name)
        return np.asarray(self._model.encode(texts, normalize_embeddings=True))
