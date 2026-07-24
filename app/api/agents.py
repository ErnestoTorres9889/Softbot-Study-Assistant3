"""
agents.py — FastAPI Router for PydanticAI, CrewAI, and LangGraph Agents
"""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import List, Dict, Any, Optional

from app.db.database import get_db
from app.db.models import Lesson
from app.agents.pydantic_agents import PydanticStudyAgentService, GeneratedFlashcardSet, SocraticFeedback
from app.agents.crew_team import StudyAssistantCrew
from app.agents.langgraph_workflow import AdaptiveStudyWorkflow, StudySessionState

router = APIRouter()

# ── Request Models ─────────────────────────────────────────────────────────────

class LessonAgentRequest(BaseModel):
    lesson_id: int

class SocraticEvaluateRequest(BaseModel):
    question: str
    correct_answer: str
    student_answer: str

class LangGraphStudyRequest(BaseModel):
    lesson_id: int
    user_answers: Optional[List[Dict[str, Any]]] = None

# ── PydanticAI Endpoints ───────────────────────────────────────────────────────

@router.post("/agents/pydantic/flashcards", response_model=GeneratedFlashcardSet, tags=["AI Agents - PydanticAI"])
def generate_pydantic_flashcards(req: LessonAgentRequest, db: Session = Depends(get_db)):
    """
    Generate type-safe structured flashcards from a lesson using PydanticAI.
    """
    lesson = db.query(Lesson).filter(Lesson.id == req.lesson_id).first()
    if not lesson:
        raise HTTPException(status_code=404, detail="Lesson not found")

    return PydanticStudyAgentService.generate_flashcards(
        lesson_title=lesson.title,
        lesson_text=lesson.clean_content
    )

@router.post("/agents/pydantic/socratic-evaluate", response_model=SocraticFeedback, tags=["AI Agents - PydanticAI"])
def evaluate_student_answer(req: SocraticEvaluateRequest):
    """
    Socratically evaluate a student's answer using PydanticAI.
    """
    return PydanticStudyAgentService.evaluate_socratic_answer(
        question=req.question,
        correct_answer=req.correct_answer,
        user_answer=req.student_answer
    )

# ── CrewAI Endpoints ───────────────────────────────────────────────────────────

@router.post("/agents/crew/run-team", tags=["AI Agents - CrewAI"])
def run_crew_multi_agent_team(req: LessonAgentRequest, db: Session = Depends(get_db)):
    """
    Executes a multi-agent CrewAI workflow (Analyst, Quiz Creator, Socratic Tutor, Scheduler).
    """
    lesson = db.query(Lesson).filter(Lesson.id == req.lesson_id).first()
    if not lesson:
        raise HTTPException(status_code=404, detail="Lesson not found")

    return StudyAssistantCrew.run_crew(
        lesson_title=lesson.title,
        lesson_text=lesson.clean_content
    )

# ── LangGraph Endpoints ────────────────────────────────────────────────────────

@router.post("/agents/langgraph/adaptive-study", tags=["AI Agents - LangGraph"])
def run_langgraph_adaptive_study(req: LangGraphStudyRequest, db: Session = Depends(get_db)):
    """
    Executes a stateful LangGraph adaptive study cycle (Ingest -> Assess -> Evaluate -> Remediate).
    """
    lesson = db.query(Lesson).filter(Lesson.id == req.lesson_id).first()
    if not lesson:
        raise HTTPException(status_code=404, detail="Lesson not found")

    result_state = AdaptiveStudyWorkflow.execute_workflow(
        lesson_id=lesson.id,
        lesson_title=lesson.title,
        content=lesson.clean_content,
        user_answers=req.user_answers
    )

    return result_state
