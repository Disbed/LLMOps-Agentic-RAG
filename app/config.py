from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    gemini_api_key: str = ""
    gemini_model: str = "gemini-3.1-flash-lite"
    temperature: float = 0.3

    researcher_prompt_version: str = "v1"
    writer_prompt_version: str = "v1"
    reviewer_prompt_version: str = "v1"

    top_k_documents: int = 4
    max_review_iterations: int = 2

    prompts_dir: str = "agents"
    knowledge_base_dir: str = "knowledge_base/docs"
    experiments_db: str = "data/experiments.db"

settings = Settings()
