"""F-003 — Aplicación FastAPI: API + frontend estático.

Levanta con: uvicorn app.main:app --reload
"""
from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app import config
from app.agent import runtime
from app.api.routes import router

STATIC_DIR = config.PROJECT_ROOT / "app" / "static"


@asynccontextmanager
async def lifespan(app: FastAPI):
    runtime.init_runtime()
    yield
    runtime.shutdown_runtime()


app = FastAPI(title="Deep Agent Debt Lab", lifespan=lifespan)
app.include_router(router)


@app.get("/")
def index():
    return FileResponse(STATIC_DIR / "index.html")


app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")
