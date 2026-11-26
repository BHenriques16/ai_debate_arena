from pathlib import Path
from app.models.schemas import DebateSession
from config.settings import settings


class HistoryService:
    """Gere a persistência de sessões de debate em ficheiros JSON."""

    def __init__(self, debates_dir: Path | None = None) -> None:
        self.debates_dir = debates_dir or settings.debates_dir
        self.debates_dir.mkdir(parents=True, exist_ok=True)

    def _session_path(self, session_id: str) -> Path:
        return self.debates_dir / f"{session_id}.json"

    def save(self, session: DebateSession) -> Path:
        """Guarda uma sessão de debate em JSON formatado."""
        path = self._session_path(session.id)
        path.write_text(session.model_dump_json(indent=2), encoding="utf-8")
        return path

    def load(self, session_id: str) -> DebateSession:
        """Carrega uma sessão de debate a partir do seu ID."""
        path = self._session_path(session_id)
        if not path.exists():
            raise FileNotFoundError(f"Debate '{session_id}' não encontrado em {self.debates_dir}.")
        return DebateSession.model_validate_json(path.read_text(encoding="utf-8"))

    def list_sessions(self) -> list[DebateSession]:
        """Devolve todas as sessões guardadas, ordenadas da mais recente para a mais antiga."""
        sessions: list[DebateSession] = []
        for file_path in self.debates_dir.glob("*.json"):
            try:
                sessions.append(
                    DebateSession.model_validate_json(file_path.read_text(encoding="utf-8"))
                )
            except Exception:
                # Ignora ficheiros corrompidos para não bloquear a listagem
                continue
        return sorted(sessions, key=lambda s: s.created_at, reverse=True)