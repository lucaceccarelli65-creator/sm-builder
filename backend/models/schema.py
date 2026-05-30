from pydantic import BaseModel
from typing import Any, Optional


class Message(BaseModel):
    role: str  # "user" | "assistant"
    content: str


class ChatRequest(BaseModel):
    session_id: str
    message: str


class ChatResponse(BaseModel):
    model_config = {"protected_namespaces": ()}
    reply: str
    model_state: Optional[dict[str, Any]] = None
    estimated_tokens: Optional[int] = None
    token_status: Optional[dict[str, Any]] = None
