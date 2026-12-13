from contextlib import asynccontextmanager
from datetime import date
from pathlib import Path
import os
import sqlite3
from typing import Literal

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field, field_validator

DB_PATH = Path(os.getenv("JOBTRACK_DB", Path(__file__).parent / "jobtrack.db"))
STATUSES = ("Applied", "Assessment", "Interview", "Selected", "Rejected")


def connect():
    db = sqlite3.connect(DB_PATH)
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA foreign_keys = ON")
    return db


def init_db():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    with connect() as db:
        db.execute("""CREATE TABLE IF NOT EXISTS applications (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            company TEXT NOT NULL, role TEXT NOT NULL, location TEXT NOT NULL,
            application_date TEXT NOT NULL, salary REAL, status TEXT NOT NULL DEFAULT 'Applied',
            interview_date TEXT, notes TEXT NOT NULL DEFAULT '', created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        )""")


@asynccontextmanager
async def lifespan(_app):
    init_db()
    yield


app = FastAPI(title="JobTrack AI API", version="1.0.0", lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"], allow_methods=["*"], allow_headers=["*"])


class ApplicationIn(BaseModel):
    company: str = Field(min_length=1, max_length=120)
    role: str = Field(min_length=1, max_length=120)
    location: str = Field(min_length=1, max_length=120)
    application_date: date
    salary: float | None = Field(default=None, ge=0, le=100_000_000)
    status: Literal["Applied", "Assessment", "Interview", "Selected", "Rejected"] = "Applied"
    interview_date: date | None = None
    notes: str = Field(default="", max_length=2000)

    @field_validator("company", "role", "location")
    @classmethod
    def clean_text(cls, value):
        value = value.strip()
        if not value:
            raise ValueError("This field cannot be blank")
        return value


def serialize(row):
    item = dict(row)
    item["salary"] = float(item["salary"]) if item["salary"] is not None else None
    return item


@app.get("/api/health")
def health():
    return {"status": "ok"}


@app.get("/api/applications")
def list_applications(search: str = Query(default="", max_length=120), status: str | None = None):
    if status is not None and status not in STATUSES:
        raise HTTPException(400, "Invalid status")
    sql = "SELECT * FROM applications WHERE (company LIKE ? OR role LIKE ? OR location LIKE ?)"
    term = f"%{search.strip()}%"
    params: list = [term, term, term]
    if status:
        sql += " AND status = ?"
        params.append(status)
    sql += " ORDER BY application_date DESC, id DESC"
    with connect() as db:
        return [serialize(r) for r in db.execute(sql, params).fetchall()]


@app.get("/api/stats")
def stats():
    with connect() as db:
        total = db.execute("SELECT COUNT(*) FROM applications").fetchone()[0]
        counts = {s: 0 for s in STATUSES}
        counts.update({r[0]: r[1] for r in db.execute("SELECT status, COUNT(*) FROM applications GROUP BY status").fetchall()})
        interviews = db.execute("SELECT COUNT(*) FROM applications WHERE interview_date >= date('now') AND status NOT IN ('Rejected','Selected')").fetchone()[0]
    return {"total": total, "by_status": counts, "upcoming_interviews": interviews}


@app.post("/api/applications", status_code=201)
def create_application(item: ApplicationIn):
    data = item.model_dump()
    data["application_date"] = data["application_date"].isoformat()
    data["interview_date"] = data["interview_date"].isoformat() if data["interview_date"] else None
    with connect() as db:
        cur = db.execute("INSERT INTO applications(company,role,location,application_date,salary,status,interview_date,notes) VALUES(?,?,?,?,?,?,?,?)", tuple(data.values()))
        row = db.execute("SELECT * FROM applications WHERE id=?", (cur.lastrowid,)).fetchone()
    return serialize(row)


@app.put("/api/applications/{application_id}")
def update_application(application_id: int, item: ApplicationIn):
    data = item.model_dump()
    data["application_date"] = data["application_date"].isoformat()
    data["interview_date"] = data["interview_date"].isoformat() if data["interview_date"] else None
    with connect() as db:
        cur = db.execute("UPDATE applications SET company=?,role=?,location=?,application_date=?,salary=?,status=?,interview_date=?,notes=? WHERE id=?", (*data.values(), application_id))
        if not cur.rowcount:
            raise HTTPException(404, "Application not found")
        row = db.execute("SELECT * FROM applications WHERE id=?", (application_id,)).fetchone()
    return serialize(row)


@app.delete("/api/applications/{application_id}", status_code=204)
def delete_application(application_id: int):
    with connect() as db:
        cur = db.execute("DELETE FROM applications WHERE id=?", (application_id,))
        if not cur.rowcount:
            raise HTTPException(404, "Application not found")
