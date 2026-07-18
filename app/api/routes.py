"""F-003/F-004/F-006 — Endpoints REST."""
from __future__ import annotations

from fastapi import APIRouter
from fastapi.responses import JSONResponse

from app import config
from app.agent import runtime
from app.api.schemas import ChatRequest, ResumeRequest
from app.repositories import audit_repo
from app.services import chat_service

router = APIRouter(prefix="/api")


@router.get("/health")
def health() -> dict:
    st = runtime.status()
    return {
        "status": "ok",
        "database": "ok" if config.APP_DB.exists() else "missing",
        "checkpointer": st.get("checkpointer"),
        "memory_store": st.get("memory_store"),
        "model_configured": config.model_configured(),
        "model": config.MODEL_ID,
        "reference_date": config.DEMO_REFERENCE_DATE,
    }


@router.post("/chat")
def chat(req: ChatRequest):
    if not config.model_configured():
        return JSONResponse(
            status_code=503,
            content={"error_code": "model_not_configured",
                     "message": "Falta GOOGLE_API_KEY en .env."},
        )
    return chat_service.run_chat(req.message, req.thread_id, req.memory_mode)


@router.post("/executions/{id_execution}/resume")
def resume(id_execution: str, req: ResumeRequest):
    return chat_service.resume(id_execution, req.decision, req.edited_payload)


@router.get("/executions")
def list_executions(limit: int = 50):
    return {"items": audit_repo.list_executions(limit)}


@router.get("/executions/{id_execution}")
def get_execution(id_execution: str):
    execution = audit_repo.get_execution(id_execution)
    if execution is None:
        return JSONResponse(status_code=404, content={"error": "not_found"})
    return {
        "execution": execution,
        "events": audit_repo.events(id_execution),
        "model_calls": audit_repo.model_calls(id_execution),
        "totals": audit_repo.token_totals(id_execution),
    }
