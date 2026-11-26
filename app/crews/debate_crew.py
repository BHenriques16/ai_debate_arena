from typing import TypeVar
from crewai import Agent, Crew, LLM, Process, Task
from pydantic import BaseModel

from app.services.json_parser import JSONParsingError, parse_and_validate
from config.settings import settings

T = TypeVar("T", bound=BaseModel)


def run_validated_task(
    agent: Agent,
    task: Task,
    response_model: type[T],
    llm: LLM,
    max_retries: int | None = None,
) -> T:
    """Executa uma tarefa CrewAI e valida a saída contra um modelo Pydantic."""
    retries = max_retries if max_retries is not None else settings.max_json_retries

    crew = Crew(
        agents=[agent],
        tasks=[task],
        process=Process.sequential,
        verbose=False,
    )
    result = crew.kickoff()
    raw_output = result.raw

    last_error: Exception | None = None
    for attempt in range(retries + 1):
        try:
            return parse_and_validate(raw_output, response_model)
        except JSONParsingError as exc:
            last_error = exc
            if attempt >= retries:
                break

            repair_prompt = (
                "A tua resposta anterior não cumpriu o formato JSON exigido.\n"
                f"Erro detetado: {exc}\n\n"
                f"Resposta anterior:\n{raw_output}\n\n"
                "Corrige a resposta e devolve EXCLUSIVAMENTE o objeto JSON válido, "
                "sem explicações adicionais."
            )
            raw_output = llm.call(repair_prompt)

    raise JSONParsingError(
        f"Falha ao obter JSON válido após {retries + 1} tentativa(s): {last_error}"
    )