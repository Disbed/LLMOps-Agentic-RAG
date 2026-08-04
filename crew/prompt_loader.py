import yaml
from pathlib import Path
from functools import lru_cache
from app.config import settings

@lru_cache(maxsize=16)
def load_agent_config(agent_name: str, version: str) -> dict:
    path = Path(settings.prompts_dir) / agent_name / version / "config.yaml"
    if not path.exists():
        raise FileNotFoundError(f"Config não encontrada: {path}")
    return yaml.safe_load(path.read_text(encoding="utf-8"))

def get_active_config(agent_name: str) -> tuple[str, dict]:
    version_map = {
        "researcher": settings.researcher_prompt_version,
        "writer": settings.writer_prompt_version,
        "reviewer": settings.reviewer_prompt_version,
    }
    version = version_map[agent_name]

    config = load_agent_config(agent_name, version)
    system_path = Path(settings.prompts_dir) / agent_name / version / "system.md"
    system_prompt = system_path.read_text(encoding="utf-8") if system_path.exists() else ""
    return version, config, system_prompt
