"""
api/progress.py
Endpoints:
  GET /api/progress              → progress across all lessons
  GET /api/lessons/{id}/progress → progress for a single lesson
"""

from fastapi import APIRouter, HTTPException, Depends
from sqlalchemy.orm import Session
from typing import List
from pydantic import BaseModel
from typing import Optional

from app.db.database import get_db
from app.db.models import Lesson
from app.services.progress_service import get_lesson_progress, get_all_progress

router = APIRouter()


class QuizProgressOut(BaseModel):
    quiz_id: int
    title: str
    total_items: int
    attempts_count: int
    best_score: Optional[float] = None


class LessonProgressOut(BaseModel):
    lesson_id: int
    lesson_title: str
    total_quizzes: int
    completed_quizzes: int
    average_score: float
    best_score: float
    mastery: str
    last_attempt: Optional[str] = None
    quizzes: List[QuizProgressOut]


@router.get("/lessons/{lesson_id}/progress", response_model=LessonProgressOut)
def lesson_progress(lesson_id: int, db: Session = Depends(get_db)):
    lesson = db.query(Lesson).filter(Lesson.id == lesson_id).first()
    if not lesson:
        raise HTTPException(status_code=404, detail="Lesson not found.")

    result = get_lesson_progress(db, lesson_id)
    if "error" in result:
        raise HTTPException(status_code=404, detail=result["error"])

    return LessonProgressOut(
        lesson_id=result["lesson_id"],
        lesson_title=result["lesson_title"],
        total_quizzes=result["total_quizzes"],
        completed_quizzes=result["completed_quizzes"],
        average_score=result["average_score"],
        best_score=result["best_score"],
        mastery=result["mastery"],
        last_attempt=result["last_attempt"],
        quizzes=[QuizProgressOut(**q) for q in result["quizzes"]],
    )


@router.get("/progress", response_model=List[LessonProgressOut])
def all_progress(db: Session = Depends(get_db)):
    results = get_all_progress(db)
    output = []
    for r in results:
        output.append(LessonProgressOut(
            lesson_id=r["lesson_id"],
            lesson_title=r["lesson_title"],
            total_quizzes=r["total_quizzes"],
            completed_quizzes=r["completed_quizzes"],
            average_score=r["average_score"],
            best_score=r["best_score"],
            mastery=r["mastery"],
            last_attempt=r["last_attempt"],
            quizzes=[QuizProgressOut(**q) for q in r["quizzes"]],
        ))
    return output
