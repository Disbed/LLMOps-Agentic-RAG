from crewai.tools import tool
from crew.vector_store import VectorStoreRetriever

_VectorStoreRetriever = VectorStoreRetriever()

@tool("buscar_documentacao")
def buscar_documentacao(query: str) -> str:
    """Busca trechos relevantes da documentação técnica indexada
    (FastAPI e CrewAI) para uma pergunta ou termo de busca."""
    results = _VectorStoreRetriever.search(query)
    if not results:
        return "Nenhum trecho relevante encontrado para essa busca."
    return "\n\n---\n\n".join(
        f"[{r['doc_id']} > {r['heading']}] (relevância={r['score']:.2f})\n{r['content']}"
        for r in results
    )