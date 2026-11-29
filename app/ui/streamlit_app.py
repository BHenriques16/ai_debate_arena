import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))

import streamlit as st
from app.services.history_service import HistoryService
from app.services.llm_service import check_ollama_health
from app.ui.styles import inject_custom_css
from app.ui.views_debate import render_new_debate_page
from app.ui.views_results import render_session_results

st.set_page_config(
    page_title="AI Debate Arena",
    page_icon="⚖️",
    layout="wide",
)


def render_history_page() -> None:
    st.markdown(
        """
        <div class="hero-box">
            <div class="hero-title">Histórico de Debates</div>
            <div class="hero-subtitle">
                Consulta debates anteriores, críticas argumentativas e relatórios de avaliação guardados localmente.
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    history = HistoryService()
    sessions = history.list_sessions()

    if not sessions:
        st.info("Ainda não existem debates guardados em `data/debates/`.")
        return

    labels = {
        s.id: f"[{s.created_at.strftime('%Y-%m-%d %H:%M')}] {s.config.topic[:75]} ({s.id})"
        for s in sessions
    }
    selected_id = st.selectbox(
        "Seleciona um debate anterior",
        options=list(labels.keys()),
        format_func=lambda sid: labels[sid],
    )

    selected_session = next(s for s in sessions if s.id == selected_id)
    st.divider()
    render_session_results(selected_session)


def main() -> None:
    inject_custom_css()
    history = HistoryService()
    total_saved = len(history.list_sessions())

    with st.sidebar:
        st.markdown("### ⚖️ AI Debate Arena")
        st.caption("Mestrado em Engenharia Informática · CLN")

        if check_ollama_health():
            st.markdown(
                '<div class="status-pill status-ok">● Ollama ligado</div>',
                unsafe_allow_html=True,
            )
        else:
            st.markdown(
                '<div class="status-pill status-err">● Ollama inacessível</div>',
                unsafe_allow_html=True,
            )

        page = st.radio(
            "Navegação",
            options=["Novo Debate", "Histórico de Debates"],
            label_visibility="collapsed",
        )

        st.divider()
        st.caption(f"Debates guardados: **{total_saved}**")

    if page == "Novo Debate":
        render_new_debate_page()
    else:
        render_history_page()


if __name__ == "__main__":
    main()