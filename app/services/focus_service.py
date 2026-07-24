"""
focus_service.py
Orchestrates auto-generation of flashcards and quizzes when a lesson is focused.
"""

from datetime import datetime, timezone
from typing import Dict, Any
from sqlalchemy.orm import Session

from app.db.models import Lesson, Flashcard, Quiz, QuizQuestion, FocusedLesson
from app.services.flashcard_generator import generate_flashcards
from app.services.quiz_generator import generate_quiz, partition_flashcards


def auto_generate_for_lesson(db: Session, lesson_id: int) -> Dict[str, Any]:
    """
    Auto-generate flashcards (if missing) and quizzes for a lesson.
    Existing quizzes are replaced to keep in sync with current flashcard set.

    Returns a summary dict.
    """
    lesson = db.query(Lesson).filter(Lesson.id == lesson_id).first()
    if not lesson:
        return {"error": "Lesson not found."}

    # 1. Generate flashcards if none exist
    cards = db.query(Flashcard).filter(Flashcard.lesson_id == lesson_id).all()
    if not cards:
        pairs = generate_flashcards(lesson.clean_content)
        if not pairs:
            return {
                "error": "No flashcards could be generated. Ensure the lesson has clear section headings.",
                "flashcards": 0,
                "quizzes": 0,
            }
        for order, (question, answer) in enumerate(pairs):
            db.add(Flashcard(
                lesson_id=lesson_id,
                question=question,
                answer=answer,
                card_order=order,
            ))
        db.flush()
        cards = db.query(Flashcard).filter(Flashcard.lesson_id == lesson_id).all()

    fc_count = len(cards)
    if fc_count < 4:
        return {
            "error": f"Need at least 4 lesson sections to generate quizzes. Found {fc_count}.",
            "flashcards": fc_count,
            "quizzes": 0,
        }

    # 2. Delete existing quizzes for this lesson (cascades to questions + attempts)
    db.query(Quiz).filter(Quiz.lesson_id == lesson_id).delete()
    db.flush()

    # 3. Build flashcard dicts for the generator
    fc_dicts = [
        {"id": c.id, "question": c.question, "answer": c.answer, "card_order": c.card_order}
        for c in cards
    ]

    # 4. Partition and generate quizzes
    groups = partition_flashcards(fc_dicts)
    quizzes_created = 0

    for i, group in enumerate(groups):
        try:
            title, qtype, questions = generate_quiz(group, quiz_number=i + 1)
            quiz = Quiz(
                lesson_id=lesson_id,
                title=title,
                question_type=qtype,
                total_items=len(questions),
            )
            db.add(quiz)
            db.flush()
            for q in questions:
                db.add(QuizQuestion(
                    quiz_id=quiz.id,
                    question_text=q["question_text"],
                    question_type=q["question_type"],
                    choices=q["choices"],
                    correct_answer=q["correct_answer"],
                    item_order=q["item_order"],
                ))
            quizzes_created += 1
        except ValueError:
            continue

    db.commit()

    return {
        "flashcards": fc_count,
        "quizzes": quizzes_created,
    }


def set_focused_lesson(db: Session, lesson_id: int) -> Dict[str, Any]:
    """Set the focused lesson and auto-generate content."""
    row = db.query(FocusedLesson).first()
    if not row:
        row = FocusedLesson()
        db.add(row)

    row.lesson_id = lesson_id
    row.updated_at = datetime.now(timezone.utc)
    db.flush()

    result = auto_generate_for_lesson(db, lesson_id)
    return result


def clear_focus(db: Session):
    """Clear the focused lesson without deleting content."""
    row = db.query(FocusedLesson).first()
    if row:
        row.lesson_id = None
        row.updated_at = datetime.now(timezone.utc)
        db.commit()


def get_focused_lesson(db: Session):
    """Return the currently focused lesson or None."""
    row = db.query(FocusedLesson).first()
    if row and row.lesson_id:
        lesson = db.query(Lesson).filter(Lesson.id == row.lesson_id).first()
        return lesson
    return None
