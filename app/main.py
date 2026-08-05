from fastapi import FastAPI
from pydantic import BaseModel, Field
from contextlib import asynccontextmanager


from app.config import settings
from crew.pipeline import answer_question
from crew.vector_store import VectorStoreRetriever

@asynccontextmanager
async def lifespan(app: FastAPI):
    vs = VectorStoreRetriever()
    if vs.is_empty():
        vs.index_knowledge_base()
    yield
    
app = FastAPI(
    title="LLMOps Agentic RAG",
    description="Agente de Documentação Técnica sobre (FastAPI / CrewAI) com RAG, revisão automática e rastreamento de experimentos." ,
    version="0.1.0",
    )

class ChatRequest(BaseModel):
    question: str = Field(
        description="Enviar a Pergunta feita em linguagem Natural sobre FastAPI ou CrewAI",
        examples=["Como faço uma rota assíncrona no FastAPI?"],
    )

class ChatResponse(BaseModel):
    answer: str = Field(description="Resposta final, já revisada pelo agente reviewer.")
    approved: bool = Field(description="Se o reviewer aprovou a resposta dentro do limite de iterações.")
    iterations: int = Field(description="Quantas rodadas de escrita / revisão foram necessárias.")

@app.post("/chat", 
          response_model=ChatResponse, 
          summary="Faz a pergunta ao agente de Documentação",
          description="Executa o pipeline researcher -> writer -> reviewer e devolve a resposta da pergunta que foi feita, depois de revisada")
def chat(request: ChatRequest) -> ChatResponse:
    result = answer_question(request.question)
    return ChatResponse(answer=result["answer"], approved=result["approved"], iterations=result["iterations"])

@app.get("/health",
         summary="Retorna o status da API",
         description="Identifica qual o estado da API e retorna com OK se estiver funcional")
def health() -> dict:
    return {"status": "ok"}

class ConfigResponse(BaseModel):
    model: str
    temperature: float
    researcher_prompt_version: str
    writer_prompt_version: str
    reviewer_prompt_version: str
    top_k_documents: int
    max_review_iterations: int
    embedding_model: str

@app.get("/config", 
         response_model=ConfigResponse,
         summary="Especificações das configurações da API",
         description="Retorna modelo,temperatura, versões de prompt, top K, embedding model e Numero maximo de revisões"
         )
def get_config() -> ConfigResponse:
    return ConfigResponse(
        model=settings.gemini_model,
        temperature=settings.temperature,
        researcher_prompt_version=settings.researcher_prompt_version,
        writer_prompt_version=settings.writer_prompt_version,
        reviewer_prompt_version=settings.reviewer_prompt_version,
        top_k_documents=settings.top_k_documents,
        max_review_iterations=settings.max_review_iterations,
        embedding_model=settings.embedding_model
    )

