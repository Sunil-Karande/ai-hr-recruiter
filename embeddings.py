import numpy as np
from sentence_transformers import SentenceTransformer

# Load model once globally to avoid reloading on every call
_model = None


def load_model():
    """Load the sentence transformer model (cached after first load)."""
    global _model
    if _model is None:
        print("⏳ Loading embedding model...")
        _model = SentenceTransformer("all-mpnet-base-v2")
        print("✅ Embedding model loaded!")
    return _model


def get_embedding(text):
    """
    Generate a vector embedding for the given text.
    Returns a numpy array.
    """
    if not text or not text.strip():
        raise ValueError("Cannot generate embedding for empty text.")

    model     = load_model()
    embedding = model.encode(text, convert_to_numpy=True)
    return embedding


def embedding_to_string(embedding):
    """Convert numpy embedding array to a comma-separated string for DB storage."""
    return ",".join(map(str, embedding.tolist()))


def string_to_embedding(embedding_str):
    """Convert a stored comma-separated string back to numpy array."""
    try:
        values = list(map(float, embedding_str.split(",")))
        return np.array(values)
    except Exception as e:
        raise ValueError(f"Invalid embedding string: {str(e)}")


def get_batch_embeddings(texts):
    """
    Generate embeddings for a list of texts in one batch (faster).
    Returns a list of numpy arrays.
    """
    if not texts:
        return []

    model      = load_model()
    embeddings = model.encode(texts, convert_to_numpy=True, batch_size=32, show_progress_bar=False)
    return embeddings


if __name__ == "__main__":
    # Quick test
    sample_text = "Experienced Python developer with 5 years in machine learning and NLP."
    emb = get_embedding(sample_text)
    print(f"✅ Embedding shape : {emb.shape}")
    print(f"✅ First 5 values  : {emb[:5]}")

    emb_str = embedding_to_string(emb)
    emb_restored = string_to_embedding(emb_str)
    print(f"✅ Restore check   : {np.allclose(emb, emb_restored)}")