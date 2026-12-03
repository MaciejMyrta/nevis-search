from functools import cache
import os

@cache
def get_embedding_model():
    from sentence_transformers import SentenceTransformer

    model_path = os.getenv("EMBEDDING_MODEL_PATH")
    return SentenceTransformer(
        model_path or "sentence-transformers/multi-qa-MiniLM-L6-cos-v1",
        device="cpu",
        local_files_only=bool(model_path),
    )


def embed_document(content: str) -> list[float]:
    return get_embedding_model().encode_document(content).tolist()

def embed_query(query: str) -> list[float]:
    return get_embedding_model().encode_query(query).tolist()