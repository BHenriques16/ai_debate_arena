from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    # Ollama
    ollama_base_url: str = "http://localhost:11434"

    # Modelos por agente
    default_model: str = "qwen2.5:7b"
    debater_a_model: str = "qwen2.5:7b"
    debater_b_model: str = "qwen2.5:7b"
    critic_model: str = "qwen2.5:7b"
    judge_model: str = "qwen2.5:7b"

    # Parâmetros de geração
    debater_temperature: float = 0.6
    analyst_temperature: float = 0.2

    # Limites do debate
    max_rounds: int = 5
    default_rounds: int = 2
    max_json_retries: int = 2

    # Caminhos
    base_dir: Path = Path(__file__).resolve().parent.parent
    debates_dir: Path = base_dir / "data" / "debates"

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


settings = Settings()