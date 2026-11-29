import streamlit as st
from app.models.schemas import Argument, CritiqueReport, DebateConfig, Evaluation
from app.services.debate_service import DebateService
from app.services.llm_service import OllamaConnectionError, list_available_models
from app.ui.views_results import render_argument_card, render_critique_card, render_session_results
from config.settings import settings

DEMO_TOPICS = [
    "A inteligência artificial vai eliminar mais empregos do que aqueles que cria.",
    "Os modelos de IA open-source representam um risco maior do que os modelos proprietários.",
    "O uso de IA generativa no ensino superior prejudica o desenvolvimento do pensamento crítico.",
]


def _get_models_safe() -> list[str]:
    try:
        models = list_available_models()
        return models if models else [settings.default_model]
    except OllamaConnectionError:
        return [settings.default_model]


def render_new_debate_page() -> None:
    st.markdown(
        '<div class="hero-box">'
        '<div class="hero-title">AI Debate Arena</div>'
        '<div class="hero-subtitle">'
        "Sistema multiagente com LLMs locais para debates estruturados, auditoria argumentativa e avaliação fundamentada."
        "</div>"
        "</div>",
        unsafe_allow_html=True,
    )

    with st.expander("Metodologia e Escala de Avaliação (1–5)", expanded=False):
        m1, m2 = st.columns(2)
        with m1:
            st.markdown(
                "**Critérios avaliados pelo Juiz:**\n"
                "- **Clareza:** Estrutura e facilidade de compreensão da tese.\n"
                "- **Coerência Lógica:** Consistência interna e ausência de contradições.\n"
                "- **Relevância:** Foco no tema e progressão sem repetições.\n"
                "- **Resposta ao Adversário:** Refutação direta dos pontos opostos.\n"
                "- **Fundamentação:** Qualidade do suporte e exemplos apresentados."
            )
        with m2:
            st.markdown(
                "**Escala qualitativa (1–5):**\n"
                "- **1 — Muito Fraco:** Incoerente, fora do tema ou contraditório.\n"
                "- **2 — Insuficiente:** Argumentos vagos, falácias graves ou evasivo.\n"
                "- **3 — Adequado:** Claro, mas com repetições ou falta de evidência.\n"
                "- **4 — Bom:** Sólido, coerente e com resposta direta ao adversário.\n"
                "- **5 — Excelente:** Rigor exemplar, progressivo e bem fundamentado."
            )

    if "topic_input" not in st.session_state:
        st.session_state["topic_input"] = DEMO_TOPICS[0]

    # Botões rápidos para demonstração
    st.caption("Temas rápidos de demonstração:")
    q_cols = st.columns(len(DEMO_TOPICS))
    short_labels = ["IA e Emprego", "IA Open-Source vs. Fechada", "IA no Ensino Superior"]
    for idx, (col, label) in enumerate(zip(q_cols, short_labels)):
        with col:
            if st.button(label, use_container_width=True, key=f"preset_{idx}"):
                st.session_state["topic_input"] = DEMO_TOPICS[idx]

    available_models = _get_models_safe()
    default_idx = (
        available_models.index(settings.default_model)
        if settings.default_model in available_models
        else 0
    )

    with st.form("debate_setup_form"):
        topic = st.text_area(
            "Tema ou afirmação para debate",
            key="topic_input",
            height=80,
        )

        col1, col2, col3 = st.columns([2, 1, 1])
        with col1:
            num_rounds = st.slider(
                "Número de rondas de réplica",
                min_value=1,
                max_value=settings.max_rounds,
                value=settings.default_rounds,
            )
        with col2:
            st.write("")
            enable_critic = st.checkbox("Analista Crítico", value=True)
        with col3:
            st.write("")
            enable_judge = st.checkbox("Juiz Avaliador", value=True)

        with st.expander("Configuração avançada de modelos (Ollama)", expanded=False):
            m_col1, m_col2 = st.columns(2)
            with m_col1:
                debater_a_model = st.selectbox("Debater A", available_models, index=default_idx)
                critic_model = st.selectbox("Analista Crítico", available_models, index=default_idx)
            with m_col2:
                debater_b_model = st.selectbox("Debater B", available_models, index=default_idx)
                judge_model = st.selectbox("Juiz", available_models, index=default_idx)

        submitted = st.form_submit_button("Iniciar Debate", type="primary", use_container_width=True)

    if submitted:
        if len(topic.strip()) < 5:
            st.error("Introduz um tema com pelo menos 5 caracteres.")
            return

        config = DebateConfig(
            topic=topic.strip(),
            num_rounds=num_rounds,
            debater_a_model=debater_a_model,
            debater_b_model=debater_b_model,
            critic_model=critic_model,
            judge_model=judge_model,
            debater_temperature=settings.debater_temperature,
            analyst_temperature=settings.analyst_temperature,
            enable_critic=enable_critic,
            enable_judge=enable_judge,
        )

        status_placeholder = st.container()
        live_container = st.container()
        service = DebateService()

        with status_placeholder:
            with st.status("A executar debate multiagente...", expanded=True) as status_box:
                def on_event(step_msg: str, payload: object) -> None:
                    status_box.write(f"✔ {step_msg}")
                    with live_container:
                        if isinstance(payload, Argument):
                            render_argument_card(payload)
                        elif isinstance(payload, CritiqueReport):
                            st.markdown(f"**Auditoria da Ronda {payload.round}:**")
                            for c in payload.critiques:
                                render_critique_card(c)
                        elif isinstance(payload, Evaluation):
                            st.success("Avaliação final do Juiz concluída.")

                try:
                    session = service.run_debate(config=config, on_event=on_event, save_to_disk=True)
                    status_box.update(label="Debate concluído e guardado!", state="complete", expanded=False)
                    st.session_state["last_session"] = session
                except Exception as exc:
                    status_box.update(label="Erro durante a execução do debate", state="error")
                    st.error(f"Ocorreu um erro: {exc}")
                    return

        st.divider()
        render_session_results(st.session_state["last_session"])

    elif "last_session" in st.session_state:
        st.divider()
        render_session_results(st.session_state["last_session"])