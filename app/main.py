import csv
import json
import sqlite3
import time
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

from app.config import settings
from crew import trace
from crew.pipeline import answer_question, reload_pipeline
from crew.vector_store import VectorStoreRetriever

_session_stats = {"request_count": 0, "total_duration": 0.0}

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


@app.get("/dashboard", summary="Interface web de pergunta e monitoramento", include_in_schema=False)
def dashboard() -> FileResponse:
    return FileResponse("app/static/dashboard.html")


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
    trace.reset_trace()
    start = time.perf_counter()
    result = answer_question(request.question)
    duration = time.perf_counter() - start

    _session_stats["request_count"] += 1
    _session_stats["total_duration"] += duration

    return ChatResponse(answer=result["answer"], approved=result["approved"], iterations=result["iterations"])


@app.get("/trace",
         summary="Fluxo de execução da última pergunta",
         description="Sequência de eventos (tasks e tools) do CrewAI capturada durante a última chamada ao /chat")
def get_trace() -> list[dict]:
    return trace.LAST_TRACE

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


def _list_prompt_versions(agent_name: str) -> list[str]:
    base = Path(settings.prompts_dir) / agent_name
    if not base.exists():
        return []
    return sorted(p.name for p in base.iterdir() if p.is_dir())


@app.get("/prompt-versions",
         summary="Versões de prompt disponíveis por agente",
         description="Lista as pastas de versão existentes em agents/<agente>/, para preencher os seletores do dashboard")
def get_prompt_versions() -> dict:
    return {
        "researcher": _list_prompt_versions("researcher"),
        "writer": _list_prompt_versions("writer"),
        "reviewer": _list_prompt_versions("reviewer"),
    }


class UpdateConfigRequest(BaseModel):
    gemini_model: str | None = Field(default=None, description="Novo modelo Gemini (ex.: gemini/gemini-3.1-flash-lite)")
    researcher_prompt_version: str | None = Field(default=None, description="Nova versão do prompt do researcher")
    writer_prompt_version: str | None = Field(default=None, description="Nova versão do prompt do writer")
    reviewer_prompt_version: str | None = Field(default=None, description="Nova versão do prompt do reviewer")


@app.post("/config",
          response_model=ConfigResponse,
          summary="Atualiza modelo/versões de prompt em tempo real",
          description="Aplica as mudanças e reconstrói os agents/tasks/crews do CrewAI para usá-las na próxima pergunta")
def update_config(req: UpdateConfigRequest) -> ConfigResponse:
    if req.gemini_model:
        settings.gemini_model = req.gemini_model
    if req.researcher_prompt_version:
        settings.researcher_prompt_version = req.researcher_prompt_version
    if req.writer_prompt_version:
        settings.writer_prompt_version = req.writer_prompt_version
    if req.reviewer_prompt_version:
        settings.reviewer_prompt_version = req.reviewer_prompt_version

    reload_pipeline()

    return get_config()


class ExperimentSummary(BaseModel):
    id: str
    timestamp: str
    question: str
    model: str
    approved: bool
    iterations: int
    total_tokens: int | None


class ExperimentsResponse(BaseModel):
    total_experiments: int
    total_tokens: int
    session_requests: int
    session_avg_duration_seconds: float | None
    history: list[ExperimentSummary]


@app.get("/experiments",
         response_model=ExperimentsResponse,
         summary="Histórico de experimentos e métricas operacionais",
         description="Lê o histórico gravado pelo Experiment Tracking e combina com estatísticas da sessão atual do servidor")
def get_experiments() -> ExperimentsResponse:
    conn = sqlite3.connect(settings.experiments_db)
    conn.row_factory = sqlite3.Row
    rows = conn.execute("SELECT * FROM experiments ORDER BY timestamp DESC").fetchall()
    conn.close()

    history = []
    total_tokens = 0
    for row in rows:
        metrics = json.loads(row["metrics_json"] or "{}")
        tokens = (metrics.get("usage") or {}).get("total_tokens")
        if tokens:
            total_tokens += tokens
        history.append(ExperimentSummary(
            id=row["id"],
            timestamp=row["timestamp"],
            question=row["question"],
            model=row["model"],
            approved=bool(row["approved"]),
            iterations=row["iterations"],
            total_tokens=tokens,
        ))

    avg_duration = (
        _session_stats["total_duration"] / _session_stats["request_count"]
        if _session_stats["request_count"] else None
    )

    return ExperimentsResponse(
        total_experiments=len(history),
        total_tokens=total_tokens,
        session_requests=_session_stats["request_count"],
        session_avg_duration_seconds=avg_duration,
        history=history,
    )


EVAL_REPORT_PATH = Path("eval/report.csv")
_METRIC_COLUMNS = ["faithfulness", "answer_relevancy", "nv_response_groundedness", "context_precision"]


class EvalQuestionScore(BaseModel):
    question: str
    faithfulness: float | None
    answer_relevancy: float | None
    nv_response_groundedness: float | None
    context_precision: float | None


class EvalReportResponse(BaseModel):
    available: bool
    generated_at: str | None = None
    averages: dict[str, float | None] = {}
    questions: list[EvalQuestionScore] = []


def _parse_metric(value: str) -> float | None:
    if value in (None, ""):
        return None
    try:
        return float(value)
    except ValueError:
        return None


@app.get("/eval-report",
         response_model=EvalReportResponse,
         summary="Métricas da última avaliação automatizada (Ragas)",
         description="Lê eval/report.csv (gerado por `python -m eval.run_eval`) e devolve médias por métrica, "
                     "quebra por pergunta e a data/hora em que a avaliação foi executada")
def get_eval_report() -> EvalReportResponse:
    if not EVAL_REPORT_PATH.exists():
        return EvalReportResponse(available=False)

    generated_at = datetime.fromtimestamp(EVAL_REPORT_PATH.stat().st_mtime, tz=timezone.utc).isoformat()

    sums = {c: 0.0 for c in _METRIC_COLUMNS}
    counts = {c: 0 for c in _METRIC_COLUMNS}
    questions = []

    with EVAL_REPORT_PATH.open(newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            scores = {c: _parse_metric(row.get(c, "")) for c in _METRIC_COLUMNS}
            for c, value in scores.items():
                if value is not None:
                    sums[c] += value
                    counts[c] += 1
            questions.append(EvalQuestionScore(question=row["user_input"], **scores))

    averages = {c: (sums[c] / counts[c] if counts[c] else None) for c in _METRIC_COLUMNS}

    return EvalReportResponse(
        available=True,
        generated_at=generated_at,
        averages=averages,
        questions=questions,
    )

