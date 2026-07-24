"""
quiz_generator.py
Rule-based quiz generation from flashcard data.
No AI used — pure logic only.

Flashcard structure (from flashcard_generator.py):
  question = section heading  e.g. "4. KEY CONCEPTS"
  answer   = full body text under that heading

Question types:
  Multiple Choice  → "Which of the following ... {topic}?" + 4 choices
  True or False    → "{topic statement}: {real fact}" → True/False
  Identification   → "What is/are ... {topic}?" (no choices, short-answer)

Ordering: all MC → all T/F → all ID (grouped, never shuffled)
Item count: min(10, num_cards), scales down for small lessons.
"""

import re
import random
from typing import List, Tuple, Dict, Any, Optional


# ── Heading → topic phrase ─────────────────────────────────────────────────────

_KNOWN_ACRONYMS = {"DP", "AI", "LCS", "LIS", "DNA", "API", "CPU", "OOP"}


def _title_case(text: str) -> str:
    """
    Title-case a heading regardless of its original casing.
    Keeps small stop-words lowercase (except at position 0).
    Preserves only well-known acronyms (DP, AI, ...) in uppercase;
    everything else (including ALL-CAPS section words) is title-cased normally.
    """
    stop = {"a", "an", "the", "of", "in", "on", "at", "to", "and", "or", "for", "with"}
    words = text.split()
    result = []
    for i, w in enumerate(words):
        core = w.strip("()")
        if core.upper() in _KNOWN_ACRONYMS:
            result.append(w.upper())
        elif i > 0 and core.lower() in stop:
            result.append(w.lower())
        else:
            result.append(w[:1].upper() + w[1:].lower() if w else w)
    return " ".join(result)


def _clean_heading(heading: str) -> str:
    """Strip leading numbering: '12. ADVANTAGES' → 'ADVANTAGES'."""
    return re.sub(r"^\d+[\.\)]\s*", "", heading).strip()


# Order matters: more specific patterns MUST come before substrings they contain
# (e.g. "disadvantage" before "advantage", since "advantage" is a substring of it).
_TOPIC_RULES: List[Tuple[str, str]] = [
    (r"disadvantage|limitat|drawback",     "disadvantage of {h}"),
    (r"advantage|benefit",                 "advantage of {h}"),
    (r"definition",                        "definition of {h}"),
    (r"objective|goal",                    "learning objective for {h}"),
    (r"application|use.?case",             "real-world application of {h}"),
    (r"mistake|error|pitfall",             "common mistake related to {h}"),
    (r"best.?practice|tip",                "best practice for {h}"),
    (r"characteristic|featur",             "characteristic of {h}"),
    (r"concept|terminolog",                "key concept in {h}"),
    (r"step|process|procedure",            "step involved in {h}"),
    (r"takeaway|key.?point",                "key takeaway from {h}"),
    (r"problem|challenge",                 "example related to {h}"),
    (r"example|illustrat",                 "example of {h}"),
    (r"comparison|\bvs\b|differen",        "difference described in {h}"),
    (r"complexity|time|space",             "fact about the complexity in {h}"),
    (r"type|kind|categor|class",           "type covered under {h}"),
    (r"component|part|element",            "component of {h}"),
]

_DEFAULT_TOPIC = "fact covered under {h}"


def _heading_to_topic(heading: str) -> str:
    """
    Convert a raw heading into a topic phrase used inside MC question templates.
    e.g. '13. DISADVANTAGES' → 'disadvantage of Dynamic Programming' style phrase.
    Always fills in {h} — MC questions need the topic explicitly named since
    there's no surrounding context (unlike T/F or ID where the heading stands alone).
    """
    clean  = _clean_heading(heading)
    lower  = clean.lower()
    pretty = _title_case(clean)

    for pattern, template in _TOPIC_RULES:
        if re.search(pattern, lower):
            topic_word = template.split(" of ")[0].split(" in ")[0].split(" for ")[0].split(" related")[0]
            simplified_heading = re.sub(r"[^a-z]", "", lower)
            simplified_topic   = re.sub(r"[^a-z]", "", topic_word.lower())
            if simplified_topic.rstrip("s") in simplified_heading or simplified_heading in simplified_topic:
                return template.replace("{h}", "this lesson")
            return template.replace("{h}", pretty)

    return _DEFAULT_TOPIC.replace("{h}", pretty)


def _mc_stem(heading: str) -> str:
    """Build the Multiple Choice question stem, with correct a/an article."""
    topic = _heading_to_topic(heading)
    first_word = topic.split()[0].lower() if topic else ""
    article = "an" if first_word[:1] in "aeiou" else "a"

    if topic.startswith(("fact ", "key ", "difference ", "example related")):
        return f"Which of the following is {article if first_word in ('example',) else 'the'} {topic}?"
    return f"Which of the following is {article} {topic}?"


def _id_stem(heading: str) -> str:
    """Build the Identification question stem (no choices, so phrase as a direct question)."""
    clean  = _clean_heading(heading)
    pretty = _title_case(clean)
    lower  = clean.lower()

    def topic_or_lesson(simplified_word: str, full_template: str) -> str:
        """Use 'this lesson' if heading is just the topic word itself; else include heading name."""
        simplified_heading = re.sub(r"[^a-z]", "", lower)
        simplified_word     = re.sub(r"[^a-z]", "", simplified_word.lower())
        if simplified_word.rstrip("s") in simplified_heading or simplified_heading in simplified_word:
            return full_template.format(h="this lesson")
        return full_template.format(h=pretty)

    if re.search(r"definition", lower):
        return f"What is the definition of {pretty}?"
    if re.search(r"disadvantage|limitat", lower):
        return topic_or_lesson("disadvantage", "Name one disadvantage from {h}.")
    if re.search(r"advantage|benefit", lower):
        return topic_or_lesson("advantage", "Name one advantage from {h}.")
    if re.search(r"application|use.?case", lower):
        return topic_or_lesson("application", "Name one real-world application from {h}.")
    if re.search(r"step|process|procedure", lower):
        return f"Describe one step in {pretty}."
    if re.search(r"characteristic|featur", lower):
        return topic_or_lesson("characteristic", "State one characteristic of {h}.")
    if re.search(r"concept|terminolog", lower):
        return f"Name one key concept from {pretty}."
    if re.search(r"mistake|error|pitfall", lower):
        return topic_or_lesson("mistake", "Name one common mistake from {h}.")
    if re.search(r"best.?practice|tip", lower):
        return topic_or_lesson("practice", "State one best practice from {h}.")
    return f"State one key fact from {pretty}."


def _tf_stem(heading: str) -> str:
    """Build the True/False statement prefix (topic phrased as a label, not a question)."""
    clean  = _clean_heading(heading)
    pretty = _title_case(clean)
    return pretty


# ── Sub-label detector ────────────────────────────────────────────────────────

_SUBLABEL_RE = re.compile(
    r"""^(
        step\s*\d+   | definition | example[s]?   | note[s]?  |
        characteristics? | summary | overview | introduction | conclusion
    )$""",
    re.IGNORECASE | re.VERBOSE,
)


def _is_sublabel(line: str) -> bool:
    s = line.strip()
    if len(s) < 4:
        return True
    if _SUBLABEL_RE.match(s):
        return True
    if re.match(r"^[A-Z][a-z]+:?\s*$", s):
        return True
    return False


# ── Text helpers ──────────────────────────────────────────────────────────────

def _first_real_fact(text: str) -> str:
    """Return the first genuine fact line, skipping sub-labels and very short lines."""
    fallback: Optional[str] = None
    for line in text.split("\n"):
        line = line.strip().lstrip("-•* ").strip()
        if not line:
            continue
        if fallback is None:
            fallback = line
        if not _is_sublabel(line) and len(line) >= 10:
            return line
    return (fallback or text.strip())[:120]


def _truncate(text: str, length: int = 110) -> str:
    text = text.strip()
    return text if len(text) <= length else text[:length].rstrip() + "…"


# ── Question builders ─────────────────────────────────────────────────────────

def _make_mc(card: Dict, all_cards: List[Dict]) -> Dict[str, Any]:
    stem    = _mc_stem(card["question"])
    correct = _truncate(_first_real_fact(card["answer"]))

    others = [c for c in all_cards if c["id"] != card["id"]]
    random.shuffle(others)

    distractors: List[str] = []
    for other in others:
        fact = _truncate(_first_real_fact(other["answer"]))
        if fact and fact != correct and fact not in distractors:
            distractors.append(fact)
        if len(distractors) == 3:
            break
    while len(distractors) < 3:
        distractors.append("None of the above")

    choices = distractors + [correct]
    random.shuffle(choices)

    return {
        "question_text":  stem,
        "question_type":  "multiple_choice",
        "choices":        choices,
        "correct_answer": correct,
    }


def _make_tf(card: Dict, all_cards: List[Dict], force_true: Optional[bool] = None) -> Dict[str, Any]:
    is_true  = force_true if force_true is not None else random.choice([True, False])
    label    = _tf_stem(card["question"])
    own_fact = _truncate(_first_real_fact(card["answer"]))

    if is_true:
        statement = f"{label}: {own_fact}"
        correct   = "True"
    else:
        others = [c for c in all_cards if c["id"] != card["id"]]
        if others:
            swap       = random.choice(others)
            wrong_fact = _truncate(_first_real_fact(swap["answer"]))
            attempts   = 0
            while wrong_fact == own_fact and attempts < 5:
                swap       = random.choice(others)
                wrong_fact = _truncate(_first_real_fact(swap["answer"]))
                attempts  += 1
            statement = f"{label}: {wrong_fact}"
            correct   = "False"
        else:
            statement = f"{label}: {own_fact}"
            correct   = "True"

    return {
        "question_text":  statement,
        "question_type":  "true_false",
        "choices":        ["True", "False"],
        "correct_answer": correct,
    }


def _make_id(card: Dict) -> Dict[str, Any]:
    stem   = _id_stem(card["question"])
    answer = _truncate(_first_real_fact(card["answer"]))
    return {
        "question_text":  stem,
        "question_type":  "identification",
        "choices":        None,
        "correct_answer": answer,
    }


# ── Count splitter ────────────────────────────────────────────────────────────

def _split_counts(total: int, n_types: int = 3) -> List[int]:
    base      = [1] * n_types
    remaining = total - n_types
    for _ in range(remaining):
        base[random.randint(0, n_types - 1)] += 1
    return base


# ── Card picker ───────────────────────────────────────────────────────────────

def _pick(n: int, cards: List[Dict], used_ids: set) -> List[Dict]:
    pool = [c for c in cards if c["id"] not in used_ids]
    if len(pool) < n:
        pool = cards
    chosen = random.sample(pool, min(n, len(pool)))
    for c in chosen:
        used_ids.add(c["id"])
    return chosen


# ── Partitioning for multi-quiz generation ────────────────────────────────────

def partition_flashcards(
    flashcards: List[Dict],
    cards_per_quiz: int = 5,
    max_quizzes: int = 5,
) -> List[List[Dict]]:
    """
    Partition flashcards into groups for multi-quiz generation.
    Each group becomes its own quiz (used by focus_service.py when a lesson
    is focused — auto-generates several smaller quizzes instead of one big one).

    Rules:
    - Minimum 4 flashcards total (quiz generator requirement)
    - Each group has at least 4 cards
    - Target ~cards_per_quiz cards per group
    - Capped at max_quizzes groups
    - Groups that would end up with < 4 cards are not created (merged away)

    Returns a list of card groups.
    """
    total = len(flashcards)
    if total < 4:
        return [flashcards]

    num_quizzes = max(1, min(max_quizzes, total // cards_per_quiz))

    # Ensure every quiz has at least 4 cards
    while total / num_quizzes < 4 and num_quizzes > 1:
        num_quizzes -= 1

    groups: List[List[Dict]] = []
    cards_copy = list(flashcards)
    group_size = (total + num_quizzes - 1) // num_quizzes  # ceil division

    for i in range(0, total, group_size):
        chunk = cards_copy[i:i + group_size]
        if len(chunk) >= 4:
            groups.append(chunk)

    if not groups:
        groups = [cards_copy]

    return groups


# ── Main entry point ──────────────────────────────────────────────────────────

def generate_quiz(
    flashcards: List[Dict],
    quiz_number: int = 1,
) -> Tuple[str, str, List[Dict[str, Any]]]:
    """
    Total items  = min(10, num_cards)  — scales down for small lessons.
    Question order = all MC → all T/F → all ID (grouped, not shuffled).
    Type counts  = randomly distributed each time (min 1 each type).
    """
    if len(flashcards) < 4:
        raise ValueError("Need at least 4 flashcards to generate a quiz.")

    cards = list(flashcards)
    random.shuffle(cards)

    total = max(3, min(10, len(cards)))
    mc_count, tf_count, id_count = _split_counts(total, n_types=3)

    used_ids:  set = set()
    questions: List[Dict[str, Any]] = []

    for card in _pick(mc_count, cards, used_ids):
        questions.append(_make_mc(card, cards))

    for i, card in enumerate(_pick(tf_count, cards, used_ids)):
        questions.append(_make_tf(card, cards, force_true=(i % 2 == 0)))

    for card in _pick(id_count, cards, used_ids):
        questions.append(_make_id(card))

    for i, q in enumerate(questions):
        q["item_order"] = i

    return f"Quiz {quiz_number}", "mixed", questions