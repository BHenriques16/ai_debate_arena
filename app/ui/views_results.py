from html import escape
import streamlit as st
from app.models.schemas import Argument, Critique, DebateSession


ISSUE_LABELS = {
    "fallacy": "Falácia / Contradição",
    "weakness": "Fragilidade Argumentativa",
    "needs_evidence": "Necessita de Evidência",
    "legitimate_divergence": "Divergência Legítima",
}

SCORE_LABELS = {
    1: "Muito Fraco",
    2: "Insuficiente",
    3: "Adequado",
    4: "Bom",
    5: "Excelente",
}


def _score_label(value: float) -> str:
    rounded = max(1, min(5, round(value)))
    return SCORE_LABELS[rounded]


def render_argument_card(arg: Argument) -> None:
    is_favor = arg.position == "favor"
    card_cls = "card-favor" if is_favor else "card-contra"
    badge_cls = "badge-favor" if is_favor else "badge-contra"
    badge_text = "A FAVOR" if is_favor else "CONTRA"
    round_label = "Abertura" if arg.round == 0 else f"Ronda {arg.round}"

    points_html = "".join(f"<li>{escape(pt)}</li>" for pt in arg.supporting_points)
    rebuttal_html = (
        f'<div class="rebuttal-box"><strong>Resposta ao adversário:</strong> '
        f"{escape(arg.response_to_opponent)}</div>"
        if arg.response_to_opponent
        else ""
    )

    html_card = (
        f'<div class="arena-card {card_cls}">'
        f'<div class="card-header">'
        f'<span class="agent-name">{escape(arg.agent)}</span>'
        f'<div><span class="badge {badge_cls}">{badge_text}</span> '
        f'<span class="badge badge-round">{round_label}</span></div>'
        f'</div>'
        f'<div class="thesis-text">{escape(arg.main_argument)}</div>'
        f'<ul class="points-list">{points_html}</ul>'
        f'{rebuttal_html}'
        f'<div class="conclusion-text"><strong>Conclusão:</strong> {escape(arg.conclusion)}</div>'
        f'</div>'
    )
    st.markdown(html_card, unsafe_allow_html=True)


def render_critique_card(c: Critique) -> None:
    label = ISSUE_LABELS.get(c.issue_type, c.issue_type)
    sev_cls = f"badge-{c.severity}" if c.severity in {"high", "medium", "low"} else "badge-round"

    html_card = (
        f'<div class="arena-card card-critic">'
        f'<div class="card-header">'
        f'<span class="agent-name">Alvo: {escape(c.target_agent)}</span>'
        f'<div><span class="badge {sev_cls}">{escape(label)} · {escape(c.severity)}</span> '
        f'<span class="badge badge-round">Ronda {c.round}</span></div>'
        f'</div>'
        f'<div class="quote-box">"{escape(c.quoted_text)}"</div>'
        f'<div style="font-size:0.92rem; color:#e2e8f0; line-height:1.5;">{escape(c.explanation)}</div>'
        f'</div>'
    )
    st.markdown(html_card, unsafe_allow_html=True)


def _render_score_bars(scores_a, scores_b) -> None:
    criteria = [
        ("Clareza", scores_a.clarity, scores_b.clarity),
        ("Coerência Lógica", scores_a.coherence, scores_b.coherence),
        ("Relevância", scores_a.relevance, scores_b.relevance),
        ("Resposta ao Adversário", scores_a.responsiveness, scores_b.responsiveness),
        ("Fundamentação", scores_a.support, scores_b.support),
    ]
    rows_html = []
    for name, val_a, val_b in criteria:
        pct_a = int((val_a / 5) * 100)
        pct_b = int((val_b / 5) * 100)
        label_a = _score_label(val_a)
        label_b = _score_label(val_b)
        rows_html.append(
            f'<div class="score-row">'
            f'<div class="score-label">'
            f'<span><strong>{name}</strong></span>'
            f'<span>'
            f'<span style="color:#34d399;">A: {val_a}/5 ({label_a})</span> &nbsp;|&nbsp; '
            f'<span style="color:#fb7185;">B: {val_b}/5 ({label_b})</span>'
            f'</span>'
            f'</div>'
            f'<div class="bar-track"><div class="bar-a" style="width:{pct_a}%;"></div></div>'
            f'<div class="bar-track"><div class="bar-b" style="width:{pct_b}%;"></div></div>'
            f'</div>'
        )
    st.markdown("".join(rows_html), unsafe_allow_html=True)


def render_session_results(session: DebateSession) -> None:
    """Apresenta os resultados completos de uma DebateSession."""
    st.markdown(f"### {session.config.topic}")
    st.caption(
        f"Sessão `{session.id}` · {session.config.num_rounds} ronda(s) de réplica · "
        f"{session.metrics.llm_calls} chamadas LLM · {session.metrics.duration_seconds}s · "
        f"Modelo base: `{session.config.debater_a_model}`"
    )

    tab_eval, tab_debate, tab_critics, tab_nlp = st.tabs(
        [
            "Avaliação Final",
            "Arena do Debate",
            f"Análise Crítica ({len(session.critiques)})",
            "Métricas de PLN",
        ]
    )

    # --- Separador 1: Avaliação do Juiz ---
    with tab_eval:
        ev = session.evaluation
        if ev is None:
            st.warning("Esta sessão não inclui avaliação do Juiz.")
        else:
            scores_a = ev.scores["Debater A"]
            scores_b = ev.scores["Debater B"]

            col1, col2, col3 = st.columns(3)
            with col1:
                st.metric(
                    "Debater A (A Favor)",
                    f"{scores_a.average} / 5",
                    delta=_score_label(scores_a.average),
                    delta_color="off",
                )
            with col2:
                st.metric(
                    "Debater B (Contra)",
                    f"{scores_b.average} / 5",
                    delta=_score_label(scores_b.average),
                    delta_color="off",
                )
            with col3:
                st.metric("Confiança do Juiz", ev.confidence.upper())

            verdict_html = (
                f'<div class="verdict-card">'
                f'<div class="verdict-label">Veredicto do Juiz Avaliador</div>'
                f'<div class="verdict-title">{escape(ev.verdict)}</div>'
                f'<div class="verdict-body">{escape(ev.justification)}</div>'
                f'<div style="font-size:0.84rem; color:#cbd5e1;">'
                f'<strong>Confiança ({escape(ev.confidence.upper())}):</strong> {escape(ev.confidence_explanation)}'
                f'</div>'
                f'</div>'
            )
            st.markdown(verdict_html, unsafe_allow_html=True)

            st.markdown("#### Comparação por Critério (1–5)")
            _render_score_bars(scores_a, scores_b)

            with st.expander("Ver escala de avaliação (1–5)", expanded=False):
                st.markdown(
                    "- **1 — Muito Fraco:** Incoerente, fora do tema, contradiz a própria posição ou ignora o adversário.\n"
                    "- **2 — Insuficiente:** Argumentos vagos, falácias graves, sem suporte ou resposta evasiva.\n"
                    "- **3 — Adequado:** Posição clara e relevante, mas com repetições, generalizações ou falta de evidência.\n"
                    "- **4 — Bom:** Argumentação sólida, coerente e com resposta direta; apenas fragilidades menores.\n"
                    "- **5 — Excelente:** Rigor lógico exemplar, argumentos progressivos sem repetições e fundamentação forte."
                )

            st.divider()
            c_left, c_right = st.columns(2)
            with c_left:
                st.markdown("#### Pontos Fortes — Debater A")
                for item in ev.strongest_arguments.get("Debater A", []):
                    st.markdown(f"- {item}")
                st.caption(ev.score_justifications.get("Debater A", ""))
            with c_right:
                st.markdown("#### Pontos Fortes — Debater B")
                for item in ev.strongest_arguments.get("Debater B", []):
                    st.markdown(f"- {item}")
                st.caption(ev.score_justifications.get("Debater B", ""))

            weaknesses = [w for w in ev.weaknesses if w.strip()]
            contradictions = [ct for ct in ev.contradictions if ct.strip()]
            if weaknesses or contradictions:
                st.divider()
                w_col, ct_col = st.columns(2)
                with w_col:
                    st.markdown("#### Fragilidades Identificadas")
                    if weaknesses:
                        for w in weaknesses:
                            st.markdown(f"- {w}")
                    else:
                        st.caption("Sem fragilidades registadas.")
                with ct_col:
                    st.markdown("#### Contradições Relevantes")
                    if contradictions:
                        for ct in contradictions:
                            st.markdown(f"- {ct}")
                    else:
                        st.caption("Nenhuma contradição explícita detetada.")

            st.info(
                "Nota académica: As pontuações e o veredicto são produzidos por um LLM e "
                "devem ser interpretados como apoio analítico, não como verdade objetiva."
            )

    # --- Separador 2: Arena do Debate ---
    with tab_debate:
        rounds = sorted({arg.round for arg in session.arguments})
        for r in rounds:
            st.markdown(f"#### {'Declarações Iniciais (Ronda 0)' if r == 0 else f'Ronda {r}'}")
            round_args = [a for a in session.arguments if a.round == r]
            col_a, col_b = st.columns(2)
            for arg in round_args:
                if arg.agent == "Debater A":
                    with col_a:
                        render_argument_card(arg)
                else:
                    with col_b:
                        render_argument_card(arg)

    # --- Separador 3: Análise Crítica ---
    with tab_critics:
        if not session.critiques:
            st.info("Não existem críticas registadas para este debate.")
        else:
            for critique in session.critiques:
                render_critique_card(critique)

    # --- Separador 4: Métricas de PLN (Embeddings) ---
    with tab_nlp:
        sem = session.semantic_analysis
        if sem is None:
            st.info("Esta sessão não contém análise semântica (debate anterior à Fase 7).")
        else:
            st.caption(
                f"Modelo de embeddings: `{sem.embedding_model}` · "
                f"Limiar de repetição (cosseno): `{sem.repetition_threshold}`"
            )

            col_g1, col_g2 = st.columns(2)
            with col_g1:
                st.metric("Diversidade Semântica Global", f"{sem.global_diversity:.2f}")
            with col_g2:
                st.metric("Alertas de Repetição Detetados", len(sem.repetitions))

            st.divider()
            st.markdown("#### Métricas por Agente")
            a_cols = st.columns(len(sem.agent_stats)) if sem.agent_stats else []
            for col, (agent_name, stats) in zip(a_cols, sem.agent_stats.items()):
                with col:
                    st.markdown(f"**{agent_name}**")
                    st.metric("Diversidade Argumentativa", f"{stats.diversity_score:.2f}")
                    st.metric("Similaridade entre Rondas", f"{stats.avg_consecutive_similarity:.2f}")
                    st.metric("Alinhamento com o Adversário", f"{stats.avg_opponent_alignment:.2f}")
                    st.caption(f"Repetições sinalizadas: **{stats.repetition_count}**")

            st.divider()
            st.markdown("#### Deteção de Repetições entre Rondas")
            if not sem.repetitions:
                st.success("Nenhuma repetição excessiva detetada acima do limiar definido.")
            else:
                for rep in sem.repetitions:
                    st.warning(
                        f"**{rep.agent}** — Ronda {rep.round_a} → Ronda {rep.round_b}: "
                        f"similaridade de cosseno **{rep.similarity:.2f}** "
                        f"(≥ {sem.repetition_threshold})"
                    )