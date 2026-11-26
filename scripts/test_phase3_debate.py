import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.agents.factory import create_debater_a, create_debater_b
from app.crews.debate_crew import run_validated_task
from app.models.schemas import Argument
from app.services.llm_service import get_crewai_llm
from app.tasks.factory import create_opening_task, create_rebuttal_task
from config.settings import settings


def print_argument(arg: Argument) -> None:
    print(f"\n[{arg.agent} | Ronda {arg.round} | Posição: {arg.position.upper()}]")
    print(f"Tese: {arg.main_argument}")
    print("Pontos de suporte:")
    for pt in arg.supporting_points:
        print(f"  - {pt}")
    if arg.response_to_opponent:
        print(f"Resposta ao adversário: {arg.response_to_opponent}")
    print(f"Conclusão: {arg.conclusion}")


def main() -> None:
    topic = "A inteligência artificial vai eliminar mais empregos do que aqueles que cria."
    print(f"=== AI DEBATE ARENA — Teste Fase 3 ===\nTema: {topic}\n")

    llm_a = get_crewai_llm(settings.debater_a_model, settings.debater_temperature)
    llm_b = get_crewai_llm(settings.debater_b_model, settings.debater_temperature)

    debater_a = create_debater_a(llm_a)
    debater_b = create_debater_b(llm_b)

    print("A gerar declarações iniciais (Ronda 0)...")
    arg_a0 = run_validated_task(
        debater_a,
        create_opening_task(debater_a, topic, "favor", "Debater A"),
        Argument,
        llm_a,
    )
    print_argument(arg_a0)

    arg_b0 = run_validated_task(
        debater_b,
        create_opening_task(debater_b, topic, "contra", "Debater B"),
        Argument,
        llm_b,
    )
    print_argument(arg_b0)

    print("\nA gerar réplicas (Ronda 1)...")
    arg_a1 = run_validated_task(
        debater_a,
        create_rebuttal_task(debater_a, topic, "favor", "Debater A", 1, arg_b0),
        Argument,
        llm_a,
    )
    print_argument(arg_a1)

    arg_b1 = run_validated_task(
        debater_b,
        create_rebuttal_task(debater_b, topic, "contra", "Debater B", 1, arg_a1),
        Argument,
        llm_b,
    )
    print_argument(arg_b1)

    print("\n=== Fase 3 concluída com sucesso ===")


if __name__ == "__main__":
    main()