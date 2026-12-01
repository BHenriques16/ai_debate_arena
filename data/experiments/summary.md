# Resumo Experimental — AI Debate Arena

| ID | Bloco | Descrição | Rondas | A vs B | Nota A | Nota B | Veredicto | Div. Global | Repetições | Chamadas | Tempo (s) |
| :--- | :---: | :--- | :---: | :--- | :---: | :---: | :--- | :---: | :---: | :---: | :---: |
| `P1_depth_1r` | 1 | Profundidade — 1 ronda | 1 | `qwen2.5:7b` vs `qwen2.5:7b` | 3.6 | 4.0 | Debater B | 0.0534 | 2 | 6 | 211.75 |
| `P2_depth_2r` | 1 | Profundidade — 2 rondas (também usado na Ablação C - Tema 1) | 2 | `qwen2.5:7b` vs `qwen2.5:7b` | 3.6 | 4.0 | Debater B | 0.0348 | 4 | 9 | 225.74 |
| `P3_depth_5r` | 1 | Profundidade — 5 rondas | 5 | `qwen2.5:7b` vs `qwen2.5:7b` | 3.4 | 3.0 | Debater A | 0.0368 | 10 | 18 | 448.71 |
| `A1_single_jobs` | 2 | Ablação A (Single LLM) — IA e Emprego | 0 | `qwen2.5:7b` vs `qwen2.5:7b` | 3.8 | 4.0 | Debater B | 0.0779 | 0 | 2 | 40.62 |
| `A2_single_edu` | 2 | Ablação A (Single LLM) — IA no Ensino Superior | 0 | `qwen2.5:7b` vs `qwen2.5:7b` | 4.0 | 3.6 | Debater A | 0.0584 | 0 | 2 | 50.71 |
| `B1_nocritic_jobs` | 2 | Ablação B (Sem Crítico) — IA e Emprego | 2 | `qwen2.5:7b` vs `qwen2.5:7b` | 4.0 | 4.0 | Empate técnico | 0.0539 | 4 | 7 | 194.19 |
| `B2_nocritic_edu` | 2 | Ablação B (Sem Crítico) — IA no Ensino Superior | 2 | `qwen2.5:7b` vs `qwen2.5:7b` | 4.0 | 4.0 | Empate técnico | 0.0558 | 4 | 7 | 176.38 |
| `C2_full_edu` | 2 | Ablação C (Completo) — IA no Ensino Superior | 2 | `qwen2.5:7b` vs `qwen2.5:7b` | 3.6 | 4.0 | Debater B | 0.0502 | 4 | 9 | 233.73 |
| `M1_qwen_vs_llama` | 3 | Modelos — Qwen (Favor) vs. Llama (Contra) | 2 | `qwen2.5:7b` vs `llama3.1:8b` | 3.6 | 4.0 | Debater B | 0.0532 | 4 | 9 | 344.64 |
| `M2_llama_vs_qwen` | 3 | Modelos — Llama (Favor) vs. Qwen (Contra) | 2 | `llama3.1:8b` vs `qwen2.5:7b` | 3.6 | 4.0 | Debater B | 0.0452 | 4 | 9 | 298.0 |
