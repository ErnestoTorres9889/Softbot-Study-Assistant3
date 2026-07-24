"""
langgraph_workflow.py — LangGraph Stateful Adaptive Learning Workflow
"""

from typing import TypedDict, List, Dict, Any, Optional
import os

class StudySessionState(TypedDict):
    lesson_id: int
    lesson_title: str
    content: str
    concepts: List[str]
    quiz_questions: List[Dict[str, Any]]
    user_answers: List[Dict[str, Any]]
    score: float
    weaknesses: List[str]
    remediation_notes: Optional[str]
    next_step: str

class AdaptiveStudyWorkflow:
    """
    LangGraph Stateful Agent Workflow managing the learning cycle:
    Analyze -> Assess -> Evaluate -> Remediate (if score < 80%) -> Complete
    """

    @staticmethod
    def build_graph():
        """
        Builds the LangGraph StateGraph if langgraph is available, else provides high-level runner.
        """
        try:
            from langgraph.graph import StateGraph, END

            workflow = StateGraph(StudySessionState)

            # Define nodes
            workflow.add_node("analyze_content", AdaptiveStudyWorkflow._node_analyze_content)
            workflow.add_node("generate_assessment", AdaptiveStudyWorkflow._node_generate_assessment)
            workflow.add_node("evaluate_performance", AdaptiveStudyWorkflow._node_evaluate_performance)
            workflow.add_node("generate_remediation", AdaptiveStudyWorkflow._node_generate_remediation)
            workflow.add_node("complete_session", AdaptiveStudyWorkflow._node_complete_session)

            # Set entry point
            workflow.set_entry_point("analyze_content")

            # Define edges
            workflow.add_edge("analyze_content", "generate_assessment")
            workflow.add_edge("generate_assessment", "evaluate_performance")

            # Conditional routing based on student performance
            workflow.add_conditional_edges(
                "evaluate_performance",
                AdaptiveStudyWorkflow._route_performance,
                {
                    "remediate": "generate_remediation",
                    "complete": "complete_session"
                }
            )

            workflow.add_edge("generate_remediation", "complete_session")
            workflow.add_edge("complete_session", END)

            return workflow.compile()
        except Exception as e:
            print(f"[LangGraph Workflow Warning] Compiled graph fallback mode active: {e}")
            return None

    @staticmethod
    def _node_analyze_content(state: StudySessionState) -> StudySessionState:
        content = state.get("content", "")
        lines = [l.strip() for l in content.splitlines() if len(l.strip()) > 15]
        state["concepts"] = lines[:4] if lines else [state.get("lesson_title", "General Topic")]
        state["next_step"] = "generate_assessment"
        return state

    @staticmethod
    def _node_generate_assessment(state: StudySessionState) -> StudySessionState:
        concepts = state.get("concepts", [])
        state["quiz_questions"] = [
            {
                "id": i + 1,
                "question": f"Key concept question on {concept[:30]}...",
                "correct_answer": f"Definition of {concept[:20]}"
            }
            for i, concept in enumerate(concepts)
        ]
        state["next_step"] = "evaluate_performance"
        return state

    @staticmethod
    def _node_evaluate_performance(state: StudySessionState) -> StudySessionState:
        user_answers = state.get("user_answers", [])
        total = max(len(state.get("quiz_questions", [])), 1)
        correct = sum(1 for ans in user_answers if ans.get("is_correct", False))
        score = (correct / total) * 100.0
        state["score"] = score
        if score < 80.0:
            state["weaknesses"] = [q["question"] for i, q in enumerate(state.get("quiz_questions", [])) if i >= correct]
        else:
            state["weaknesses"] = []
        return state

    @staticmethod
    def _route_performance(state: StudySessionState) -> str:
        return "remediate" if state.get("score", 0) < 80.0 else "complete"

    @staticmethod
    def _node_generate_remediation(state: StudySessionState) -> StudySessionState:
        weaknesses = state.get("weaknesses", [])
        state["remediation_notes"] = f"Focused review required on {len(weaknesses)} key areas: " + ", ".join(weaknesses)
        state["next_step"] = "complete_session"
        return state

    @staticmethod
    def _node_complete_session(state: StudySessionState) -> StudySessionState:
        state["next_step"] = "completed"
        return state

    @classmethod
    def execute_workflow(cls, lesson_id: int, lesson_title: str, content: str, user_answers: List[Dict[str, Any]] = None) -> StudySessionState:
        """
        Executes the full adaptive study cycle.
        """
        initial_state: StudySessionState = {
            "lesson_id": lesson_id,
            "lesson_title": lesson_title,
            "content": content,
            "concepts": [],
            "quiz_questions": [],
            "user_answers": user_answers or [],
            "score": 0.0,
            "weaknesses": [],
            "remediation_notes": None,
            "next_step": "started"
        }

        # Step 1: Analyze
        s1 = cls._node_analyze_content(initial_state)
        # Step 2: Assessment
        s2 = cls._node_generate_assessment(s1)
        # Step 3: Evaluation
        s3 = cls._node_evaluate_performance(s2)
        # Step 4: Route & Remediate if necessary
        route = cls._route_performance(s3)
        if route == "remediate":
            s4 = cls._node_generate_remediation(s3)
            final_state = cls._node_complete_session(s4)
        else:
            final_state = cls._node_complete_session(s3)

        return final_state
