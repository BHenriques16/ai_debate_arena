# AI Debate Arena

Sistema multiagente baseado em **LLMs locais** para a condução de debates estruturados, auditoria argumentativa, avaliação fundamentada (*LLM-as-a-Judge*) e análise semântica objetiva de Processamento de Linguagem Natural (PLN).

Desenvolvido no âmbito da unidade curricular de **Computação e Linguagem Natural (CLN)**.

---

## Principais Funcionalidades

* **Arquitetura Multiagente (CrewAI + Ollama):** Orquestração de 4 agentes especializados com papéis distintos e controlo rigoroso de posição.
* **Saídas Estruturadas com Validação (Pydantic):** Todas as intervenções, críticas e avaliações são validadas em JSON estrito com mecanismo de recuperação automática.
* **Análise Semântica de PLN (Embeddings):** Cálculo determinístico de diversidade argumentativa, deteção de repetições entre rondas e alinhamento semântico com o adversário usando *embeddings* multilingues locais.
* **Interface Interativa (Streamlit):** Visualização em tempo real do debate, cartões estilizados por posição, barras comparativas de pontuação (1–5 com *labels* qualitativas), histórico persistido em JSON e separador dedicado a métricas de PLN.
* **Suite de Avaliação Experimental Automatizada:** Script dedicado para estudos de profundidade (1, 2 e 5 rondas), ablação da arquitetura (*Single LLM* vs. Sem Crítico vs. Completo) e comparação entre modelos (`qwen2.5:7b` vs. `llama3.1:8b`).

---

## Arquitetura do Sistema

O fluxo de cada debate segue uma sequência controlada por rondas:

1. **Debater A (A Favor):** Defende que a afirmação do tema é verdadeira.
2. **Debater B (Contra):** Defende que a afirmação do tema é falsa.
3. **Analista Crítico *(opcional)*:** Audita imparcialmente ambos os debatedores no final de cada ronda de réplica, classificando fragilidades em `fallacy`, `weakness`, `needs_evidence` ou `legitimate_divergence`.
4. **Juiz Avaliador *(opcional)*:** Avalia o histórico completo e o relatório do Analista Crítico, atribuindo pontuações (1–5) e declarando um veredicto fundamentado sobre quem debateu melhor.
5. **Analisador Semântico (PLN):** Vetoriza todas as intervenções e calcula métricas objetivas de similaridade de cosseno.

### Escala de Avaliação do Juiz (1–5)

Cada debatedor é avaliado em 5 critérios (**Clareza**, **Coerência Lógica**, **Relevância**, **Resposta ao Adversário** e **Fundamentação**) segundo a rubrica:

| Nota | Label | Descrição |
| :---: | :--- | :--- |
| **1** | Muito Fraco | Incoerente, fora do tema, contradiz a própria posição ou ignora o adversário. |
| **2** | Insuficiente | Argumentos vagos, falácias graves, sem suporte ou resposta evasiva. |
| **3** | Adequado | Posição clara e relevante, mas com repetições, generalizações ou falta de evidência. |
| **4** | Bom | Argumentação sólida, coerente e com resposta direta; apenas fragilidades menores. |
| **5** | Excelente | Rigor lógico exemplar, argumentos progressivos sem repetições e fundamentação forte. |

---

## Métricas Semânticas de PLN

Para complementar a avaliação subjetiva do *LLM-as-a-Judge*, o módulo `app/nlp/semantic_analyzer.py` utiliza o modelo local `sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2` para calcular:

* **Diversidade Semântica Global:** $1 - \text{similaridade média}$ entre todos os pares de intervenções do debate.
* **Diversidade Argumentativa por Agente:** Mede a progressão temática de cada debatedor ao longo das rondas.
* **Similaridade Consecutiva e Deteção de Repetições:** Compara rondas consecutivas do mesmo agente; valores $\ge 0.82$ geram alertas automáticos de repetição.
* **Alinhamento com o Adversário:** Similaridade de cosseno entre o campo `response_to_opponent` e a intervenção imediatamente anterior do oponente.

---

## Estrutura do Projeto

```text
ai_debate_arena/
├── app/
│   ├── agents/           # Definição dos agentes CrewAI (Debaters, Crítico, Juiz)
│   ├── crews/            # Execução de tarefas com validação JSON/Pydantic
│   ├── models/           # Schemas Pydantic (DebateConfig, Argument, Evaluation, SemanticAnalysis)
│   ├── nlp/              # Analisador semântico baseado em embeddings locais
│   ├── services/         # Orquestração (DebateService), Ollama (llm_service) e persistência
│   ├── tasks/            # Prompts estruturados e rubrica de avaliação
│   └── ui/               # Componentes e páginas da interface Streamlit
├── config/
│   └── settings.py       # Configurações globais (modelos, temperaturas, limites)
├── data/
│   ├── debates/          # Histórico JSON de debates executados na interface
│   └── experiments/      # Resultados JSON, CSV e Markdown da suite experimental
├── scripts/
│   └── run_experiments.py # Executor automático dos 3 blocos experimentais
├── tests/                # Testes unitários (pytest)
└── main.py               # Ponto de entrada da aplicação Streamlit
```

---

## Instalação e Pré-requisitos

### 1. Pré-requisitos
* Python **3.10+** (testado em Python 3.12)
* [Ollama](https://ollama.com/) instalado e em execução local

### 2. Modelos LLM (Ollama)
Descarregar os modelos utilizados no projeto:

```bash
ollama pull qwen2.5:7b
ollama pull llama3.1:8b
```

### 3. Ambiente Python e Dependências

```bash
python -m venv venv
source venv/bin/activate  # Em Windows: venv\Scripts\activate
pip install -r requirements.txt
pip install sentence-transformers scikit-learn
```

---

## Como Executar

### Interface Web (Streamlit)

```bash
streamlit run main.py
```

### Testes Unitários

```bash
python -m pytest -v
```

### Suite Experimental Automatizada

Executa os 3 blocos experimentais (**Profundidade**: 1/2/5 rondas; **Ablação**: Single LLM vs. Sem Crítico vs. Completo; **Modelos**: `qwen2.5:7b` vs. `llama3.1:8b` com inversão de posições) e gera `data/experiments/summary.csv` e `data/experiments/summary.md`:

```bash
# Correr todos os blocos (retoma automaticamente em caso de interrupção)
python scripts/run_experiments.py

# Correr apenas um bloco específico (1, 2 ou 3)
python scripts/run_experiments.py --block 1

# Forçar re-execução de testes já guardados
python scripts/run_experiments.py --force
```

---

## Nota Académica e Limitações

* **LLM-as-a-Judge:** As pontuações e veredictos gerados por modelos locais de 7B–8B estão sujeitos a vieses de simetria, tendência central e auto-preferência, devendo ser interpretados como apoio analítico em conjunto com as métricas objetivas de PLN.
* **Fact-Checking:** Como os modelos operam 100% offline sem acesso a fontes externas, estatísticas ou estudos citados pelos debatedores podem conter imprecisões ou alucinações, sendo essa limitação explicitamente monitorizada pelo Analista Crítico.