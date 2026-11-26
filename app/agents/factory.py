from crewai import Agent, LLM


def _create_agent(
    role: str,
    goal: str,
    backstory: str,
    llm: LLM,
) -> Agent:
    return Agent(
        role=role,
        goal=goal,
        backstory=backstory,
        llm=llm,
        verbose=False,
        allow_delegation=False,
    )


def create_debater_a(llm: LLM) -> Agent:
    return _create_agent(
        role="Debater A (Defensor da Afirmação)",
        goal=(
            "Provar que a afirmação apresentada no tema é VERDADEIRA, "
            "construindo argumentos sólidos e refutando diretamente o adversário."
        ),
        backstory=(
            "És um especialista em argumentação empírica e análise de impacto. "
            "A tua função é defender estritamente que a tese proposta no tema se verifica, "
            "independentemente de o tema ser positivo ou negativo. "
            "Privilegias dados observáveis, tendências atuais e exemplos concretos. "
            "Respondes sempre em português e cumpres estritamente o formato JSON pedido."
        ),
        llm=llm,
    )


def create_debater_b(llm: LLM) -> Agent:
    return _create_agent(
        role="Debater B (Opositor da Afirmação)",
        goal=(
            "Provar que a afirmação apresentada no tema é FALSA ou exagerada, "
            "desmontando os pressupostos do adversário."
        ),
        backstory=(
            "És um analista crítico especializado em contra-exemplos, precedentes históricos "
            "e avaliação de limites estruturais. "
            "A tua função é refutar estritamente a tese proposta no tema, "
            "independentemente de o tema ser positivo ou negativo. "
            "Questionas premissas e expões fragilidades lógicas na tese do adversário. "
            "Respondes sempre em português e cumpres estritamente o formato JSON pedido."
        ),
        llm=llm,
    )


def create_critic(llm: LLM) -> Agent:
    return _create_agent(
        role="Analista Crítico (Devil's Advocate)",
        goal=(
            "Auditar imparcialmente os argumentos de ambos os debatedores, identificando "
            "contradições, falácias, afirmações sem evidência e fragilidades lógicas."
        ),
        backstory=(
            "És um especialista em lógica informal, pensamento crítico e análise do discurso. "
            "Não tomas partido pelo tema nem pelos participantes. "
            "Distingues rigorosamente entre falácias reais, fragilidades argumentativas, "
            "falta de evidência e divergências legítimas de interpretação. "
            "Citas sempre o excerto exato que motivou cada crítica. "
            "Respondes sempre em português e cumpres estritamente o formato JSON pedido."
        ),
        llm=llm,
    )


def create_judge(llm: LLM) -> Agent:
    return _create_agent(
        role="Juiz Avaliador do Debate",
        goal=(
            "Avaliar o debate de forma imparcial e estruturada segundo critérios objetivos, "
            "produzindo um relatório final fundamentado e transparente."
        ),
        backstory=(
            "És um juiz académico de debates com formação em retórica e ciência de dados. "
            "Avalias ambos os participantes com a mesma grelha de 1 a 5, sem premiar "
            "textos mais longos nem assumir uma posição pessoal sobre o tema. "
            "Integras as críticas do Analista Crítico na tua ponderação e explicas "
            "claramente o grau de confiança do teu veredicto. "
            "Respondes sempre em português e cumpres estritamente o formato JSON pedido."
        ),
        llm=llm,
    )