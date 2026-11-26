from pathlib import Path
from app.models.schemas import (
    Argument,
    CriterionScores,
    Critique,
    CritiqueReport,
    DebateConfig,
    Evaluation,
)
from app.services.debate_service import DebateService
from app.services.history_service import HistoryService


def _fake_task_runner(agent, task, response_model, llm):
    if response_model is Argument:
        is_a = "Debater A" in agent.role
        agent_name = "Debater A" if is_a else "Debater B"
        position = "favor" if is_a else "contra"
        is_opening = "Ronda: 0" in task.description
        round_num = 0 if is_opening else (1 if "Ronda atual: 1." in task.description else 2)

        return Argument(
            agent=agent_name,
            round=round_num,
            position=position,
            main_argument=f"Argumento principal de {agent_name} na ronda {round_num}.",
            supporting_points=[f"Ponto 1 ({agent_name}, R{round_num})", f"Ponto 2 ({agent_name}, R{round_num})"],
            response_to_opponent="" if round_num == 0 else f"Resposta direta ao adversário na ronda {round_num}.",
            conclusion=f"Conclusão de {agent_name} na ronda {round_num}.",
        )

    if response_model is CritiqueReport:
        round_num = 1 if "Ronda em análise: 1." in task.description else 2
        return CritiqueReport(
            round=round_num,
            critiques=[
                Critique(
                    target_agent="Debater A",
                    round=round_num,
                    issue_type="needs_evidence",
                    quoted_text="Argumento principal de Debater A",
                    explanation="Falta fonte empírica concreta para sustentar a afirmação.",
                    severity="medium",
                )
            ],
        )

    if response_model is Evaluation:
        scores_a = CriterionScores(clarity=4, coherence=4, relevance=5, responsiveness=4, support=3)
        scores_b = CriterionScores(clarity=4, coherence=4, relevance=4, responsiveness=4, support=4)
        return Evaluation(
            scores={"Debater A": scores_a, "Debater B": scores_b},
            score_justifications={"Debater A": "Claro mas com menos suporte.", "Debater B": "Equilibrado."},
            strongest_arguments={"Debater A": ["Ponto 1"], "Debater B": ["Ponto 1"]},
            weaknesses=["Falta de dados primários"],
            contradictions=[],
            points_of_agreement=["O tema tem impacto relevante"],
            points_of_disagreement=["Magnitude do impacto"],
            verdict="Empate técnico com ligeira vantagem de suporte para Debater B.",
            justification="Ambos responderam de forma coerente, mas Debater B fundamentou melhor.",
            confidence="medium",
            confidence_explanation="Debate curto com apenas duas rondas de réplica.",
        )

    raise AssertionError(f"Modelo inesperado: {response_model}")


def test_full_four_agent_debate_and_persistence(tmp_path: Path) -> None:
    history = HistoryService(debates_dir=tmp_path)
    service = DebateService(history_service=history, task_runner=_fake_task_runner)

    config = DebateConfig(
        topic="O teletrabalho aumenta a produtividade das equipas tecnológicas.",
        num_rounds=2,
        enable_critic=True,
        enable_judge=True,
    )
    session = service.run_debate(config=config, save_to_disk=True)

    # 6 argumentos + 2 críticas (rondas 1 e 2) + 1 avaliação = 9 chamadas
    assert len(session.arguments) == 6
    assert len(session.critiques) == 2
    assert session.evaluation is not None
    assert session.evaluation.scores["Debater A"].average == 4.0
    assert session.metrics.llm_calls == 9

    loaded = history.load(session.id)
    assert loaded.evaluation is not None
    assert loaded.evaluation.verdict == session.evaluation.verdict