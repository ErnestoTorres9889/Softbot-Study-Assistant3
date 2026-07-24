"""
flashcard_generator.py
Rule-based flashcard generation from cleaned lesson text.
No AI used. Pure string/regex logic only.

Strategy:
  - Split content on "section headings"
  - A heading is a short line (≤ 80 chars) that looks like a label:
      "1. WHY DATA STRUCTURES MATTER"
      "A. LINEAR DATA STRUCTURES"
      "DEFINITION"
      "LESSON: Introduction to Python"
  - Everything between two headings = the answer body for the first heading
  - Sections with no usable body are skipped
"""

import re
from typing import List, Tuple


# A heading line must:
#   - Be 80 chars or fewer
#   - Match one of these patterns:
#       "1. TITLE"  /  "A. TITLE"  /  "TITLE:"  /  "ALL CAPS TITLE"
#       "LESSON: ..."  /  numbered like "1) TITLE"
_HEADING_RE = re.compile(
    r"""^(
        \d+[\.\)]\s+\S.{0,70}       |   # "1. Something"  or "1) Something"
        [A-Z][\.\)]\s+\S.{0,70}     |   # "A. Something"
        [A-Z][A-Z\s\:\-]{2,79}          # "ALL CAPS LABEL" or "LESSON: X"
    )$""",
    re.VERBOSE,
)


def _is_heading(line: str) -> bool:
    stripped = line.strip()
    if not stripped or len(stripped) > 80:
        return False
    return bool(_HEADING_RE.match(stripped))


def _clean_body(lines: List[str]) -> str:
    """Join body lines, strip excess blank lines, return clean answer text."""
    text = "\n".join(lines).strip()
    # Collapse 3+ blank lines to 2
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text


def generate_flashcards(clean_content: str) -> List[Tuple[str, str]]:
    """
    Parse cleaned lesson text and return a list of (question, answer) tuples.
    Each tuple = one flashcard.
    question = the heading line
    answer   = the body text under that heading
    """
    lines = clean_content.split("\n")

    cards: List[Tuple[str, str]] = []
    current_heading: str | None = None
    current_body: List[str] = []

    def flush():
        """Save current heading+body as a card if body has real content."""
        if current_heading is None:
            return
        body = _clean_body(current_body)
        if body:
            cards.append((current_heading.strip(), body))

    for line in lines:
        if _is_heading(line):
            flush()
            current_heading = line
            current_body = []
        else:
            if current_heading is not None:
                current_body.append(line)

    flush()  # don't forget the last section

    return cards