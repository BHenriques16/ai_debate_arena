import pytest

from app.models.schemas import Argument
from app.services.json_parser import (
    JSONParsingError,
    extract_json_block,
    parse_and_validate,
)


def test_parse_valid_json_with_markdown_fences() -> None:
    raw = """Aqui está a minha resposta:
```json
{
    "agent": "Debater A",
    "round": 0,
    "position": "favor",
    "main_argument": "A automação reduzirá funções repetitivas a grande escala.",
    "supporting_points": [
        "Substituição de tarefas administrativas",
        "Aumento de produtividade sem novas contratações"
    ],
    "response_to_opponent": "",
    "conclusion": "O saldo líquido de emprego tenderá a ser negativo."
}
```"""

    arg = parse_and_validate(raw, Argument)

    assert arg.agent == "Debater A"
    assert arg.round == 0
    assert arg.position == "favor"
    assert len(arg.supporting_points) == 2


def test_parse_invalid_position_raises_error() -> None:
    raw = """{
        "agent": "Debater A",
        "round": 0,
        "position": "neutro",
        "main_argument": "Argumento suficientemente longo para teste.",
        "supporting_points": ["Ponto 1"],
        "response_to_opponent": "",
        "conclusion": "Conclusão válida."
    }"""

    with pytest.raises(JSONParsingError):
        parse_and_validate(raw, Argument)


def test_extract_json_without_braces_raises_error() -> None:
    with pytest.raises(JSONParsingError):
        extract_json_block("Resposta em texto livre sem JSON.")