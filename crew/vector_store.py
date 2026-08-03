import chromadb
from pathlib import Path
from crew.chunking import chunk_markdown_file
from crew.embeddings import embed_texts, embed_query
from app.config import settings

class VectorStoreRetriever:
    """Retriever baseado em embeddings semânticos + ChromaDB.

    Mantém a mesma interface (.search(query, top_k) -> list[dict]) que um
    retriever TF-IDF teria -- isso é Dependency Inversion (SOLID, Fase 2 do
    seu roadmap): o resto da aplicação depende da INTERFACE de busca, não
    da implementação. Trocar TF-IDF <-> embeddings vira um detalhe interno.
    """

    def __init__(self, persist_dir: str = "data/chroma", collection_name: str = "docs"):
        self._client = chromadb.PersistentClient(path=persist_dir)
        self._collection = self._client.get_or_create_collection(collection_name)

    def is_empty(self) -> bool:
        return self._collection.count() == 0

    def index_knowledge_base(self, docs_dir: str | None = None) -> int:
        docs_dir = Path(docs_dir or settings.knowledge_base_dir)
        chunks = []
        for path in sorted(docs_dir.glob("*.md")):
            chunks.extend(chunk_markdown_file(path))
        if not chunks:
            return 0

        ids = [f"{c.doc_id}::{i}" for i, c in enumerate(chunks)]
        texts = [c.content for c in chunks]
        metadatas = [{"doc_id": c.doc_id, "heading": c.heading} for c in chunks]
        embeddings = embed_texts(texts, task_type="RETRIEVAL_DOCUMENT")

        self._collection.upsert(ids=ids, embeddings=embeddings, documents=texts, metadatas=metadatas)
        return len(chunks)

    def search(self, query: str, top_k: int | None = None) -> list[dict]:
        top_k = top_k or settings.top_k_documents
        query_embedding = embed_query(query)
        results = self._collection.query(query_embeddings=[query_embedding], n_results=top_k)

        return [
            {"doc_id": meta["doc_id"], "heading": meta["heading"], "content": doc, "score": 1 - dist}
            for doc, meta, dist in zip(
                results["documents"][0], results["metadatas"][0], results["distances"][0]
            )
        ]