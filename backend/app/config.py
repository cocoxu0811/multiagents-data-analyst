from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    app_name: str = "DataAnalyst Multi-Agent"
    debug: bool = True

    minimax_api_key: str = ""
    minimax_base_url: str = "https://api.minimaxi.com/v1"
    minimax_model: str = "MiniMax-M2.7"

    upload_dir: str = "uploads"
    max_upload_size_mb: int = 100

    redis_url: str = "redis://localhost:6379"
    use_redis: bool = False

    max_sql_retries: int = 3

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8"}


@lru_cache
def get_settings() -> Settings:
    return Settings()
