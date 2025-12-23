import os
from typing import List, Dict, Any

import psycopg2
from psycopg2.extras import RealDictCursor
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from dotenv import load_dotenv

load_dotenv()

app = FastAPI(title="Notes API")

def get_conn():
    return psycopg2.connect(
        host=os.getenv("DB_HOST", "127.0.0.1"),
        port=int(os.getenv("DB_PORT", "5432")),
        dbname=os.getenv("DB_NAME", "notesdb"),
        user=os.getenv("DB_USER", "notesuser"),
        password=os.getenv("DB_PASS", "rakib2005"),
    )

# Ensure table exists at startup (safe if already exists)
@app.on_event("startup")
def startup():
    try:
        with get_conn() as conn:
            with conn.cursor() as cur:
                cur.execute("""
                    CREATE TABLE IF NOT EXISTS notes (
                        id SERIAL PRIMARY KEY,
                        text TEXT NOT NULL
                    );
                """)
                conn.commit()
    except Exception as e:
        # If DB is down / wrong password etc, app should show error clearly
        raise RuntimeError(f"Database connection failed: {e}")

class NoteIn(BaseModel):
    text: str

@app.get("/")
def root():
    return {"message": "Notes API is running"}

@app.post("/notes")
def create_note(note: NoteIn) -> Dict[str, Any]:
    if not note.text.strip():
        raise HTTPException(status_code=400, detail="text cannot be empty")

    with get_conn() as conn:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(
                "INSERT INTO notes (text) VALUES (%s) RETURNING id, text;",
                (note.text,)
            )
            row = cur.fetchone()
            conn.commit()
            return row

@app.get("/notes")
def list_notes() -> List[Dict[str, Any]]:
    with get_conn() as conn:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute("SELECT id, text FROM notes ORDER BY id ASC;")
            rows = cur.fetchall()
            return rows
