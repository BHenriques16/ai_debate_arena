import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.models.schemas import Argument, CritiqueReport, DebateConfig, Evaluation
from app.services.debate_service import DebateService
from config.settings import settings


def print_event(status: str, payload: object) -> None:
    print(f"\n>>> {status}")
    if isinstance(payload, Argument):
        print(f"[{payload.agent} | Ronda {payload.round} | {payload.position.upper()}]")
        print(f"Tese: {payload.main_argument}")
        if payload.response_to_opponent:
            print(f"Resposta: {payload.response_to_opponent}")
    elif isinstance(payload, CritiqueReport):
        for c in payload.critiques:
            print(f"  [{c.target_agent} | {c.issue_type} | {c.severity}] \"{c.quoted_text}\"")
            print(f"    -> {c.explanation}")
    elif isinstance(payload, Evaluation):
        print("\n=== AVALIAÇÃO FINAL DO JUIZ ===")
        for agent_name, sc in payload.scores.items():
            print(
                f"{agent_name}: Média {sc.average}/5 "
                f"(Clareza={sc.clarity}, Coerência={sc.coherence}, Relevância={sc.relevance}, "
                f"Resposta={sc.responsiveness}, Suporte={sc.support})"
            )
        print(f"\nVeredicto: {payload.verdict}")
        print(f"Justificação: {payload.justification}")
        print(f"Confiança: {payload.confidence.upper()} — {payload.confidence_explanation}")


def main() -> None:
    config = DebateConfig(
        topic="A inteligência artificial vai eliminar mais empregos do que aqueles que cria.",
        num_rounds=1,
        debater_a_model=settings.debater_a_model,
        debater_b_model=settings.debater_b_model,
        critic_model=settings.critic_model,
        judge_model=settings.judge_model,
        debater_temperature=settings.debater_temperature,
        analyst_temperature=settings.analyst_temperature,
        enable_critic=True,
        enable_judge=True,
    )

    print("=== AI DEBATE ARENA — Teste Fase 5 (4 Agentes) ===")
    print(f"Tema: {config.topic}")

    service = DebateService()
    session = service.run_debate(config=config, on_event=print_event, save_to_disk=True)

    print("\n=== Resumo ===")
    print(f"ID: {session.id} | Chamadas: {session.metrics.llm_calls} | Tempo: {session.metrics.duration_seconds}s")
    print(f"Guardado em: data/debates/{session.id}.json")


if __name__ == "__main__":
    main()