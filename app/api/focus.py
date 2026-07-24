"""
api/focus.py
Endpoints:
  GET    /api/focus       → get currently focused lesson
  PUT    /api/focus       → set focused lesson + auto-generate content
  DELETE /api/focus       → clear focus
"""

from fastapi import APIRouter, HTTPException, Depends
from sqlalchemy.orm import Session
from typing import Optional
from pydantic import BaseModel
from datetime import datetime

from app.db.database import get_db
from app.db.models import FocusedLesson, Lesson
from app.services.focus_service import set_focused_lesson, clear_focus, get_focused_lesson

router = APIRouter()


class FocusOut(BaseModel):
    lesson_id: Optional[int] = None
    lesson_title: Optional[str] = None
    updated_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class FocusSetIn(BaseModel):
    lesson_id: int


class FocusSetOut(BaseModel):
    message: str
    lesson_id: int
    lesson_title: str
    flashcards: int
    quizzes: int


@router.get("/focus", response_model=FocusOut)
def get_focus(db: Session = Depends(get_db)):
    lesson = get_focused_lesson(db)
    if lesson:
        return FocusOut(lesson_id=lesson.id, lesson_title=lesson.title)
    return FocusOut(lesson_id=None, lesson_title=None)


@router.put("/focus", response_model=FocusSetOut)
def set_focus(body: FocusSetIn, db: Session = Depends(get_db)):
    lesson = db.query(Lesson).filter(Lesson.id == body.lesson_id).first()
    if not lesson:
        raise HTTPException(status_code=404, detail="Lesson not found.")

    result = set_focused_lesson(db, body.lesson_id)

    if "error" in result:
        raise HTTPException(status_code=422, detail=result["error"])

    return FocusSetOut(
        message="Focus set successfully. Content auto-generated.",
        lesson_id=lesson.id,
        lesson_title=lesson.title,
        flashcards=result["flashcards"],
        quizzes=result["quizzes"],
    )


@router.delete("/focus")
def remove_focus(db: Session = Depends(get_db)):
    clear_focus(db)
    return {"message": "Focus cleared."}
