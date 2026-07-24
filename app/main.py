"""
main.py — SoftBot FastAPI entry point
"""

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse

from app.db.database import Base, engine
from app.db import models  # noqa: F401 — ensure models are registered
from app.api.lesson    import router as lesson_router
from app.api.flashcard import router as flashcard_router
from app.api.quiz      import router as quiz_router
from app.api.schedule  import router as schedule_router
from app.api.focus     import router as focus_router
from app.api.progress  import router as progress_router
from app.api.agents    import router as agents_router

# ── Create all DB tables on startup ──────────────────────────────────────────
Base.metadata.create_all(bind=engine)

# ── App instance ──────────────────────────────────────────────────────────────
app = FastAPI(
    title="SoftBot Study Assistant (AI Agent Enabled)",
    description="SoftBot — Phase 5 Agentic Upgrade (PydanticAI + CrewAI + LangGraph)",
    version="5.0.0",
)

# ── CORS ──────────────────────────────────────────────────────────────────────
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── API routes ────────────────────────────────────────────────────────────────
app.include_router(lesson_router,    prefix="/api", tags=["Lessons"])
app.include_router(flashcard_router, prefix="/api", tags=["Flashcards"])
app.include_router(quiz_router,      prefix="/api", tags=["Quizzes"])
app.include_router(schedule_router,  prefix="/api", tags=["Schedule"])
app.include_router(focus_router,     prefix="/api", tags=["Focus"])
app.include_router(progress_router,  prefix="/api", tags=["Progress"])
app.include_router(agents_router,    prefix="/api", tags=["AI Agents"])

# ── Static frontend ───────────────────────────────────────────────────────────
app.mount("/static", StaticFiles(directory="app/static"), name="static")

@app.get("/")
def root():
    return FileResponse("app/static/index.html")