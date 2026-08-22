import numpy as np

def max_similarity(vector: np.ndarray, source_vectors: np.ndarray) -> float:
    if source_vectors.size == 0: return 0.0
    return float(np.max(source_vectors @ vector.reshape(-1,1)))
