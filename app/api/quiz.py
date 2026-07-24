"""
api/quiz.py
Endpoints:
  POST   /api/lessons/{id}/generate-quiz          → generate a new quiz
  GET    /api/lessons/{id}/quizzes                → list all quizzes for lesson
  GET    /api/quizzes/{quiz_id}                   → get quiz + questions
  POST   /api/quizzes/{quiz_id}/submit            → submit answers, get score
  GET    /api/quizzes/{quiz_id}/attempts          → list past attempts
  DELETE /api/quizzes/{quiz_id}                   → delete a quiz
"""

from fastapi import APIRouter, HTTPException, Depends
from sqlalchemy.orm import Session
from typing import List, Optional
from pydantic import BaseModel
from datetime import datetime

from app.db.database import get_db
from app.db.models import Lesson, Flashcard, Quiz, QuizQuestion, QuizAttempt
from app.services.quiz_generator import generate_quiz
from app.services.flashcard_generator import generate_flashcards

router = APIRouter()


# ── Schemas ───────────────────────────────────────────────────────────────────

class QuizSummary(BaseModel):
    id: int
    lesson_id: int
    title: str
    question_type: str
    total_items: int
    created_at: datetime

    class Config:
        from_attributes = True


class QuestionOut(BaseModel):
    id: int
    question_text: str
    question_type: str
    choices: Optional[List[str]]
    item_order: int

    class Config:
        from_attributes = True


class QuizDetail(BaseModel):
    id: int
    lesson_id: int
    title: str
    question_type: str
    total_items: int
    created_at: datetime
    questions: List[QuestionOut]

    class Config:
        from_attributes = True


class AnswerIn(BaseModel):
    question_id: int
    answer: str


class SubmitIn(BaseModel):
    answers: List[AnswerIn]


class AnswerResult(BaseModel):
    question_id: int
    question_text: str
    your_answer: str
    correct_answer: str
    is_correct: bool


class SubmitResult(BaseModel):
    quiz_id: int
    score: int
    total: int
    percentage: float
    results: List[AnswerResult]


class AttemptOut(BaseModel):
    id: int
    quiz_id: int
    score: int
    total: int
    taken_at: datetime

    class Config:
        from_attributes = True


class GenerateResponse(BaseModel):
    message: str
    quiz_id: int
    title: str
    total_items: int


# ── Helpers ───────────────────────────────────────────────────────────────────

def _ensure_flashcards(lesson: Lesson, db: Session) -> List[Flashcard]:
    """Auto-generate flashcards if none exist yet."""
    cards = db.query(Flashcard).filter(Flashcard.lesson_id == lesson.id).all()
    if cards:
        return cards

    pairs = generate_flashcards(lesson.clean_content)
    if not pairs:
        raise HTTPException(
            status_code=422,
            detail="Cannot generate quiz — lesson has no recognizable sections. "
                   "Add clear headings to your lesson file.",
        )
    for order, (question, answer) in enumerate(pairs):
        db.add(Flashcard(
            lesson_id=lesson.id,
            question=question,
            answer=answer,
            card_order=order,
        ))
    db.commit()
    return db.query(Flashcard).filter(Flashcard.lesson_id == lesson.id).all()


# ── Endpoints ─────────────────────────────────────────────────────────────────

@router.post("/lessons/{lesson_id}/generate-quiz", response_model=GenerateResponse)
def generate(lesson_id: int, db: Session = Depends(get_db)):
    lesson = db.query(Lesson).filter(Lesson.id == lesson_id).first()
    if not lesson:
        raise HTTPException(status_code=404, detail="Lesson not found.")

    flashcards = _ensure_flashcards(lesson, db)

    if len(flashcards) < 4:
        raise HTTPException(
            status_code=422,
            detail=f"Need at least 4 lesson sections to generate a quiz. Found {len(flashcards)}.",
        )

    # Determine quiz number (how many quizzes already exist for this lesson)
    quiz_count = db.query(Quiz).filter(Quiz.lesson_id == lesson_id).count()
    quiz_number = quiz_count + 1

    # Build flashcard dicts for the generator
    fc_dicts = [
        {"id": fc.id, "question": fc.question, "answer": fc.answer, "card_order": fc.card_order}
        for fc in flashcards
    ]

    title, qtype, questions = generate_quiz(fc_dicts, quiz_number)

    quiz = Quiz(
        lesson_id=lesson_id,
        title=title,
        question_type=qtype,
        total_items=len(questions),
    )
    db.add(quiz)
    db.flush()  # get quiz.id before adding questions

    for q in questions:
        db.add(QuizQuestion(
            quiz_id=quiz.id,
            question_text=q["question_text"],
            question_type=q["question_type"],
            choices=q["choices"],
            correct_answer=q["correct_answer"],
            item_order=q["item_order"],
        ))

    db.commit()
    db.refresh(quiz)

    return GenerateResponse(
        message="Quiz generated successfully.",
        quiz_id=quiz.id,
        title=quiz.title,
        total_items=quiz.total_items,
    )


@router.get("/lessons/{lesson_id}/quizzes", response_model=List[QuizSummary])
def list_quizzes(lesson_id: int, db: Session = Depends(get_db)):
    lesson = db.query(Lesson).filter(Lesson.id == lesson_id).first()
    if not lesson:
        raise HTTPException(status_code=404, detail="Lesson not found.")
    return db.query(Quiz).filter(Quiz.lesson_id == lesson_id).order_by(Quiz.created_at.desc()).all()


@router.get("/quizzes/{quiz_id}", response_model=QuizDetail)
def get_quiz(quiz_id: int, db: Session = Depends(get_db)):
    quiz = db.query(Quiz).filter(Quiz.id == quiz_id).first()
    if not quiz:
        raise HTTPException(status_code=404, detail="Quiz not found.")
    return quiz


@router.post("/quizzes/{quiz_id}/submit", response_model=SubmitResult)
def submit_quiz(quiz_id: int, body: SubmitIn, db: Session = Depends(get_db)):
    quiz = db.query(Quiz).filter(Quiz.id == quiz_id).first()
    if not quiz:
        raise HTTPException(status_code=404, detail="Quiz not found.")

    questions = {q.id: q for q in quiz.questions}
    results   = []
    score     = 0

    for ans in body.answers:
        q = questions.get(ans.question_id)
        if not q:
            continue

        user_ans    = ans.answer.strip()
        correct     = q.correct_answer.strip()

        # Identification: case-insensitive, partial match allowed
        if q.question_type == "identification":
            is_correct = user_ans.lower() == correct.lower() or \
                         correct.lower() in user_ans.lower() or \
                         user_ans.lower() in correct.lower()
        else:
            is_correct = user_ans.lower() == correct.lower()

        if is_correct:
            score += 1

        results.append(AnswerResult(
            question_id=q.id,
            question_text=q.question_text,
            your_answer=user_ans,
            correct_answer=correct,
            is_correct=is_correct,
        ))

    total = len(results)
    pct   = round((score / total) * 100, 1) if total else 0.0

    # Save attempt for progress tracking (Phase 4)
    db.add(QuizAttempt(quiz_id=quiz_id, score=score, total=total))
    db.commit()

    return SubmitResult(
        quiz_id=quiz_id,
        score=score,
        total=total,
        percentage=pct,
        results=results,
    )


@router.get("/quizzes/{quiz_id}/attempts", response_model=List[AttemptOut])
def get_attempts(quiz_id: int, db: Session = Depends(get_db)):
    quiz = db.query(Quiz).filter(Quiz.id == quiz_id).first()
    if not quiz:
        raise HTTPException(status_code=404, detail="Quiz not found.")
    return db.query(QuizAttempt).filter(QuizAttempt.quiz_id == quiz_id)\
             .order_by(QuizAttempt.taken_at.desc()).all()


@router.delete("/quizzes/{quiz_id}")
def delete_quiz(quiz_id: int, db: Session = Depends(get_db)):
    quiz = db.query(Quiz).filter(Quiz.id == quiz_id).first()
    if not quiz:
        raise HTTPException(status_code=404, detail="Quiz not found.")
    db.delete(quiz)
    db.commit()
    return {"message": f"Quiz '{quiz.title}' deleted."}