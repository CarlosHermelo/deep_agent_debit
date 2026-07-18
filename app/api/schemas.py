"""Schemas de la API (F-003+)."""
from __future__ import annotations

from pydantic import BaseModel


class ChatRequest(BaseModel):
    message: str
    thread_id: str | None = None
    memory_mode: str = "selective"


class ResumeRequest(BaseModel):
    decision: str  # approve | reject | edit
    edited_payload: dict | None = None
