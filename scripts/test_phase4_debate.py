import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.models.schemas import Argument, DebateConfig
from app.services.debate_service import DebateService
from config.settings import settings


def print_progress(status: str, arg: Argument) -> None:
    print(f"\n>>> {status}")
    print(f"[{arg.agent} | Ronda {arg.round} | {arg.position.upper()}]")
    print(f"Tese: {arg.main_argument}")
    for pt in arg.supporting_points:
        print(f"  - {pt}")
    if arg.response_to_opponent:
        print(f"Resposta ao adversário: {arg.response_to_opponent}")
    print(f"Conclusão: {arg.conclusion}")


def main() -> None:
    config = DebateConfig(
        topic="A inteligência artificial vai eliminar mais empregos do que aqueles que cria.",
        num_rounds=2,
        debater_a_model=settings.debater_a_model,
        debater_b_model=settings.debater_b_model,
        debater_temperature=settings.debater_temperature,
    )

    print(f"=== AI DEBATE ARENA — Teste Fase 4 ({config.num_rounds} rondas) ===")
    print(f"Tema: {config.topic}")

    service = DebateService()
    session = service.run_debate(config=config, on_argument=print_progress, save_to_disk=True)

    print("\n=== Resumo da Execução ===")
    print(f"ID da sessão: {session.id}")
    print(f"Total de intervenções: {len(session.arguments)}")
    print(f"Chamadas ao LLM: {session.metrics.llm_calls}")
    print(f"Tempo total: {session.metrics.duration_seconds}s")
    print(f"Guardado em: data/debates/{session.id}.json")


if __name__ == "__main__":
    main()