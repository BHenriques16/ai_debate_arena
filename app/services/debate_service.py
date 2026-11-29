import time
from typing import Callable
from app.agents.factory import (
    create_critic,
    create_debater_a,
    create_debater_b,
    create_judge,
)
from app.crews.debate_crew import run_validated_task
from app.models.schemas import (
    Argument,
    CritiqueReport,
    DebateConfig,
    DebateMetrics,
    DebateSession,
    Evaluation,
)
from app.nlp.semantic_analyzer import SemanticAnalyzer
from app.services.history_service import HistoryService
from app.services.llm_service import get_crewai_llm
from app.tasks.factory import (
    create_critic_task,
    create_judge_task,
    create_opening_task,
    create_rebuttal_task,
)
from config.settings import settings

ProgressCallback = Callable[[str, object], None]


class DebateService:
    """Orquestra a execução multi-ronda de debates, análise crítica, avaliação, PLN e persistência."""

    def __init__(
        self,
        history_service: HistoryService | None = None,
        task_runner: Callable = run_validated_task,
        semantic_analyzer: SemanticAnalyzer | None = None,
    ) -> None:
        self.history_service = history_service or HistoryService()
        self.task_runner = task_runner
        self.semantic_analyzer = semantic_analyzer or SemanticAnalyzer()

    def run_debate(
        self,
        config: DebateConfig,
        on_event: ProgressCallback | None = None,
        save_to_disk: bool = True,
    ) -> DebateSession:
        """Executa o fluxo completo: Abertura -> Rondas (+ Crítico) -> Juiz -> PLN -> Persistência."""
        if config.num_rounds > settings.max_rounds:
            raise ValueError(
                f"Número de rondas ({config.num_rounds}) excede o limite máximo ({settings.max_rounds})."
            )

        start_time = time.perf_counter()
        llm_calls = 0

        llm_a = get_crewai_llm(config.debater_a_model, config.debater_temperature)
        llm_b = get_crewai_llm(config.debater_b_model, config.debater_temperature)
        debater_a = create_debater_a(llm_a)
        debater_b = create_debater_b(llm_b)

        llm_critic = (
            get_crewai_llm(config.critic_model, config.analyst_temperature)
            if config.enable_critic
            else None
        )
        critic = create_critic(llm_critic) if llm_critic else None

        llm_judge = (
            get_crewai_llm(config.judge_model, config.analyst_temperature)
            if config.enable_judge
            else None
        )
        judge = create_judge(llm_judge) if llm_judge else None

        session = DebateSession(config=config)

        # Ronda 0 — Declarações iniciais independentes
        arg_a0: Argument = self.task_runner(
            debater_a,
            create_opening_task(debater_a, config.topic, "favor", "Debater A"),
            Argument,
            llm_a,
        )
        llm_calls += 1
        session.arguments.append(arg_a0)
        if on_event:
            on_event("Ronda 0 — Debater A concluído", arg_a0)

        arg_b0: Argument = self.task_runner(
            debater_b,
            create_opening_task(debater_b, config.topic, "contra", "Debater B"),
            Argument,
            llm_b,
        )
        llm_calls += 1
        session.arguments.append(arg_b0)
        if on_event:
            on_event("Ronda 0 — Debater B concluído", arg_b0)

        last_b = arg_b0

        # Rondas 1..N — Réplicas + Análise Crítica
        for round_num in range(1, config.num_rounds + 1):
            previous_history = list(session.arguments)

            arg_a: Argument = self.task_runner(
                debater_a,
                create_rebuttal_task(
                    agent=debater_a,
                    topic=config.topic,
                    position="favor",
                    agent_name="Debater A",
                    round_num=round_num,
                    opponent_argument=last_b,
                    history=session.arguments,
                ),
                Argument,
                llm_a,
            )
            llm_calls += 1
            session.arguments.append(arg_a)
            if on_event:
                on_event(f"Ronda {round_num} — Debater A concluído", arg_a)

            arg_b: Argument = self.task_runner(
                debater_b,
                create_rebuttal_task(
                    agent=debater_b,
                    topic=config.topic,
                    position="contra",
                    agent_name="Debater B",
                    round_num=round_num,
                    opponent_argument=arg_a,
                    history=session.arguments,
                ),
                Argument,
                llm_b,
            )
            llm_calls += 1
            session.arguments.append(arg_b)
            if on_event:
                on_event(f"Ronda {round_num} — Debater B concluído", arg_b)

            if critic and llm_critic:
                report: CritiqueReport = self.task_runner(
                    critic,
                    create_critic_task(
                        agent=critic,
                        topic=config.topic,
                        round_num=round_num,
                        arg_a=arg_a,
                        arg_b=arg_b,
                        previous_history=previous_history,
                    ),
                    CritiqueReport,
                    llm_critic,
                )
                llm_calls += 1
                session.critiques.extend(report.critiques)
                if on_event:
                    on_event(f"Ronda {round_num} — Analista Crítico concluído", report)

            last_b = arg_b

        # Avaliação Final — Juiz
        if judge and llm_judge:
            evaluation: Evaluation = self.task_runner(
                judge,
                create_judge_task(
                    agent=judge,
                    topic=config.topic,
                    arguments=session.arguments,
                    critiques=session.critiques,
                ),
                Evaluation,
                llm_judge,
            )
            llm_calls += 1
            session.evaluation = evaluation
            if on_event:
                on_event("Avaliação Final — Juiz concluído", evaluation)

        # Análise Semântica (PLN — Embeddings)
        semantic_analysis = self.semantic_analyzer.analyze(session.arguments)
        session.semantic_analysis = semantic_analysis
        if on_event:
            on_event("Análise Semântica (PLN) concluída", semantic_analysis)

        elapsed = round(time.perf_counter() - start_time, 2)
        session.metrics = DebateMetrics(duration_seconds=elapsed, llm_calls=llm_calls)

        if save_to_disk:
            self.history_service.save(session)

        return session