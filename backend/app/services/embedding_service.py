from sentence_transformers import SentenceTransformer
import numpy as np

# loaded once at startup - small model (~90MB), runs fine on CPU
_model = SentenceTransformer("all-MiniLM-L6-v2")


def embed_text(text: str) -> list[float]:
    """Turns text into a 384-dimensional vector representing its meaning."""
    vector = _model.encode(text, convert_to_numpy=True)
    return vector.tolist()


def cosine_similarity(vec_a: list[float], vec_b: list[float]) -> float:
    """Returns a score from -1 to 1 (higher = more semantically similar)."""
    a = np.array(vec_a)
    b = np.array(vec_b)
    return float(np.dot(a, b) / (np.linalg.norm(a) * np.linalg.norm(b) + 1e-8))