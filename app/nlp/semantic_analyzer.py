from functools import lru_cache
import numpy as np
from sentence_transformers import SentenceTransformer
from sklearn.metrics.pairwise import cosine_similarity

from app.models.schemas import (
    AgentSemanticStats,
    Argument,
    RepetitionFlag,
    SemanticAnalysis,
)

DEFAULT_EMBEDDING_MODEL = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"


@lru_cache(maxsize=2)
def _load_model(model_name: str) -> SentenceTransformer:
    """Carrega o modelo de embeddings uma única vez em memória."""
    return SentenceTransformer(model_name)


def _argument_to_text(arg: Argument) -> str:
    points = " ".join(arg.supporting_points)
    return f"{arg.main_argument} {points} {arg.conclusion}".strip()


def _clamp01(value: float) -> float:
    return round(float(max(0.0, min(1.0, value))), 4)


class SemanticAnalyzer:
    def __init__(
        self,
        model_name: str = DEFAULT_EMBEDDING_MODEL,
        repetition_threshold: float = 0.82,
    ) -> None:
        self.model_name = model_name
        self.repetition_threshold = repetition_threshold

    def _encode(self, texts: list[str]) -> np.ndarray:
        model = _load_model(self.model_name)
        return model.encode(texts, convert_to_numpy=True, normalize_embeddings=True)

    def analyze(self, arguments: list[Argument]) -> SemanticAnalysis:
        if not arguments:
            return SemanticAnalysis(
                embedding_model=self.model_name,
                repetition_threshold=self.repetition_threshold,
                global_diversity=0.0,
                agent_stats={},
                repetitions=[],
            )

        texts = [_argument_to_text(a) for a in arguments]
        embeddings = self._encode(texts)
        sim_matrix = cosine_similarity(embeddings)

        # Diversidade global: 1 - média da similaridade entre todos os pares distintos
        n = len(arguments)
        if n > 1:
            upper_idx = np.triu_indices(n, k=1)
            global_div = 1.0 - float(np.mean(sim_matrix[upper_idx]))
        else:
            global_div = 0.0

        # Mapeia índices por agente ordenados por ronda
        agents = sorted({a.agent for a in arguments})
        agent_indices: dict[str, list[int]] = {
            ag: sorted(
                [i for i, a in enumerate(arguments) if a.agent == ag],
                key=lambda idx: arguments[idx].round,
            )
            for ag in agents
        }

        repetitions: list[RepetitionFlag] = []
        agent_stats: dict[str, AgentSemanticStats] = {}

        for ag in agents:
            idxs = agent_indices[ag]

            # 1. Diversidade interna do agente
            if len(idxs) > 1:
                sub_sim = sim_matrix[np.ix_(idxs, idxs)]
                u_idx = np.triu_indices(len(idxs), k=1)
                ag_diversity = 1.0 - float(np.mean(sub_sim[u_idx]))
            else:
                ag_diversity = 0.0

            # 2. Similaridade entre rondas consecutivas (deteção de repetições)
            consec_sims: list[float] = []
            ag_reps = 0
            for pos in range(len(idxs) - 1):
                i_prev, i_curr = idxs[pos], idxs[pos + 1]
                sim_val = float(sim_matrix[i_prev, i_curr])
                consec_sims.append(sim_val)
                if sim_val >= self.repetition_threshold:
                    ag_reps += 1
                    repetitions.append(
                        RepetitionFlag(
                            agent=ag,
                            round_a=arguments[i_prev].round,
                            round_b=arguments[i_curr].round,
                            similarity=_clamp01(sim_val),
                        )
                    )

            avg_consec = float(np.mean(consec_sims)) if consec_sims else 0.0

            # 3. Alinhamento com o adversário (réplica vs. última intervenção do oponente)
            align_sims: list[float] = []
            for idx in idxs:
                arg = arguments[idx]
                if not arg.response_to_opponent.strip():
                    continue
                opp_candidates = [j for j in range(idx) if arguments[j].agent != ag]
                if not opp_candidates:
                    continue
                opp_idx = opp_candidates[-1]
                resp_emb = self._encode([arg.response_to_opponent])[0]
                opp_emb = embeddings[opp_idx]
                align_val = float(np.dot(resp_emb, opp_emb))
                align_sims.append(align_val)

            avg_align = float(np.mean(align_sims)) if align_sims else 0.0

            agent_stats[ag] = AgentSemanticStats(
                diversity_score=_clamp01(ag_diversity),
                avg_consecutive_similarity=_clamp01(avg_consec),
                avg_opponent_alignment=_clamp01(avg_align),
                repetition_count=ag_reps,
            )

        return SemanticAnalysis(
            embedding_model=self.model_name,
            repetition_threshold=self.repetition_threshold,
            global_diversity=_clamp01(global_div),
            agent_stats=agent_stats,
            repetitions=repetitions,
        )