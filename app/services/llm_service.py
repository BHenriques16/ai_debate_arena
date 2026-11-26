import os
import requests
from crewai import LLM
from config.settings import settings

# Evita o prompt interativo de partilha de traces do CrewAI
os.environ.setdefault("CREWAI_TRACING_ENABLED", "false")


class OllamaConnectionError(RuntimeError):
    """Exceção lançada quando não é possível comunicar com o servidor Ollama."""


def check_ollama_health(timeout: int = 5) -> bool:
    """Verifica se o serviço Ollama está acessível."""
    try:
        response = requests.get(f"{settings.ollama_base_url}/api/tags", timeout=timeout)
        response.raise_for_status()
        return True
    except requests.RequestException:
        return False


def list_available_models(timeout: int = 5) -> list[str]:
    """Devolve a lista de nomes dos modelos instalados no Ollama."""
    try:
        response = requests.get(f"{settings.ollama_base_url}/api/tags", timeout=timeout)
        response.raise_for_status()
        data = response.json()
        return [model["name"] for model in data.get("models", [])]
    except requests.RequestException as exc:
        raise OllamaConnectionError(
            f"Não foi possível ligar ao Ollama em {settings.ollama_base_url}. "
            "Verifica se o serviço está em execução."
        ) from exc


def get_crewai_llm(model_name: str | None = None, temperature: float | None = None) -> LLM:
    """Cria uma instância de LLM do CrewAI configurada para o Ollama local."""
    selected_model = model_name or settings.default_model
    selected_temp = (
        temperature if temperature is not None else settings.debater_temperature
    )

    prefixed_model = (
        selected_model
        if selected_model.startswith("ollama/")
        else f"ollama/{selected_model}"
    )

    return LLM(
        model=prefixed_model,
        base_url=settings.ollama_base_url,
        temperature=selected_temp,
        context_window_size=8192,
    )