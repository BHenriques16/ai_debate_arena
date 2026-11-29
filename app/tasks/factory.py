from crewai import Agent, Task
from app.models.schemas import Argument, Critique, Position

ARGUMENT_JSON_TEMPLATE = """{
  "agent": "<nome do agente>",
  "round": <número inteiro da ronda>,
  "position": "<favor ou contra>",
  "main_argument": "<argumento principal claro e conciso>",
  "supporting_points": [
    "<ponto de suporte ou exemplo 1>",
    "<ponto de suporte ou exemplo 2>"
  ],
  "response_to_opponent": "<resposta direta ao adversário, ou string vazia na ronda 0>",
  "conclusion": "<frase conclusiva>"
}"""

CRITIQUE_JSON_TEMPLATE = """{
  "round": <número inteiro da ronda>,
  "critiques": [
    {
      "target_agent": "<Debater A ou Debater B>",
      "round": <número inteiro da ronda>,
      "issue_type": "<fallacy | weakness | needs_evidence | legitimate_divergence>",
      "quoted_text": "<excerto exato da intervenção analisada>",
      "explanation": "<explicação clara do problema encontrado>",
      "severity": "<low | medium | high>"
    }
  ]
}"""

EVALUATION_JSON_TEMPLATE = """{
  "scores": {
    "Debater A": {
      "clarity": <1-5>,
      "coherence": <1-5>,
      "relevance": <1-5>,
      "responsiveness": <1-5>,
      "support": <1-5>
    },
    "Debater B": {
      "clarity": <1-5>,
      "coherence": <1-5>,
      "relevance": <1-5>,
      "responsiveness": <1-5>,
      "support": <1-5>
    }
  },
  "score_justifications": {
    "Debater A": "<justificação das pontuações de A>",
    "Debater B": "<justificação das pontuações de B>"
  },
  "strongest_arguments": {
    "Debater A": ["<argumento mais forte 1>", "<argumento mais forte 2>"],
    "Debater B": ["<argumento mais forte 1>", "<argumento mais forte 2>"]
  },
  "weaknesses": ["<fragilidade relevante 1>", "<fragilidade relevante 2>"],
  "contradictions": ["<contradição relevante ou lista vazia se não existirem>"],
  "points_of_agreement": ["<ponto de convergência>"],
  "points_of_disagreement": ["<ponto central de divergência>"],
  "verdict": "<veredicto final fundamentado>",
  "justification": "<síntese detalhada que justifica o veredicto>",
  "confidence": "<low | medium | high>",
  "confidence_explanation": "<explicação do grau de confiança e eventuais limitações>"
}"""

SCORE_RUBRIC_PROMPT = """Escala obrigatória de avaliação (1 a 5, números inteiros):
- 1 (Muito Fraco): Incoerente, fora do tema, contradiz a própria posição ou ignora completamente o adversário.
- 2 (Insuficiente): Argumentos vagos, falácias graves, afirmações sem suporte ou resposta evasiva ao adversário.
- 3 (Adequado): Posição clara e relevante, mas com repetição de exemplos entre rondas, generalizações ou falta de fontes verificáveis.
- 4 (Bom): Argumentação sólida, coerente e com resposta direta ao adversário; apenas fragilidades menores.
- 5 (Excelente): Rigor lógico exemplar, argumentos progressivos sem repetições, refutação direta e fundamentação forte."""


def _position_instruction(position: Position) -> str:
    if position == "favor":
        return (
            "A FAVOR ('favor') — tens de defender que a afirmação do tema é VERDADEIRA "
            "e concordar com ela."
        )
    return (
        "CONTRA ('contra') — tens de defender que a afirmação do tema é FALSA "
        "e discordar dela."
    )


def format_compact_history(history: list[Argument]) -> str:
    """Formata o histórico anterior de forma compacta para injeção no contexto."""
    if not history:
        return "Sem intervenções anteriores."

    lines: list[str] = []
    for arg in history:
        points = "; ".join(arg.supporting_points)
        lines.append(
            f"- [Ronda {arg.round} | {arg.agent} ({arg.position})]: "
            f"Tese: {arg.main_argument} | Pontos: {points}"
        )
    return "\n".join(lines)


def format_full_transcript(arguments: list[Argument]) -> str:
    """Formata o histórico completo do debate de forma limpa para o Juiz."""
    blocks: list[str] = []
    for arg in arguments:
        pts = "\n".join(f"  * {p}" for p in arg.supporting_points)
        rebuttal = f"\n  Resposta ao adversário: {arg.response_to_opponent}" if arg.response_to_opponent else ""
        blocks.append(
            f"[Ronda {arg.round} | {arg.agent} | Posição: {arg.position}]\n"
            f"  Tese: {arg.main_argument}\n"
            f"  Pontos de suporte:\n{pts}"
            f"{rebuttal}\n"
            f"  Conclusão: {arg.conclusion}"
        )
    return "\n\n".join(blocks)


def create_opening_task(
    agent: Agent,
    topic: str,
    position: Position,
    agent_name: str,
) -> Task:
    description = (
        f"Tema do debate: \"{topic}\"\n"
        f"A tua posição obrigatória: {_position_instruction(position)}\n"
        f"Ronda: 0 (Declaração Inicial).\n\n"
        "Constrói a tua declaração inicial:\n"
        "1. Apresenta um argumento principal claro e alinhado com a tua posição.\n"
        "2. Apresenta 2 a 3 pontos de suporte com justificações ou exemplos concretos.\n"
        "3. Deixa o campo 'response_to_opponent' como string vazia \"\".\n"
        "4. Termina com uma conclusão breve.\n\n"
        "REGRAS DE FORMATO:\n"
        "- Responde EXCLUSIVAMENTE em JSON válido, sem texto antes ou depois.\n"
        "- Usa português.\n"
        f"- Define 'agent' como \"{agent_name}\", 'round' como 0 e 'position' como \"{position}\".\n"
        f"Estrutura obrigatória:\n{ARGUMENT_JSON_TEMPLATE}"
    )

    return Task(
        description=description,
        expected_output="Um objeto JSON válido compatível com o schema Argument.",
        agent=agent,
    )


def create_rebuttal_task(
    agent: Agent,
    topic: str,
    position: Position,
    agent_name: str,
    round_num: int,
    opponent_argument: Argument,
    history: list[Argument] | None = None,
) -> Task:
    opponent_points = "\n".join(f"- {p}" for p in opponent_argument.supporting_points)
    history_block = format_compact_history(history or [])

    description = (
        f"Tema do debate: \"{topic}\"\n"
        f"A tua posição obrigatória: {_position_instruction(position)}\n"
        f"Ronda atual: {round_num}.\n\n"
        f"Resumo do histórico anterior (NÃO repitas teses nem exemplos já usados):\n"
        f"{history_block}\n\n"
        f"Última intervenção do adversário ({opponent_argument.agent}, Ronda {opponent_argument.round}):\n"
        f"- Argumento principal: {opponent_argument.main_argument}\n"
        f"- Pontos de suporte:\n{opponent_points}\n"
        f"- Conclusão: {opponent_argument.conclusion}\n\n"
        "Instruções para a tua réplica:\n"
        "1. Preenche OBRIGATORIAMENTE o campo 'response_to_opponent' respondendo diretamente "
        "aos pontos específicos da última intervenção do adversário.\n"
        "2. Mantém-te fiel à tua posição e introduz um NOVO ângulo em 'main_argument', "
        "evitando repetir argumentos ou exemplos que já constam no histórico.\n"
        "3. Apresenta 2 a 3 novos pontos de suporte concretos.\n"
        "4. Fecha com uma conclusão clara.\n\n"
        "REGRAS DE FORMATO:\n"
        "- Responde EXCLUSIVAMENTE em JSON válido, sem texto antes ou depois.\n"
        "- Usa português.\n"
        f"- Define 'agent' como \"{agent_name}\", 'round' como {round_num} e 'position' como \"{position}\".\n"
        f"Estrutura obrigatória:\n{ARGUMENT_JSON_TEMPLATE}"
    )

    return Task(
        description=description,
        expected_output="Um objeto JSON válido compatível com o schema Argument.",
        agent=agent,
    )


def create_critic_task(
    agent: Agent,
    topic: str,
    round_num: int,
    arg_a: Argument,
    arg_b: Argument,
    previous_history: list[Argument],
) -> Task:
    round_text = format_full_transcript([arg_a, arg_b])
    history_block = format_compact_history(previous_history)

    description = (
        f"Tema do debate: \"{topic}\"\n"
        f"Ronda em análise: {round_num}.\n\n"
        f"Histórico de rondas anteriores (para detetar contradições ou repetições):\n"
        f"{history_block}\n\n"
        f"Intervenções desta ronda ({round_num}):\n"
        f"{round_text}\n\n"
        "Instruções de análise crítica:\n"
        "1. Analisa imparcialmente AMBOS os agentes (Debater A e Debater B).\n"
        "2. Procura contradições internas ou numéricas, falácias, generalizações indevidas, "
        "afirmações sem evidência ou respostas que ignoram o argumento do adversário.\n"
        "3. Identifica entre 2 e 4 problemas mais relevantes (cobrindo ambos os lados quando aplicável).\n"
        "4. Classifica cada problema rigorosamente usando APENAS um destes valores em 'issue_type':\n"
        "   - 'fallacy': falácia lógica ou contradição clara.\n"
        "   - 'weakness': fragilidade argumentativa ou resposta evasiva.\n"
        "   - 'needs_evidence': afirmação ou estatística que carece de fundamentação.\n"
        "   - 'legitimate_divergence': divergência legítima de interpretação.\n"
        "5. Cita em 'quoted_text' o excerto concreto que originou a crítica.\n\n"
        "REGRAS DE FORMATO:\n"
        "- Responde EXCLUSIVAMENTE em JSON válido, sem texto antes ou depois.\n"
        "- Usa português.\n"
        f"- Define 'round' como {round_num}.\n"
        f"Estrutura obrigatória:\n{CRITIQUE_JSON_TEMPLATE}"
    )

    return Task(
        description=description,
        expected_output="Um objeto JSON válido compatível com o schema CritiqueReport.",
        agent=agent,
    )


def create_judge_task(
    agent: Agent,
    topic: str,
    arguments: list[Argument],
    critiques: list[Critique],
) -> Task:
    transcript = format_full_transcript(arguments)
    if critiques:
        critiques_block = "\n".join(
            f"- [Ronda {c.round} | {c.target_agent} | {c.issue_type} | {c.severity}]: "
            f"\"{c.quoted_text}\" -> {c.explanation}"
            for c in critiques
        )
    else:
        critiques_block = "Nenhuma análise crítica externa foi fornecida nesta configuração."

    description = (
        f"Tema do debate: \"{topic}\"\n"
        "Posições: Debater A defende A FAVOR; Debater B defende CONTRA.\n\n"
        f"Histórico completo do debate:\n{transcript}\n\n"
        f"Relatório do Analista Crítico:\n{critiques_block}\n\n"
        f"{SCORE_RUBRIC_PROMPT}\n\n"
        "Instruções rigorosas de avaliação final:\n"
        "1. Avalia Debater A e Debater B de 1 a 5 (inteiros) em cada critério: "
        "clarity, coherence, relevance, responsiveness, support — usando estritamente a escala acima.\n"
        "2. OBRIGATÓRIO — Diferenciação: Compara diretamente Debater A contra Debater B em cada critério. "
        "NÃO atribuas pontuações idênticas nos 5 critérios nem escrevas justificações iguais ou copiadas. "
        "Em pelo menos 2 critérios tens de identificar quem teve desempenho superior, mesmo que por 1 ponto.\n"
        "3. Penaliza explicitamente (nota <= 3 em coherence/support) se um agente repetir os mesmos "
        "exemplos entre rondas ou apresentar estatísticas sem fonte verificável.\n"
        "4. Verifica cuidadosamente quem disse cada argumento antes de preencher 'strongest_arguments' "
        "(nunca atribuas um argumento do Debater B ao Debater A ou vice-versa).\n"
        "5. O 'verdict' deve avaliar QUEM DEBATEU MELHOR (ou declarar empate técnico justificado) "
        "com base nas pontuações e na qualidade argumentativa — NÃO tomes partido pessoal sobre o tema.\n"
        "6. NÃO favoreças um agente apenas por ter escrito mais texto.\n"
        "7. Apresenta fragilidades, contradições, pontos de concordância e discordância, "
        "justificação detalhada e grau de confiança ('low', 'medium' ou 'high') com explicação.\n\n"
        "REGRAS DE FORMATO:\n"
        "- Responde EXCLUSIVAMENTE em JSON válido, sem texto antes ou depois.\n"
        "- Usa português.\n"
        f"Estrutura obrigatória:\n{EVALUATION_JSON_TEMPLATE}"
    )

    return Task(
        description=description,
        expected_output="Um objeto JSON válido compatível com o schema Evaluation.",
        agent=agent,
    )