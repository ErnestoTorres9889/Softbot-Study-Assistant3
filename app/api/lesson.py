"""
api/lesson.py
Endpoints:
  POST /upload-lesson   → upload a .txt lesson file
  GET  /lessons         → list all lessons (id + title + uploaded_at)
  GET  /lessons/{id}    → get single lesson full content
  DELETE /lessons/{id}  → delete a lesson
"""

from fastapi import APIRouter, UploadFile, File, HTTPException, Depends
from sqlalchemy.orm import Session
from typing import List
from pydantic import BaseModel
from datetime import datetime

from app.db.database import get_db
from app.db.models import Lesson
from app.services.text_cleaner import clean_lesson_text, derive_title
from app.services.file_service import save_upload

router = APIRouter()


# ── Pydantic response schemas ─────────────────────────────────────────────────

class LessonSummary(BaseModel):
    id: int
    title: str
    uploaded_at: datetime

    class Config:
        from_attributes = True


class LessonDetail(BaseModel):
    id: int
    title: str
    clean_content: str
    uploaded_at: datetime

    class Config:
        from_attributes = True


class UploadResponse(BaseModel):
    message: str
    lesson_id: int
    title: str


# ── Endpoints ─────────────────────────────────────────────────────────────────

@router.post("/upload-lesson", response_model=UploadResponse)
async def upload_lesson(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
):
    # Validate file type
    if not file.filename.lower().endswith(".txt"):
        raise HTTPException(status_code=400, detail="Only .txt files are accepted.")

    raw_bytes = await file.read()

    # Decode — require UTF-8
    try:
        raw_text = raw_bytes.decode("utf-8")
    except UnicodeDecodeError:
        raise HTTPException(
            status_code=400,
            detail="File encoding must be UTF-8. Save your .txt file as UTF-8 and re-upload.",
        )

    if not raw_text.strip():
        raise HTTPException(status_code=400, detail="Uploaded file is empty.")

    # Clean text
    clean_text = clean_lesson_text(raw_text)

    # Derive title
    title = derive_title(file.filename, clean_text)

    # Save file to disk
    save_upload(file.filename, raw_bytes)

    # Persist to DB
    lesson = Lesson(
        title=title,
        raw_content=raw_text,
        clean_content=clean_text,
    )
    db.add(lesson)
    db.commit()
    db.refresh(lesson)

    return UploadResponse(
        message="Lesson uploaded successfully.",
        lesson_id=lesson.id,
        title=lesson.title,
    )


@router.get("/lessons", response_model=List[LessonSummary])
def list_lessons(db: Session = Depends(get_db)):
    lessons = db.query(Lesson).order_by(Lesson.uploaded_at.desc()).all()
    return lessons


@router.get("/lessons/{lesson_id}", response_model=LessonDetail)
def get_lesson(lesson_id: int, db: Session = Depends(get_db)):
    lesson = db.query(Lesson).filter(Lesson.id == lesson_id).first()
    if not lesson:
        raise HTTPException(status_code=404, detail="Lesson not found.")
    return lesson


@router.delete("/lessons/{lesson_id}")
def delete_lesson(lesson_id: int, db: Session = Depends(get_db)):
    lesson = db.query(Lesson).filter(Lesson.id == lesson_id).first()
    if not lesson:
        raise HTTPException(status_code=404, detail="Lesson not found.")
    db.delete(lesson)
    db.commit()
    return {"message": f"Lesson '{lesson.title}' deleted."}
