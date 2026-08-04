from sentence_transformers import SentenceTransformer
from app.config import settings

_model = SentenceTransformer(settings.embedding_model)

_PREFIXES = {
    "RETRIEVAL_DOCUMENT": "passage: ",
    "RETRIEVAL_QUERY": "query: ",
}

def embed_texts(texts: list[str], task_type: str = "RETRIEVAL_DOCUMENT") -> list[list[float]]:
    prefix = _PREFIXES.get(task_type, "passage: ")
    prefixed = [prefix + t for t in texts]
    return _model.encode(prefixed, normalize_embeddings=True).tolist()

def embed_query(query: str) -> list[float]:
    return embed_texts([query], task_type="RETRIEVAL_QUERY")[0]
