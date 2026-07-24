"""
api/flashcard.py
Endpoints:
  POST   /api/lessons/{id}/generate-flashcards  → generate & store cards
  GET    /api/lessons/{id}/flashcards            → list all cards for lesson
  DELETE /api/lessons/{id}/flashcards            → clear all cards for lesson
"""

from fastapi import APIRouter, HTTPException, Depends
from sqlalchemy.orm import Session
from typing import List
from pydantic import BaseModel

from app.db.database import get_db
from app.db.models import Lesson, Flashcard
from app.services.flashcard_generator import generate_flashcards

router = APIRouter()


# ── Schemas ───────────────────────────────────────────────────────────────────

class FlashcardOut(BaseModel):
    id: int
    lesson_id: int
    question: str
    answer: str
    card_order: int

    class Config:
        from_attributes = True


class GenerateResponse(BaseModel):
    message: str
    lesson_id: int
    total_cards: int


# ── Endpoints ─────────────────────────────────────────────────────────────────

@router.post("/lessons/{lesson_id}/generate-flashcards", response_model=GenerateResponse)
def generate(lesson_id: int, db: Session = Depends(get_db)):
    lesson = db.query(Lesson).filter(Lesson.id == lesson_id).first()
    if not lesson:
        raise HTTPException(status_code=404, detail="Lesson not found.")

    # Delete existing cards for this lesson before regenerating
    db.query(Flashcard).filter(Flashcard.lesson_id == lesson_id).delete()

    pairs = generate_flashcards(lesson.clean_content)

    if not pairs:
        raise HTTPException(
            status_code=422,
            detail="No flashcards could be generated. Make sure your lesson has clear section headings.",
        )

    for order, (question, answer) in enumerate(pairs):
        card = Flashcard(
            lesson_id=lesson_id,
            question=question,
            answer=answer,
            card_order=order,
        )
        db.add(card)

    db.commit()

    return GenerateResponse(
        message="Flashcards generated successfully.",
        lesson_id=lesson_id,
        total_cards=len(pairs),
    )


@router.get("/lessons/{lesson_id}/flashcards", response_model=List[FlashcardOut])
def get_flashcards(lesson_id: int, db: Session = Depends(get_db)):
    lesson = db.query(Lesson).filter(Lesson.id == lesson_id).first()
    if not lesson:
        raise HTTPException(status_code=404, detail="Lesson not found.")

    cards = (
        db.query(Flashcard)
        .filter(Flashcard.lesson_id == lesson_id)
        .order_by(Flashcard.card_order)
        .all()
    )
    return cards


@router.delete("/lessons/{lesson_id}/flashcards")
def clear_flashcards(lesson_id: int, db: Session = Depends(get_db)):
    lesson = db.query(Lesson).filter(Lesson.id == lesson_id).first()
    if not lesson:
        raise HTTPException(status_code=404, detail="Lesson not found.")

    deleted = db.query(Flashcard).filter(Flashcard.lesson_id == lesson_id).delete()
    db.commit()
    return {"message": f"{deleted} flashcard(s) cleared for lesson '{lesson.title}'."}