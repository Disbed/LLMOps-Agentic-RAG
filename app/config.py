from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


    gemini_api_key: str = Field(default="", validation_alias="GOOGLE_API_KEY")
    gemini_model: str = Field(default="",validation_alias="GEMINI_LLM_MODEL")
    temperature: float = Field(default="", validation_alias="TEMPERATURE")
    gemini_judge: str = Field(default="",validation_alias="GEMINI_LLM_JUDGE")
    
    embedding_model: str = "intfloat/multilingual-e5-base"
    chroma_persist_dir: str = "data/chroma"
    chroma_collection_name: str = "docs"

    
    researcher_prompt_version: str = Field(default="", validation_alias="RESEARCHER_PROMPT")
    writer_prompt_version: str = Field(default="", validation_alias="WRITER_PROMPT")
    reviewer_prompt_version: str = Field(default="", validation_alias="REVIEWER_PROMPT")

    
    top_k_documents: int = 4
    max_review_iterations: int = 2
    chunk_size: int = 800
    chunk_overlap: int = 120
    
    prompts_dir: str = "agents"
    knowledge_base_dir: str = "knowledge_base/docs"
    experiments_db: str = "data/experiments.db"

settings = Settings()
