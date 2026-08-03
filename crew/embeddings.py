from google import genai
from app.config import settings

_client = genai.Client(api_key=settings.gemini_api_key)

def embed_texts(texts: list[str], task_type: str = "RETRIEVAL_DOCUMENT") -> list[list[float]]:
    response = _client.models.embed_content(
        model=settings.embedding_model,
        contents=texts,
        config={"task_type": task_type, "output_dimensionality": settings.embedding_output_dim},
    )
    return [e.values for e in response.embeddings]

def embed_query(query: str) -> list[float]:
    return embed_texts([query], task_type="RETRIEVAL_QUERY")[0]