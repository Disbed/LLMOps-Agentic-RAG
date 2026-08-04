import sqlite3
import json
import uuid
from datetime import datetime, timezone
from pathlib import Path
from app.config import settings

def connect():
    Path(settings.experiments_db).parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(settings.experiments_db)
    conn.execute("""CREATE TABLE IF NOT EXISTS experiments (
      id TEXT PRIMARY KEY,
      timestamp TEXT NOT NULL,
      question TEXT NOT NULL,
      researcher_prompt_version TEXT,
      writer_prompt_version TEXT,
      reviewer_prompt_version TEXT,
      model TEXT,
      temperature REAL,
      params_json TEXT,
      approved INTEGER,
      iterations INTEGER,
      metrics_json TEXT,
      notes TEXT
  );"""
)
    return conn

def log_experiment(question: str, result: dict, usage_metrics=None) -> str:
    experiment_id = str(uuid.uuid4())
    params = {
        "top_k_documents": settings.top_k_documents,
        "max_review_iterations": settings.max_review_iterations,
        "chunk_size": settings.chunk_size,
        "chunk_overlap": settings.chunk_overlap,
        "embedding_model": settings.embedding_model,
    }
    metrics = {"usage": usage_metrics.model_dump() if usage_metrics else None}

    with connect() as conn:
        conn.execute(
            "INSERT INTO experiments VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (
                experiment_id,
                datetime.now(timezone.utc).isoformat(),
                question,
                settings.researcher_prompt_version,
                settings.writer_prompt_version,
                settings.reviewer_prompt_version,
                settings.gemini_model,
                settings.temperature,
                json.dumps(params),
                int(result["approved"]),
                result["iterations"],
                json.dumps(metrics),
                result.get("last_review", ""),
            ),
        )
    return experiment_id
