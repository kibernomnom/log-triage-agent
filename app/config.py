from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    llm_base_url: str = "http://127.0.0.1:8080/v1"
    llm_model: str = "qwen2.5-7b"
    llm_timeout_seconds: int = 60
    db_path: str = "triage.db"

    class Config:
        env_prefix = "TRIAGE_"


settings = Settings()
