import json
import uuid
from datetime import datetime
from pathlib import Path
from typing import Any

_SESSIONS_DIR = Path(__file__).parent.parent / "sessions"
_SESSIONS_DIR.mkdir(exist_ok=True)


def _path(session_id: str) -> Path:
    return _SESSIONS_DIR / f"{session_id}.json"


def _load(session_id: str) -> dict[str, Any] | None:
    p = _path(session_id)
    if not p.exists():
        return None
    return json.loads(p.read_text(encoding="utf-8"))


def _save(session_id: str, data: dict[str, Any]) -> None:
    _path(session_id).write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")

def save(session_id: str, data: dict[str, Any]) -> None:
    _save(session_id, data)


def create_session(title: str = "", llm_id: str = "") -> str:
    from services.llm_config import DEFAULT_LLM_ID
    session_id = str(uuid.uuid4())
    _save(session_id, {
        "id": session_id,
        "title": title or "Nuova sessione",
        "llm_id": llm_id or DEFAULT_LLM_ID,
        "created_at": datetime.now().isoformat(),
        "updated_at": datetime.now().isoformat(),
        "history": [],
        "files": {},
        "model": {"tables": [], "relationships": [], "power_query_notes": []},
    })
    return session_id


def list_sessions() -> list[dict[str, Any]]:
    sessions = []
    for p in sorted(_SESSIONS_DIR.glob("*.json"), key=lambda f: f.stat().st_mtime, reverse=True):
        try:
            data = json.loads(p.read_text(encoding="utf-8"))
            sessions.append({
                "id": data.get("id", p.stem),
                "title": data.get("title", "Sessione"),
                "created_at": data.get("created_at", ""),
                "updated_at": data.get("updated_at", ""),
                "n_messages": len(data.get("history", [])),
                "n_tables": len(data.get("model", {}).get("tables", [])),
                "files": list(data.get("files", {}).keys()),
            })
        except Exception:
            continue
    return sessions


def get_session(session_id: str) -> dict[str, Any] | None:
    return _load(session_id)


def add_file(session_id: str, filename: str, analysis: dict[str, Any]) -> None:
    data = _load(session_id)
    data["files"][filename] = analysis
    data["updated_at"] = datetime.now().isoformat()
    _save(session_id, data)


def add_message(session_id: str, role: str, content: str) -> None:
    data = _load(session_id)
    data["history"].append({"role": role, "content": content})
    # Use first user message as session title if still default
    if role == "user" and data.get("title") == "Nuova sessione":
        data["title"] = content[:60] + ("…" if len(content) > 60 else "")
    data["updated_at"] = datetime.now().isoformat()
    _save(session_id, data)


def get_history(session_id: str) -> list[dict[str, Any]]:
    return _load(session_id)["history"]


def update_model(session_id: str, model: dict[str, Any]) -> None:
    data = _load(session_id)
    data["model"] = model
    data["updated_at"] = datetime.now().isoformat()
    _save(session_id, data)


def get_model(session_id: str) -> dict[str, Any]:
    return _load(session_id)["model"]


def delete_session(session_id: str) -> None:
    p = _path(session_id)
    if p.exists():
        p.unlink()
