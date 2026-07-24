from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey, JSON
from sqlalchemy.orm import relationship
from datetime import datetime, timezone
from app.db.database import Base


class Lesson(Base):
    __tablename__ = "lessons"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(255), nullable=False)
    raw_content = Column(Text, nullable=False)
    clean_content = Column(Text, nullable=False)
    uploaded_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    flashcards = relationship("Flashcard", back_populates="lesson", cascade="all, delete-orphan")
    quizzes    = relationship("Quiz",      back_populates="lesson", cascade="all, delete-orphan")


class Flashcard(Base):
    __tablename__ = "flashcards"

    id = Column(Integer, primary_key=True, index=True)
    lesson_id  = Column(Integer, ForeignKey("lessons.id"), nullable=False)
    question   = Column(Text, nullable=False)
    answer     = Column(Text, nullable=False)
    card_order = Column(Integer, nullable=False)

    lesson = relationship("Lesson", back_populates="flashcards")


class Quiz(Base):
    __tablename__ = "quizzes"

    id            = Column(Integer, primary_key=True, index=True)
    lesson_id     = Column(Integer, ForeignKey("lessons.id"), nullable=False)
    title         = Column(String(255), nullable=False)
    question_type = Column(String(50),  nullable=False)
    total_items   = Column(Integer, nullable=False)
    created_at    = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    lesson    = relationship("Lesson", back_populates="quizzes")
    questions = relationship("QuizQuestion", back_populates="quiz", cascade="all, delete-orphan")
    attempts  = relationship("QuizAttempt",  back_populates="quiz", cascade="all, delete-orphan")


class QuizQuestion(Base):
    __tablename__ = "quiz_questions"

    id            = Column(Integer, primary_key=True, index=True)
    quiz_id       = Column(Integer, ForeignKey("quizzes.id"), nullable=False)
    question_text = Column(Text, nullable=False)
    question_type = Column(String(50), nullable=False)
    choices       = Column(JSON, nullable=True)
    correct_answer = Column(Text, nullable=False)
    item_order    = Column(Integer, nullable=False)

    quiz = relationship("Quiz", back_populates="questions")


class QuizAttempt(Base):
    __tablename__ = "quiz_attempts"

    id       = Column(Integer, primary_key=True, index=True)
    quiz_id  = Column(Integer, ForeignKey("quizzes.id"), nullable=False)
    score    = Column(Integer, nullable=False)
    total    = Column(Integer, nullable=False)
    taken_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    quiz = relationship("Quiz", back_populates="attempts")


# ── Phase 4: Schedule Automation ──────────────────────────────────────────────

class BusySlot(Base):
    """A recurring weekly busy period the user reports, e.g. 'Monday 10:00-11:00'."""
    __tablename__ = "busy_slots"

    id         = Column(Integer, primary_key=True, index=True)
    day        = Column(String(10), nullable=False)   # "Monday", "Tuesday", ...
    start_time = Column(String(5),  nullable=False)    # "10:00" (24h HH:MM)
    end_time   = Column(String(5),  nullable=False)    # "11:00" (24h HH:MM)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))


class SchedulePreference(Base):
    """Singleton row storing the user's preferred study session length."""
    __tablename__ = "schedule_preferences"

    id                     = Column(Integer, primary_key=True, index=True)
    session_length_minutes = Column(Integer, nullable=False, default=30)
    updated_at             = Column(DateTime, default=lambda: datetime.now(timezone.utc))


class FocusedLesson(Base):
    """Singleton row tracking which lesson the user is currently focusing on."""
    __tablename__ = "focused_lesson"

    id         = Column(Integer, primary_key=True, index=True)
    lesson_id  = Column(Integer, ForeignKey("lessons.id"), nullable=True)
    updated_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    lesson = relationship("Lesson")