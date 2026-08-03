from pathlib import Path
from dataclasses import dataclass

from langchain_text_splitters import MarkdownHeaderTextSplitter, RecursiveCharacterTextSplitter

from app.config import settings


@dataclass
class Chunk:
    doc_id: str
    heading: str
    content: str


_header_splitter = MarkdownHeaderTextSplitter(
    headers_to_split_on=[("##", "heading")],
    strip_headers=False,
)


def chunk_markdown_file(path: Path) -> list[Chunk]:
    text = path.read_text(encoding="utf-8")
    doc_id = path.stem

    # Passo 1: estrutura
    header_sections = _header_splitter.split_text(text)

    # Passo 2: tamanho + overlap, só onde necessário
    recursive_splitter = RecursiveCharacterTextSplitter(
        chunk_size=settings.chunk_size,
        chunk_overlap=settings.chunk_overlap,
        separators=["\n\n", "\n", ". ", " ", ""],
    )
    final_docs = recursive_splitter.split_documents(header_sections)

    return [
        Chunk(
            doc_id=doc_id,
            heading=doc.metadata.get("heading", "sem título"),
            content=doc.page_content,
        )
        for doc in final_docs
    ]