"""
file_service.py
Handles saving uploaded .txt files to the /uploads directory.
"""

import os
from pathlib import Path

UPLOAD_DIR = Path("uploads")
UPLOAD_DIR.mkdir(exist_ok=True)


def save_upload(filename: str, content: bytes) -> Path:
    """Save raw bytes to /uploads/<filename>. Returns saved path."""
    # Sanitize filename — keep only safe characters
    safe_name = "".join(
        c for c in filename if c.isalnum() or c in ("_", "-", ".")
    ).strip()
    if not safe_name:
        safe_name = "lesson.txt"

    dest = UPLOAD_DIR / safe_name

    # If file with that name exists, append a counter
    counter = 1
    stem = dest.stem
    suffix = dest.suffix
    while dest.exists():
        dest = UPLOAD_DIR / f"{stem}_{counter}{suffix}"
        counter += 1

    dest.write_bytes(content)
    return dest
