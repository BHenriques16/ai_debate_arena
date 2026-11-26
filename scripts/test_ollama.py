import sys
from pathlib import Path

# Garante que a raiz do projeto está no sys.path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.services.llm_service import (
    check_ollama_health,
    get_crewai_llm,
    list_available_models,
)
from config.settings import settings


def main() -> None:
    print(f"A verificar Ollama em {settings.ollama_base_url}...")
    if not check_ollama_health():
        print("ERRO: Ollama não está acessível. Executa 'ollama serve' e tenta novamente.")
        sys.exit(1)

    models = list_available_models()
    print(f"Modelos encontrados: {models}")

    if settings.default_model not in models:
        print(
            f"AVISO: '{settings.default_model}' não aparece exatamente na lista. "
            f"Se necessário, executa: ollama pull {settings.default_model}"
        )

    print(f"\nA testar chamada via CrewAI com '{settings.default_model}'...")
    llm = get_crewai_llm(model_name=settings.default_model, temperature=0.2)
    response = llm.call(
        "Responde em português com uma única frase curta: o que é um argumento dedutivo?"
    )

    print("\n--- Resposta do modelo ---")
    print(response)
    print("--------------------------")
    print("Fase 2 validada com sucesso.")


if __name__ == "__main__":
    main()