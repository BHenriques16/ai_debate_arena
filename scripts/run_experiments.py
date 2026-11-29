import argparse
import csv
import json
import sys
import time
from pathlib import Path

# Garante que os imports de `app.*` funcionam ao correr diretamente da raiz
ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from crewai import Agent, Task
from pydantic import BaseModel

from app.agents.factory import create_judge
from app.crews.debate_crew import run_validated_task
from app.models.schemas import (
    Argument,
    DebateConfig,
    DebateMetrics,
    DebateSession,
    Evaluation,
)
from app.nlp.semantic_analyzer import SemanticAnalyzer
from app.services.debate_service import DebateService
from app.services.llm_service import (
    OllamaConnectionError,
    get_crewai_llm,
    list_available_models,
)
from app.tasks.factory import create_judge_task

EXPERIMENTS_DIR = ROOT_DIR / "data" / "experiments"
SUMMARY_CSV = EXPERIMENTS_DIR / "summary.csv"
SUMMARY_MD = EXPERIMENTS_DIR / "summary.md"

TOPIC_JOBS = "A inteligência artificial vai eliminar mais empregos do que aqueles que cria."
TOPIC_EDU = "O uso de IA generativa no ensino superior prejudica o desenvolvimento do pensamento crítico."
TOPIC_OPEN = "Os modelos de IA open-source representam um risco maior do que os modelos proprietários."

MODEL_QWEN = "qwen2.5:7b"
MODEL_LLAMA = "llama3.1:8b"


class SingleLLMOutput(BaseModel):
    favor: Argument
    contra: Argument


SINGLE_LLM_JSON_TEMPLATE = """{
  "favor": {
    "agent": "Debater A",
    "round": 0,
    "position": "favor",
    "main_argument": "<argumento principal a favor>",
    "supporting_points": ["<ponto 1>", "<ponto 2>", "<ponto 3>"],
    "response_to_opponent": "",
    "conclusion": "<conclusão a favor>"
  },
  "contra": {
    "agent": "Debater B",
    "round": 0,
    "position": "contra",
    "main_argument": "<argumento principal contra>",
    "supporting_points": ["<ponto 1>", "<ponto 2>", "<ponto 3>"],
    "response_to_opponent": "",
    "conclusion": "<conclusão contra>"
  }
}"""


def run_single_llm_baseline(topic: str, model_name: str, temperature: float = 0.6) -> DebateSession:
    """Executa a baseline Single LLM (1 chamada gera ambos os lados + 1 chamada do Juiz)."""
    start_time = time.perf_counter()
    llm_base = get_crewai_llm(model_name, temperature)
    llm_judge = get_crewai_llm(model_name, 0.2)

    solo_agent = Agent(
        role="Analista de Prós e Contras",
        goal="Apresentar de forma equilibrada os argumentos a favor e contra um tema.",
        backstory="Especialista em síntese argumentativa objetiva em português.",
        llm=llm_base,
        verbose=False,
    )

    solo_task = Task(
        description=(
            f'Tema: "{topic}"\n\n'
            "Gera numa única resposta os argumentos A FAVOR (Debater A) e CONTRA (Debater B), "
            "cada um com tese principal, 2 a 3 pontos de suporte concretos e conclusão.\n\n"
            "REGRAS DE FORMATO:\n"
            "- Responde EXCLUSIVAMENTE em JSON válido, sem texto antes ou depois.\n"
            "- Usa português.\n"
            f"Estrutura obrigatória:\n{SINGLE_LLM_JSON_TEMPLATE}"
        ),
        expected_output="Um objeto JSON válido compatível com SingleLLMOutput.",
        agent=solo_agent,
    )

    output: SingleLLMOutput = run_validated_task(solo_agent, solo_task, SingleLLMOutput, llm_base)
    arguments = [output.favor, output.contra]

    judge = create_judge(llm_judge)
    evaluation: Evaluation = run_validated_task(
        judge,
        create_judge_task(judge, topic, arguments, []),
        Evaluation,
        llm_judge,
    )

    semantic_analysis = SemanticAnalyzer().analyze(arguments)
    elapsed = round(time.perf_counter() - start_time, 2)

    config = DebateConfig(
        topic=topic,
        num_rounds=1,
        debater_a_model=model_name,
        debater_b_model=model_name,
        critic_model=model_name,
        judge_model=model_name,
        debater_temperature=temperature,
        analyst_temperature=0.2,
        enable_critic=False,
        enable_judge=True,
    )

    return DebateSession(
        config=config,
        arguments=arguments,
        critiques=[],
        evaluation=evaluation,
        semantic_analysis=semantic_analysis,
        metrics=DebateMetrics(duration_seconds=elapsed, llm_calls=2),
    )


def build_experiment_plan() -> list[dict]:
    """Define os 3 blocos experimentais (10 execuções no total)."""
    return [
        # --- BLOCO 1: Estudo de Profundidade (1 vs. 2 vs. 5 rondas) ---
        {
            "exp_id": "P1_depth_1r",
            "block": 1,
            "label": "Profundidade — 1 ronda",
            "mode": "multiagent",
            "config": DebateConfig(
                topic=TOPIC_JOBS,
                num_rounds=1,
                debater_a_model=MODEL_QWEN,
                debater_b_model=MODEL_QWEN,
                critic_model=MODEL_QWEN,
                judge_model=MODEL_QWEN,
                enable_critic=True,
                enable_judge=True,
            ),
        },
        {
            "exp_id": "P2_depth_2r",
            "block": 1,
            "label": "Profundidade — 2 rondas (também usado na Ablação C - Tema 1)",
            "mode": "multiagent",
            "config": DebateConfig(
                topic=TOPIC_JOBS,
                num_rounds=2,
                debater_a_model=MODEL_QWEN,
                debater_b_model=MODEL_QWEN,
                critic_model=MODEL_QWEN,
                judge_model=MODEL_QWEN,
                enable_critic=True,
                enable_judge=True,
            ),
        },
        {
            "exp_id": "P3_depth_5r",
            "block": 1,
            "label": "Profundidade — 5 rondas",
            "mode": "multiagent",
            "config": DebateConfig(
                topic=TOPIC_JOBS,
                num_rounds=5,
                debater_a_model=MODEL_QWEN,
                debater_b_model=MODEL_QWEN,
                critic_model=MODEL_QWEN,
                judge_model=MODEL_QWEN,
                enable_critic=True,
                enable_judge=True,
            ),
        },
        # --- BLOCO 2: Estudo de Ablação (Single vs. Sem Crítico vs. Completo) ---
        {
            "exp_id": "A1_single_jobs",
            "block": 2,
            "label": "Ablação A (Single LLM) — IA e Emprego",
            "mode": "single_llm",
            "topic": TOPIC_JOBS,
            "model": MODEL_QWEN,
        },
        {
            "exp_id": "A2_single_edu",
            "block": 2,
            "label": "Ablação A (Single LLM) — IA no Ensino Superior",
            "mode": "single_llm",
            "topic": TOPIC_EDU,
            "model": MODEL_QWEN,
        },
        {
            "exp_id": "B1_nocritic_jobs",
            "block": 2,
            "label": "Ablação B (Sem Crítico) — IA e Emprego",
            "mode": "multiagent",
            "config": DebateConfig(
                topic=TOPIC_JOBS,
                num_rounds=2,
                debater_a_model=MODEL_QWEN,
                debater_b_model=MODEL_QWEN,
                critic_model=MODEL_QWEN,
                judge_model=MODEL_QWEN,
                enable_critic=False,
                enable_judge=True,
            ),
        },
        {
            "exp_id": "B2_nocritic_edu",
            "block": 2,
            "label": "Ablação B (Sem Crítico) — IA no Ensino Superior",
            "mode": "multiagent",
            "config": DebateConfig(
                topic=TOPIC_EDU,
                num_rounds=2,
                debater_a_model=MODEL_QWEN,
                debater_b_model=MODEL_QWEN,
                critic_model=MODEL_QWEN,
                judge_model=MODEL_QWEN,
                enable_critic=False,
                enable_judge=True,
            ),
        },
        {
            "exp_id": "C2_full_edu",
            "block": 2,
            "label": "Ablação C (Completo) — IA no Ensino Superior",
            "mode": "multiagent",
            "config": DebateConfig(
                topic=TOPIC_EDU,
                num_rounds=2,
                debater_a_model=MODEL_QWEN,
                debater_b_model=MODEL_QWEN,
                critic_model=MODEL_QWEN,
                judge_model=MODEL_QWEN,
                enable_critic=True,
                enable_judge=True,
            ),
        },
        # --- BLOCO 3: Comparação entre Modelos (Qwen vs. Llama, inversão A/B) ---
        {
            "exp_id": "M1_qwen_vs_llama",
            "block": 3,
            "label": "Modelos — Qwen (Favor) vs. Llama (Contra)",
            "mode": "multiagent",
            "config": DebateConfig(
                topic=TOPIC_OPEN,
                num_rounds=2,
                debater_a_model=MODEL_QWEN,
                debater_b_model=MODEL_LLAMA,
                critic_model=MODEL_QWEN,
                judge_model=MODEL_QWEN,
                enable_critic=True,
                enable_judge=True,
            ),
        },
        {
            "exp_id": "M2_llama_vs_qwen",
            "block": 3,
            "label": "Modelos — Llama (Favor) vs. Qwen (Contra)",
            "mode": "multiagent",
            "config": DebateConfig(
                topic=TOPIC_OPEN,
                num_rounds=2,
                debater_a_model=MODEL_LLAMA,
                debater_b_model=MODEL_QWEN,
                critic_model=MODEL_QWEN,
                judge_model=MODEL_QWEN,
                enable_critic=True,
                enable_judge=True,
            ),
        },
    ]


def extract_row(exp_meta: dict, session: DebateSession) -> dict:
    ev = session.evaluation
    sem = session.semantic_analysis

    avg_a = ev.scores["Debater A"].average if ev and "Debater A" in ev.scores else None
    avg_b = ev.scores["Debater B"].average if ev and "Debater B" in ev.scores else None
    verdict = ev.verdict if ev else "N/A"
    confidence = ev.confidence if ev else "N/A"

    global_div = sem.global_diversity if sem else None
    rep_count = len(sem.repetitions) if sem else 0
    stats_a = sem.agent_stats.get("Debater A") if sem else None
    stats_b = sem.agent_stats.get("Debater B") if sem else None

    return {
        "exp_id": exp_meta["exp_id"],
        "block": exp_meta["block"],
        "label": exp_meta["label"],
        "mode": exp_meta["mode"],
        "topic": session.config.topic,
        "rounds": 0 if exp_meta["mode"] == "single_llm" else session.config.num_rounds,
        "model_a": session.config.debater_a_model,
        "model_b": session.config.debater_b_model,
        "critic": session.config.enable_critic,
        "score_a": avg_a,
        "score_b": avg_b,
        "verdict": verdict,
        "confidence": confidence,
        "global_diversity": global_div,
        "div_a": stats_a.diversity_score if stats_a else None,
        "div_b": stats_b.diversity_score if stats_b else None,
        "sim_consec_a": stats_a.avg_consecutive_similarity if stats_a else None,
        "sim_consec_b": stats_b.avg_consecutive_similarity if stats_b else None,
        "align_a": stats_a.avg_opponent_alignment if stats_a else None,
        "align_b": stats_b.avg_opponent_alignment if stats_b else None,
        "repetitions": rep_count,
        "critiques": len(session.critiques),
        "llm_calls": session.metrics.llm_calls,
        "duration_s": session.metrics.duration_seconds,
    }


def save_summaries(plan: list[dict]) -> None:
    """Reconstrói summary.csv e summary.md a partir de todos os JSONs já concluídos."""
    rows: list[dict] = []
    for exp in plan:
        json_path = EXPERIMENTS_DIR / f"{exp['exp_id']}.json"
        if not json_path.exists():
            continue
        data = json.loads(json_path.read_text(encoding="utf-8"))
        session = DebateSession.model_validate(data)
        rows.append(extract_row(exp, session))

    if not rows:
        return

    # 1. Guardar CSV
    fieldnames = list(rows[0].keys())
    with SUMMARY_CSV.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)

    # 2. Guardar Markdown (pronto para o relatório)
    md_lines = [
        "# Resumo Experimental — AI Debate Arena\n",
        "| ID | Bloco | Descrição | Rondas | A vs B | Nota A | Nota B | Veredicto | Div. Global | Repetições | Chamadas | Tempo (s) |",
        "| :--- | :---: | :--- | :---: | :--- | :---: | :---: | :--- | :---: | :---: | :---: | :---: |",
    ]
    for r in rows:
        models_str = f"`{r['model_a']}` vs `{r['model_b']}`"
        md_lines.append(
            f"| `{r['exp_id']}` | {r['block']} | {r['label']} | {r['rounds']} | "
            f"{models_str} | {r['score_a']} | {r['score_b']} | {r['verdict']} | "
            f"{r['global_diversity']} | {r['repetitions']} | {r['llm_calls']} | {r['duration_s']} |"
        )

    SUMMARY_MD.write_text("\n".join(md_lines) + "\n", encoding="utf-8")


def verify_ollama(required_models: set[str]) -> None:
    try:
        available = set(list_available_models())
    except OllamaConnectionError as exc:
        print(f"[ERRO] Não foi possível ligar ao Ollama: {exc}")
        sys.exit(1)

    missing = [m for m in required_models if m not in available]
    if missing:
        print("[ERRO] Modelos em falta no Ollama:", ", ".join(missing))
        for m in missing:
            print(f"       Corre: ollama pull {m}")
        sys.exit(1)


def main() -> None:
    parser = argparse.ArgumentParser(description="Executa os experimentos automáticos do AI Debate Arena.")
    parser.add_argument(
        "--block",
        type=int,
        choices=[1, 2, 3],
        default=None,
        help="Correr apenas um bloco específico (1=Profundidade, 2=Ablação, 3=Modelos).",
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="Re-executar mesmo que o ficheiro JSON já exista em data/experiments/.",
    )
    args = parser.parse_args()

    EXPERIMENTS_DIR.mkdir(parents=True, exist_ok=True)
    full_plan = build_experiment_plan()
    selected = [e for e in full_plan if args.block is None or e["block"] == args.block]

    required_models = {MODEL_QWEN}
    if any(e["block"] == 3 for e in selected):
        required_models.add(MODEL_LLAMA)
    verify_ollama(required_models)

    service = DebateService()
    total = len(selected)
    print(f"=== A iniciar {total} execução(ões) | Pasta: {EXPERIMENTS_DIR} ===\n")

    for idx, exp in enumerate(selected, start=1):
        exp_id = exp["exp_id"]
        out_path = EXPERIMENTS_DIR / f"{exp_id}.json"

        if out_path.exists() and not args.force:
            print(f"[{idx}/{total}] {exp_id} — já existe, a saltar (usa --force para repetir).")
            continue

        print(f"[{idx}/{total}] A executar {exp_id}: {exp['label']}...")
        try:
            if exp["mode"] == "single_llm":
                session = run_single_llm_baseline(exp["topic"], exp["model"])
            else:
                session = service.run_debate(config=exp["config"], save_to_disk=False)

            out_path.write_text(session.model_dump_json(indent=2), encoding="utf-8")
            save_summaries(full_plan)

            row = extract_row(exp, session)
            print(
                f"    ✔ Concluído em {row['duration_s']}s | "
                f"A: {row['score_a']} vs B: {row['score_b']} ({row['verdict']}) | "
                f"Div: {row['global_diversity']} | Reps: {row['repetitions']}\n"
            )
        except Exception as exc:
            print(f"    ✘ Falhou {exp_id}: {exc}\n")

    save_summaries(full_plan)
    print(f"=== Concluído! Resumos guardados em:\n  - {SUMMARY_CSV}\n  - {SUMMARY_MD} ===")


if __name__ == "__main__":
    main()