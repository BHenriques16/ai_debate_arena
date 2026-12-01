import json
import re
from typing import TypeVar
from pydantic import BaseModel, ValidationError

T = TypeVar("T", bound=BaseModel)


class JSONParsingError(ValueError):
    """Erro lançado quando não é possível extrair ou validar o JSON do LLM."""


def extract_json_block(raw_text: str) -> str:
    text = raw_text.strip()

    # 1. Tenta extrair de bloco ```json ... ``` ou ``` ... ```
    fenced_match = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", text, re.DOTALL)
    if fenced_match:
        return fenced_match.group(1).strip()

    # 2. Tenta localizar o primeiro '{' e o último '}'
    start = text.find("{")
    end = text.rfind("}")
    if start != -1 and end != -1 and end > start:
        return text[start : end + 1].strip()

    raise JSONParsingError("Não foi encontrado nenhum objeto JSON na resposta do modelo.")


def parse_and_validate(raw_text: str, model_cls: type[T]) -> T:
    json_str = extract_json_block(raw_text)
    try:
        data = json.loads(json_str)
    except json.JSONDecodeError as exc:
        raise JSONParsingError(f"JSON sintaticamente inválido: {exc}") from exc

    try:
        return model_cls.model_validate(data)
    except ValidationError as exc:
        raise JSONParsingError(f"Erro de validação Pydantic: {exc}") from exc