"""
api/schedule.py
Endpoints:
  GET    /api/schedule/busy-slots         → list all saved busy slots
  POST   /api/schedule/busy-slots         → add a busy slot
  DELETE /api/schedule/busy-slots/{id}    → remove a busy slot
  GET    /api/schedule/preference         → get saved session length
  PUT    /api/schedule/preference         → set session length
  POST   /api/schedule/generate           → generate suggestions from saved data
"""

from fastapi import APIRouter, HTTPException, Depends
from sqlalchemy.orm import Session
from typing import List, Optional
from pydantic import BaseModel, field_validator
import re

from app.db.database import get_db
from app.db.models import BusySlot, SchedulePreference
from app.services.schedule_generator import generate_suggestions, DAY_ORDER

router = APIRouter()

_TIME_RE = re.compile(r"^([01]\d|2[0-3]):[0-5]\d$")
VALID_DAYS = set(DAY_ORDER)


# ── Schemas ───────────────────────────────────────────────────────────────────

class BusySlotIn(BaseModel):
    day: str
    start_time: str   # "HH:MM" 24h
    end_time: str      # "HH:MM" 24h

    @field_validator("day")
    @classmethod
    def validate_day(cls, v):
        if v not in VALID_DAYS:
            raise ValueError(f"day must be one of {sorted(VALID_DAYS)}")
        return v

    @field_validator("start_time", "end_time")
    @classmethod
    def validate_time(cls, v):
        if not _TIME_RE.match(v):
            raise ValueError("time must be in HH:MM 24-hour format")
        return v


class BusySlotOut(BaseModel):
    id: int
    day: str
    start_time: str
    end_time: str

    class Config:
        from_attributes = True


class PreferenceIn(BaseModel):
    session_length_minutes: int

    @field_validator("session_length_minutes")
    @classmethod
    def validate_length(cls, v):
        if v not in (15, 30, 45, 60):
            raise ValueError("session_length_minutes must be one of 15, 30, 45, 60")
        return v


class PreferenceOut(BaseModel):
    session_length_minutes: int

    class Config:
        from_attributes = True


class SuggestionOut(BaseModel):
    day: str
    suggested_start: Optional[str]
    suggested_end: Optional[str]
    suggested_start_12h: Optional[str]
    suggested_end_12h: Optional[str]
    has_suggestion: bool


# ── Busy Slot endpoints ────────────────────────────────────────────────────────

@router.get("/schedule/busy-slots", response_model=List[BusySlotOut])
def list_busy_slots(db: Session = Depends(get_db)):
    return db.query(BusySlot).order_by(BusySlot.day, BusySlot.start_time).all()


@router.post("/schedule/busy-slots", response_model=BusySlotOut)
def add_busy_slot(body: BusySlotIn, db: Session = Depends(get_db)):
    if body.start_time >= body.end_time:
        raise HTTPException(status_code=400, detail="start_time must be before end_time.")

    slot = BusySlot(day=body.day, start_time=body.start_time, end_time=body.end_time)
    db.add(slot)
    db.commit()
    db.refresh(slot)
    return slot


@router.delete("/schedule/busy-slots/{slot_id}")
def delete_busy_slot(slot_id: int, db: Session = Depends(get_db)):
    slot = db.query(BusySlot).filter(BusySlot.id == slot_id).first()
    if not slot:
        raise HTTPException(status_code=404, detail="Busy slot not found.")
    db.delete(slot)
    db.commit()
    return {"message": "Busy slot deleted."}


# ── Preference endpoints ───────────────────────────────────────────────────────

@router.get("/schedule/preference", response_model=PreferenceOut)
def get_preference(db: Session = Depends(get_db)):
    pref = db.query(SchedulePreference).first()
    if not pref:
        # Default if never set
        return PreferenceOut(session_length_minutes=30)
    return pref


@router.put("/schedule/preference", response_model=PreferenceOut)
def set_preference(body: PreferenceIn, db: Session = Depends(get_db)):
    pref = db.query(SchedulePreference).first()
    if not pref:
        pref = SchedulePreference(session_length_minutes=body.session_length_minutes)
        db.add(pref)
    else:
        pref.session_length_minutes = body.session_length_minutes
    db.commit()
    db.refresh(pref)
    return pref


# ── Generate suggestions ───────────────────────────────────────────────────────

@router.post("/schedule/generate", response_model=List[SuggestionOut])
def generate(db: Session = Depends(get_db)):
    slots = db.query(BusySlot).all()
    if not slots:
        raise HTTPException(
            status_code=422,
            detail="No busy times recorded yet. Add your busy schedule first.",
        )

    pref = db.query(SchedulePreference).first()
    session_length = pref.session_length_minutes if pref else 30

    slot_dicts = [
        {"day": s.day, "start_time": s.start_time, "end_time": s.end_time}
        for s in slots
    ]

    suggestions = generate_suggestions(slot_dicts, session_length)
    return suggestions