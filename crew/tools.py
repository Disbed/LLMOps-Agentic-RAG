from crewai.tools import tool
from crew.vector_store import VectorStoreRetriever

_VectorStoreRetriever = VectorStoreRetriever()

# Guarda os trechos brutos da última busca, para a Fase 6 (avaliação) conseguir
# medir faithfulness/context precision sobre o que o researcher realmente usou,
# em vez de re-buscar de forma independente e arriscar divergir.
_last_contexts: list[str] = []

@tool("buscar_documentacao")
def buscar_documentacao(query: str) -> str:
    """Busca trechos relevantes da documentação técnica indexada
    (FastAPI e CrewAI) para uma pergunta ou termo de busca."""
    results = _VectorStoreRetriever.search(query)
    _last_contexts.clear()
    _last_contexts.extend(r["content"] for r in results)
    if not results:
        return "Nenhum trecho relevante encontrado para essa busca."
    return "\n\n---\n\n".join(
        f"[{r['doc_id']} > {r['heading']}] (relevância={r['score']:.2f})\n{r['content']}"
        for r in results
    )