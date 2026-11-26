from datetime import datetime, timezone
from typing import Literal
from uuid import uuid4
from pydantic import BaseModel, Field, model_validator


Position = Literal["favor", "contra"]
IssueType = Literal["fallacy", "weakness", "needs_evidence", "legitimate_divergence"]
Severity = Literal["low", "medium", "high"]
ConfidenceLevel = Literal["low", "medium", "high"]


class Argument(BaseModel):
    agent: str = Field(..., description="Nome do agente (ex: 'Debater A' ou 'Debater B').")
    round: int = Field(..., ge=0, description="Número da ronda (0 para abertura, >=1 para réplicas).")
    position: Position = Field(..., description="Posição defendida: 'favor' ou 'contra'.")
    main_argument: str = Field(..., min_length=10, description="Tese ou argumento principal desta intervenção.")
    supporting_points: list[str] = Field(
        ...,
        min_length=1,
        description="Lista de 2 a 4 pontos de suporte, exemplos ou justificações.",
    )
    response_to_opponent: str = Field(
        default="",
        description="Resposta direta aos argumentos do adversário (vazio na ronda 0).",
    )
    conclusion: str = Field(..., min_length=5, description="Síntese conclusiva da intervenção.")

    @model_validator(mode="after")
    def validate_rebuttal_presence(self) -> "Argument":
        if self.round >= 1 and len(self.response_to_opponent.strip()) < 10:
            raise ValueError(
                "Nas rondas de réplica (round >= 1), o campo 'response_to_opponent' "
                "é obrigatório e deve responder diretamente ao adversário."
            )
        return self


class Critique(BaseModel):
    target_agent: Literal["Debater A", "Debater B"]
    round: int = Field(..., ge=0)
    issue_type: IssueType
    quoted_text: str = Field(..., min_length=5, description="Excerto específico que motivou a crítica.")
    explanation: str = Field(..., min_length=10, description="Explicação clara do problema identificado.")
    severity: Severity


class CritiqueReport(BaseModel):
    round: int = Field(..., ge=0)
    critiques: list[Critique] = Field(default_factory=list)


class CriterionScores(BaseModel):
    clarity: int = Field(..., ge=1, le=5)
    coherence: int = Field(..., ge=1, le=5)
    relevance: int = Field(..., ge=1, le=5)
    responsiveness: int = Field(..., ge=1, le=5)
    support: int = Field(..., ge=1, le=5)

    @property
    def average(self) -> float:
        total = self.clarity + self.coherence + self.relevance + self.responsiveness + self.support
        return round(total / 5, 2)


class Evaluation(BaseModel):
    scores: dict[Literal["Debater A", "Debater B"], CriterionScores]
    score_justifications: dict[Literal["Debater A", "Debater B"], str]
    strongest_arguments: dict[Literal["Debater A", "Debater B"], list[str]]
    weaknesses: list[str] = Field(default_factory=list)
    contradictions: list[str] = Field(default_factory=list)
    points_of_agreement: list[str] = Field(default_factory=list)
    points_of_disagreement: list[str] = Field(default_factory=list)
    verdict: str = Field(..., min_length=10)
    justification: str = Field(..., min_length=20)
    confidence: ConfidenceLevel
    confidence_explanation: str = Field(..., min_length=10)


class DebateConfig(BaseModel):
    topic: str = Field(..., min_length=5, description="Tema ou afirmação em debate.")
    num_rounds: int = Field(default=2, ge=1, le=5, description="Número de rondas de réplica (além da ronda 0).")
    debater_a_model: str = Field(default="qwen2.5:7b")
    debater_b_model: str = Field(default="qwen2.5:7b")
    critic_model: str = Field(default="qwen2.5:7b")
    judge_model: str = Field(default="qwen2.5:7b")
    debater_temperature: float = Field(default=0.6, ge=0.0, le=1.5)
    analyst_temperature: float = Field(default=0.2, ge=0.0, le=1.5)
    enable_critic: bool = Field(default=True)
    enable_judge: bool = Field(default=True)


class DebateMetrics(BaseModel):
    duration_seconds: float = Field(default=0.0, ge=0.0)
    llm_calls: int = Field(default=0, ge=0)


class DebateSession(BaseModel):
    id: str = Field(default_factory=lambda: uuid4().hex[:12])
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    config: DebateConfig
    arguments: list[Argument] = Field(default_factory=list)
    critiques: list[Critique] = Field(default_factory=list)
    evaluation: Evaluation | None = None
    metrics: DebateMetrics = Field(default_factory=DebateMetrics)