# SoftBot — Study Assistant (Phase 1)

## Stack
- **Backend**: FastAPI + SQLAlchemy + SQLite
- **Frontend**: HTML / CSS / Vanilla JS (served by FastAPI)
- **No third-party AI used**

---

## Setup

### 1. Create & activate virtual environment

```bash
python -m venv venv

# Windows
venv\Scripts\activate

# Mac / Linux
source venv/bin/activate
```

### 2. Install dependencies

```bash
pip install -r requirements.txt
```

### 3. Run the server

```bash
uvicorn app.main:app --reload
```

The database (`softbot.db`) is created automatically on first run.

---

## URLs

| URL | Purpose |
|-----|---------|
| `http://127.0.0.1:8000/` | Home page |
| `http://127.0.0.1:8000/static/upload.html` | Upload a lesson |
| `http://127.0.0.1:8000/static/lessons.html` | View all lessons |
| `http://127.0.0.1:8000/docs` | Swagger API docs |

---

## API Endpoints

| Method | Path | Description |
|--------|------|-------------|
| `POST` | `/api/upload-lesson` | Upload a `.txt` lesson file |
| `GET`  | `/api/lessons` | List all lessons (id + title + date) |
| `GET`  | `/api/lessons/{id}` | Get full lesson content |
| `DELETE` | `/api/lessons/{id}` | Delete a lesson |

---

## Project Structure

```
softbot/
├── app/
│   ├── main.py               # FastAPI app + startup
│   ├── db/
│   │   ├── database.py       # SQLAlchemy engine + session
│   │   └── models.py         # Lesson table
│   ├── api/
│   │   └── lesson.py         # Upload / list / get / delete endpoints
│   ├── services/
│   │   ├── text_cleaner.py   # Rule-based text sanitization
│   │   └── file_service.py   # Save uploads to disk
│   └── static/
│       ├── index.html
│       ├── upload.html
│       ├── lessons.html
│       ├── css/style.css
│       └── js/utils.js
├── uploads/                  # Saved .txt files
├── softbot.db                # SQLite database (auto-created)
└── requirements.txt
```

---

## Lesson File Requirements

- Format: `.txt`
- Encoding: **UTF-8**
- The cleaner automatically:
  - Removes separator lines (`====`, `----`, etc.)
  - Strips HTML/script tags
  - Collapses excess blank lines
  - Trims control characters

---

## Phase Roadmap

| Phase | Feature | Status |
|-------|---------|--------|
| 1 | Project setup + lesson upload + SQLite storage | ✅ Done |
| 2 | Flashcard generator (rule-based) | Planned |
| 3 | Quiz generator (multiple choice / T-F / ID) | Planned |
| 4 | Progress tracking | Planned |
| 5 | Schedule assistant | Planned |
