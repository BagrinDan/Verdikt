
from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    # CodeQL
    codeql_workspace_dir: Path
    codeql_results_dir: Path
    taint_path: Path

    codeql_execution_mode: str 
    codeql_container_name: str #= "verdikt-codeql"
    debug: bool = True
    docker_gid: int = 961

    # Detector
    ollama_url: str = "http://localhost:11434"
    default_detector_model: str
    default_advisor_model: str
    default_preset: str = "standard"

    
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")

settings = Settings()