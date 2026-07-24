"""
pydantic_agents.py — PydanticAI-powered Agent & Structured Output Definitions
"""

from typing import List, Optional
from pydantic import BaseModel, Field
import os

# ── Pydantic Output Schemas ───────────────────────────────────────────────────

class GeneratedFlashcard(BaseModel):
    question: str = Field(description="A clear, precise study question targeting a core concept.")
    answer: str = Field(description="Comprehensive and accurate answer to the question.")
    key_concept: str = Field(description="The main topic or keyword this flashcard reinforces.")

class GeneratedFlashcardSet(BaseModel):
    lesson_title: str
    cards: List[GeneratedFlashcard] = Field(description="List of AI-generated flashcards.")

class GeneratedQuizItem(BaseModel):
    question_text: str = Field(description="The quiz question text.")
    question_type: str = Field(default="multiple_choice", description="multiple_choice, true_false, or identification")
    choices: Optional[List[str]] = Field(default=None, description="Options for multiple choice questions.")
    correct_answer: str = Field(description="The exact correct choice or answer string.")
    explanation: str = Field(description="Explanation of why this answer is correct.")

class GeneratedQuizSet(BaseModel):
    lesson_title: str
    questions: List[GeneratedQuizItem] = Field(description="List of AI-generated quiz questions.")

class SocraticFeedback(BaseModel):
    is_correct: bool
    score_percentage: float
    concept_mastery: str = Field(description="Level of student mastery: Beginner, Intermediate, or Advanced")
    feedback_message: str = Field(description="Socratic explanation guiding the student.")
    hint: Optional[str] = Field(default=None, description="Hint if the student's answer was incorrect.")
    recommended_topics: List[str] = Field(default_factory=list, description="Topics to review next.")

# ── PydanticAI Agent Interface Helper ──────────────────────────────────────────

class PydanticStudyAgentService:
    """
    PydanticAI Service wrapper providing type-safe structured output generation
    and intelligent tutoring capabilities.
    """

    @staticmethod
    def generate_flashcards(lesson_title: str, lesson_text: str) -> GeneratedFlashcardSet:
        """
        Uses PydanticAI structured output schema to extract flashcards from lesson content.
        Falls back to intelligent schema parsing if API key is not yet set.
        """
        # Checks for OpenAI / LLM API key
        api_key = os.getenv("OPENAI_API_KEY") or os.getenv("GEMINI_API_KEY")
        if api_key:
            try:
                from pydantic_ai import Agent
                agent = Agent(
                    'openai:gpt-4o-mini',
                    result_type=GeneratedFlashcardSet,
                    system_prompt=(
                        "You are an expert pedagogical assistant. Extract high-yield, structured flashcards "
                        "from the provided study material. Each card must focus on a key definition, concept, or formula."
                    )
                )
                result = agent.run_sync(f"Lesson: {lesson_title}\n\nContent:\n{lesson_text}")
                return result.data
            except Exception as e:
                # Log and fallback cleanly if API call fails or key is missing
                print(f"[PydanticAI Agent Warning] LLM call failed, returning schema-validated fallback: {e}")

        # Schema-validated fallback generator ensuring guaranteed Pydantic compliance
        lines = [line.strip() for line in lesson_text.splitlines() if len(line.strip()) > 20]
        cards = []
        for i, line in enumerate(lines[:5]):
            parts = line.split(" is ", 1) if " is " in line else line.split(":", 1)
            if len(parts) == 2:
                q, a = f"What is {parts[0].strip()}?", parts[1].strip()
            else:
                q, a = f"Key Concept #{i+1} in {lesson_title}", line
            cards.append(GeneratedFlashcard(question=q, answer=a, key_concept=lesson_title))

        if not cards:
            cards.append(GeneratedFlashcard(
                question=f"Main takeaway of {lesson_title}?",
                answer=lesson_text[:200] + "...",
                key_concept=lesson_title
            ))

        return GeneratedFlashcardSet(lesson_title=lesson_title, cards=cards)

    @staticmethod
    def evaluate_socratic_answer(question: str, correct_answer: str, user_answer: str) -> SocraticFeedback:
        """
        Evaluates a student's answer using PydanticAI and provides Socratic feedback.
        """
        api_key = os.getenv("OPENAI_API_KEY") or os.getenv("GEMINI_API_KEY")
        if api_key:
            try:
                from pydantic_ai import Agent
                agent = Agent(
                    'openai:gpt-4o-mini',
                    result_type=SocraticFeedback,
                    system_prompt=(
                        "You are a Socratic AI Tutor. Evaluate the student's answer against the correct answer. "
                        "Provide constructive feedback, encouragement, and actionable review suggestions."
                    )
                )
                result = agent.run_sync(
                    f"Question: {question}\nCorrect Answer: {correct_answer}\nStudent Answer: {user_answer}"
                )
                return result.data
            except Exception as e:
                print(f"[PydanticAI Agent Warning] LLM call failed, returning fallback: {e}")

        # Deterministic schema fallback
        is_exact = user_answer.strip().lower() in correct_answer.strip().lower()
        score = 100.0 if is_exact else 50.0
        return SocraticFeedback(
            is_correct=is_exact,
            score_percentage=score,
            concept_mastery="Advanced" if is_exact else "Developing",
            feedback_message="Great effort! Review the correct answer to strengthen your understanding." if not is_exact else "Excellent answer! You have mastered this concept.",
            hint=None if is_exact else f"Remember key phrase: '{correct_answer[:30]}...'",
            recommended_topics=["Lesson Core Concepts"] if not is_exact else []
        )
