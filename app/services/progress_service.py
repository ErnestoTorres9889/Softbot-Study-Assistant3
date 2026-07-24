"""
progress_service.py
Computes per-lesson and overall progress from QuizAttempt data.
All derived on the fly — no additional storage needed.
"""

from typing import Dict, Any, List, Optional
from sqlalchemy.orm import Session

from app.db.models import Lesson, Quiz, QuizAttempt


def get_lesson_progress(db: Session, lesson_id: int) -> Dict[str, Any]:
    """
    Compute progress for a single lesson based on its quiz attempts.
    """
    lesson = db.query(Lesson).filter(Lesson.id == lesson_id).first()
    if not lesson:
        return {"error": "Lesson not found."}

    quizzes = (
        db.query(Quiz)
        .filter(Quiz.lesson_id == lesson_id)
        .order_by(Quiz.title)
        .all()
    )

    total_quizzes = len(quizzes)
    completed_quiz_ids: set = set()
    scores: List[float] = []
    last_attempt: Optional[str] = None

    quiz_details = []
    for quiz in quizzes:
        attempts = (
            db.query(QuizAttempt)
            .filter(QuizAttempt.quiz_id == quiz.id)
            .order_by(QuizAttempt.taken_at.desc())
            .all()
        )
        if attempts:
            completed_quiz_ids.add(quiz.id)
            best_for_quiz = max(a.score / a.total * 100 for a in attempts)
            scores.append(best_for_quiz)
            if last_attempt is None or attempts[0].taken_at.isoformat() > last_attempt:
                last_attempt = attempts[0].taken_at.isoformat()

        quiz_details.append({
            "quiz_id": quiz.id,
            "title": quiz.title,
            "total_items": quiz.total_items,
            "attempts_count": len(attempts),
            "best_score": round(best_for_quiz, 1) if attempts else None,
        })

    completed_quizzes = len(completed_quiz_ids)
    avg_score = round(sum(scores) / len(scores), 1) if scores else 0.0
    best_score = round(max(scores), 1) if scores else 0.0

    # Mastery tier based on average score
    mastery = "Not Started"
    if scores:
        if avg_score >= 90:
            mastery = "Mastered"
        elif avg_score >= 75:
            mastery = "Advanced"
        elif avg_score >= 60:
            mastery = "Intermediate"
        else:
            mastery = "Beginner"

    return {
        "lesson_id": lesson_id,
        "lesson_title": lesson.title,
        "total_quizzes": total_quizzes,
        "completed_quizzes": completed_quizzes,
        "average_score": avg_score,
        "best_score": best_score,
        "mastery": mastery,
        "last_attempt": last_attempt,
        "quizzes": quiz_details,
    }


def get_all_progress(db: Session) -> List[Dict[str, Any]]:
    """Compute progress for every lesson that has quizzes."""
    lessons = db.query(Lesson).order_by(Lesson.uploaded_at.desc()).all()
    results = []
    for lesson in lessons:
        progress = get_lesson_progress(db, lesson.id)
        if "error" not in progress:
            results.append(progress)
    return results
