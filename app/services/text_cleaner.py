"""
text_cleaner.py
Rule-based text sanitization for lesson content.
No third-party AI used. Pure string processing only.
"""

import re


def clean_lesson_text(raw: str) -> str:
    """
    Clean and sanitize raw lesson text uploaded by the user.

    Steps:
    1. Normalize line endings
    2. Remove separator lines (===, ---, ###, etc.)
    3. Strip leading/trailing whitespace per line
    4. Collapse 3+ blank lines into 2 (preserve paragraph breaks)
    5. Remove null bytes and control characters
    6. Basic HTML/script tag strip (injection prevention)
    """

    text = raw

    # 1. Normalize line endings to \n
    text = text.replace("\r\n", "\n").replace("\r", "\n")

    # 2. Remove null bytes and ASCII control chars (except \n and \t)
    text = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]", "", text)

    # 3. Basic injection prevention — strip HTML/script tags
    text = re.sub(r"<[^>]+>", "", text)

    # 4. Remove pure separator lines (lines that are ONLY =, -, *, #, ~, ^ chars)
    text = re.sub(r"^[\=\-\*\#\~\^\+\_]{3,}\s*$", "", text, flags=re.MULTILINE)

    # 5. Strip trailing whitespace on each line
    lines = [line.rstrip() for line in text.split("\n")]
    text = "\n".join(lines)

    # 6. Collapse more than 2 consecutive blank lines into exactly 2
    text = re.sub(r"\n{3,}", "\n\n", text)

    # 7. Final strip
    text = text.strip()

    return text


def derive_title(filename: str, content: str) -> str:
    """
    Derive a human-readable title from the filename or first content line.
    Prefer filename (without extension), fallback to first non-empty content line.
    """
    # Try filename first
    name = filename.strip()
    if name.lower().endswith(".txt"):
        name = name[:-4]
    name = name.replace("_", " ").replace("-", " ").strip()
    if name:
        return name[:255]

    # Fallback: first non-empty line of cleaned content
    for line in content.split("\n"):
        line = line.strip()
        if line:
            return line[:255]

    return "Untitled Lesson"
