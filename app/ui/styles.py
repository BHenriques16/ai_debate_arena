import streamlit as st


def inject_custom_css() -> None:
    st.markdown(
        """
        <style>
        /* Limpeza de elementos padrão do Streamlit */
        #MainMenu {visibility: hidden;}
        footer {visibility: hidden;}
        [data-testid="stToolbar"] {visibility: hidden;}
        header[data-testid="stHeader"] {
            background: transparent;
        }

        /* Espaçamento geral */
        .block-container {
            padding-top: 3.5rem;
            padding-bottom: 3rem;
            max-width: 1200px;
        }

        /* Cabeçalho Hero */
        .hero-box {
            background: linear-gradient(135deg, #111827 0%, #1e293b 60%, #0f172a 100%);
            border: 1px solid #334155;
            border-radius: 14px;
            padding: 1.6rem 2rem;
            margin-bottom: 1.5rem;
        }
        .hero-title {
            font-size: 2rem;
            font-weight: 700;
            color: #f8fafc;
            margin: 0;
            letter-spacing: -0.02em;
        }
        .hero-subtitle {
            font-size: 0.98rem;
            color: #94a3b8;
            margin-top: 0.4rem;
            margin-bottom: 0;
        }

        /* Cartões dos Debatedores */
        .arena-card {
            background-color: #111827;
            border: 1px solid #1f2937;
            border-radius: 12px;
            padding: 1.25rem 1.4rem;
            margin-bottom: 1rem;
        }
        .card-favor {
            border-left: 4px solid #10b981;
        }
        .card-contra {
            border-left: 4px solid #f43f5e;
        }
        .card-critic {
            border-left: 4px solid #f59e0b;
            background-color: #17140d;
        }

        /* Cabeçalho e Badges */
        .card-header {
            display: flex;
            align-items: center;
            justify-content: space-between;
            margin-bottom: 0.8rem;
            flex-wrap: wrap;
            gap: 0.5rem;
        }
        .agent-name {
            font-weight: 700;
            font-size: 1.05rem;
            color: #f8fafc;
        }
        .badge {
            display: inline-block;
            padding: 0.18rem 0.6rem;
            border-radius: 999px;
            font-size: 0.72rem;
            font-weight: 600;
            letter-spacing: 0.04em;
            text-transform: uppercase;
        }
        .badge-favor { background: rgba(16, 185, 129, 0.15); color: #34d399; border: 1px solid rgba(16, 185, 129, 0.35); }
        .badge-contra { background: rgba(244, 63, 94, 0.15); color: #fb7185; border: 1px solid rgba(244, 63, 94, 0.35); }
        .badge-round { background: rgba(148, 163, 184, 0.12); color: #cbd5e1; border: 1px solid rgba(148, 163, 184, 0.25); }
        .badge-high { background: rgba(239, 68, 68, 0.18); color: #f87171; border: 1px solid rgba(239, 68, 68, 0.35); }
        .badge-medium { background: rgba(245, 158, 11, 0.18); color: #fbbf24; border: 1px solid rgba(245, 158, 11, 0.35); }
        .badge-low { background: rgba(59, 130, 246, 0.18); color: #60a5fa; border: 1px solid rgba(59, 130, 246, 0.35); }

        /* Texto interno dos cartões */
        .thesis-text {
            font-size: 0.98rem;
            color: #e2e8f0;
            font-weight: 500;
            margin-bottom: 0.75rem;
            line-height: 1.5;
        }
        .points-list {
            margin: 0.4rem 0 0.8rem 1.2rem;
            padding: 0;
            color: #cbd5e1;
            font-size: 0.9rem;
            line-height: 1.55;
        }
        .points-list li {
            margin-bottom: 0.35rem;
        }
        .rebuttal-box {
            background: rgba(59, 130, 246, 0.08);
            border-left: 3px solid #3b82f6;
            border-radius: 6px;
            padding: 0.65rem 0.85rem;
            margin: 0.75rem 0;
            font-size: 0.88rem;
            color: #dbeafe;
            line-height: 1.45;
        }
        .quote-box {
            background: rgba(245, 158, 11, 0.08);
            border-left: 3px solid #f59e0b;
            border-radius: 6px;
            padding: 0.6rem 0.85rem;
            margin: 0.5rem 0 0.7rem 0;
            font-style: italic;
            font-size: 0.88rem;
            color: #fef3c7;
        }
        .conclusion-text {
            font-size: 0.85rem;
            color: #94a3b8;
            border-top: 1px solid #1f2937;
            padding-top: 0.6rem;
            margin-top: 0.6rem;
        }

        /* Painel do Veredicto */
        .verdict-card {
            background: linear-gradient(135deg, rgba(79, 70, 229, 0.16), rgba(16, 185, 129, 0.1));
            border: 1px solid rgba(99, 102, 241, 0.4);
            border-radius: 12px;
            padding: 1.4rem 1.6rem;
            margin: 1rem 0 1.4rem 0;
        }
        .verdict-label {
            font-size: 0.75rem;
            text-transform: uppercase;
            letter-spacing: 0.08em;
            color: #a5b4fc;
            font-weight: 700;
            margin-bottom: 0.3rem;
        }
        .verdict-title {
            font-size: 1.35rem;
            font-weight: 700;
            color: #f8fafc;
            margin-bottom: 0.6rem;
        }
        .verdict-body {
            font-size: 0.94rem;
            color: #e2e8f0;
            line-height: 1.55;
            margin-bottom: 0.6rem;
        }

        /* Barras de pontuação */
        .score-row {
            margin-bottom: 0.85rem;
        }
        .score-label {
            display: flex;
            justify-content: space-between;
            font-size: 0.88rem;
            color: #cbd5e1;
            margin-bottom: 0.25rem;
        }
        .bar-track {
            background: #1e293b;
            border-radius: 6px;
            height: 9px;
            overflow: hidden;
            margin-bottom: 4px;
        }
        .bar-a { background: #10b981; height: 100%; border-radius: 6px; }
        .bar-b { background: #f43f5e; height: 100%; border-radius: 6px; }

        /* Estado na barra lateral */
        .status-pill {
            display: inline-flex;
            align-items: center;
            gap: 0.45rem;
            padding: 0.4rem 0.75rem;
            border-radius: 8px;
            font-size: 0.85rem;
            font-weight: 600;
            width: 100%;
            margin-bottom: 1rem;
        }
        .status-ok { background: rgba(16, 185, 129, 0.14); color: #34d399; border: 1px solid rgba(16, 185, 129, 0.3); }
        .status-err { background: rgba(239, 68, 68, 0.14); color: #f87171; border: 1px solid rgba(239, 68, 68, 0.3); }
        </style>
        """,
        unsafe_allow_html=True,
    )