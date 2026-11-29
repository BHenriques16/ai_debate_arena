from datetime import datetime, timezone
from typing import Literal
from uuid import uuid4
from pydantic import BaseModel, Field

Position = Literal["favor", "contra"]
IssueType = Literal["fallacy", "weakness", "needs_evidence", "legitimate_divergence"]
Severity = Literal["low", "medium", "high"]
Confidence = Literal["low", "medium", "high"]


class DebateConfig(BaseModel):
    topic: str = Field(..., min_length=5)
    num_rounds: int = Field(default=2, ge=1, le=5)
    debater_a_model: str = "qwen2.5:7b"
    debater_b_model: str = "qwen2.5:7b"
    critic_model: str = "qwen2.5:7b"
    judge_model: str = "qwen2.5:7b"
    debater_temperature: float = Field(default=0.6, ge=0.0, le=1.5)
    analyst_temperature: float = Field(default=0.2, ge=0.0, le=1.5)
    enable_critic: bool = True
    enable_judge: bool = True


class Argument(BaseModel):
    agent: str
    round: int = Field(..., ge=0)
    position: Position
    main_argument: str
    supporting_points: list[str] = Field(default_factory=list)
    response_to_opponent: str = ""
    conclusion: str


class Critique(BaseModel):
    target_agent: str
    round: int = Field(..., ge=0)
    issue_type: IssueType
    quoted_text: str
    explanation: str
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
    scores: dict[str, CriterionScores]
    score_justifications: dict[str, str] = Field(default_factory=dict)
    strongest_arguments: dict[str, list[str]] = Field(default_factory=dict)
    weaknesses: list[str] = Field(default_factory=list)
    contradictions: list[str] = Field(default_factory=list)
    points_of_agreement: list[str] = Field(default_factory=list)
    points_of_disagreement: list[str] = Field(default_factory=list)
    verdict: str
    justification: str
    confidence: Confidence
    confidence_explanation: str


class RepetitionFlag(BaseModel):
    agent: str
    round_a: int
    round_b: int
    similarity: float = Field(..., ge=0.0, le=1.0)


class AgentSemanticStats(BaseModel):
    diversity_score: float = Field(..., ge=0.0, le=1.0)
    avg_consecutive_similarity: float = Field(..., ge=0.0, le=1.0)
    avg_opponent_alignment: float = Field(..., ge=0.0, le=1.0)
    repetition_count: int = Field(default=0, ge=0)


class SemanticAnalysis(BaseModel):
    embedding_model: str
    repetition_threshold: float = 0.82
    global_diversity: float = Field(..., ge=0.0, le=1.0)
    agent_stats: dict[str, AgentSemanticStats]
    repetitions: list[RepetitionFlag] = Field(default_factory=list)


class DebateMetrics(BaseModel):
    duration_seconds: float = 0.0
    llm_calls: int = 0


class DebateSession(BaseModel):
    id: str = Field(default_factory=lambda: uuid4().hex[:12])
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    config: DebateConfig
    arguments: list[Argument] = Field(default_factory=list)
    critiques: list[Critique] = Field(default_factory=list)
    evaluation: Evaluation | None = None
    semantic_analysis: SemanticAnalysis | None = None
    metrics: DebateMetrics = Field(default_factory=DebateMetrics)