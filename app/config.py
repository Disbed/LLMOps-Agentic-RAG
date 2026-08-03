from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


    gemini_api_key: str = Field(default="", validation_alias="GOOGLE_API_KEY")
    gemini_model: str = "gemini/gemini-2.5-flash-lite"
    temperature: float = 0.3

    
    embedding_model: str = "gemini-embedding-001"
    embedding_output_dim: int = 768
    chroma_persist_dir: str = "data/chroma"
    chroma_collection_name: str = "docs"

    
    researcher_prompt_version: str = "v1"
    writer_prompt_version: str = "v1"
    reviewer_prompt_version: str = "v1"

    
    top_k_documents: int = 4
    max_review_iterations: int = 2
    chunk_size: int = 800
    chunk_overlap: int = 120
    
    prompts_dir: str = "agents"
    knowledge_base_dir: str = "knowledge_base/docs"
    experiments_db: str = "data/experiments.db"

settings = Settings()
