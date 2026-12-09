# db.py: SQLite storage for people, visits and reminders.
import sqlite3
from datetime import date, timedelta

DB_PATH = "gramsetu.db"


def get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    with get_conn() as conn:
        conn.executescript("""
        CREATE TABLE IF NOT EXISTS people (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            age REAL,
            village TEXT,
            language TEXT,
            UNIQUE(name, village)
        );
        CREATE TABLE IF NOT EXISTS visits (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            person_id INTEGER NOT NULL,
            visit_date TEXT NOT NULL,
            symptoms TEXT,
            days INTEGER,
            temp_c REAL,
            systolic INTEGER,
            diastolic INTEGER,
            level TEXT,
            advice TEXT,
            FOREIGN KEY (person_id) REFERENCES people(id)
        );
        CREATE TABLE IF NOT EXISTS reminders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            person_id INTEGER NOT NULL,
            due_date TEXT NOT NULL,
            reason TEXT,
            done INTEGER DEFAULT 0,
            FOREIGN KEY (person_id) REFERENCES people(id)
        );
        """)


def get_or_create_person(name, age, village, language):
    with get_conn() as conn:
        row = conn.execute(
            "SELECT id FROM people WHERE name=? AND village=?", (name, village)
        ).fetchone()
        if row:
            conn.execute(
                "UPDATE people SET age=?, language=? WHERE id=?",
                (age, language, row["id"]),
            )
            return row["id"]
        cur = conn.execute(
            "INSERT INTO people (name, age, village, language) VALUES (?,?,?,?)",
            (name, age, village, language),
        )
        return cur.lastrowid


def add_visit(person_id, symptoms, days, temp_c, systolic, diastolic, level, advice):
    with get_conn() as conn:
        conn.execute(
            """INSERT INTO visits
               (person_id, visit_date, symptoms, days, temp_c, systolic, diastolic, level, advice)
               VALUES (?,?,?,?,?,?,?,?,?)""",
            (person_id, date.today().isoformat(), ", ".join(symptoms),
             days, temp_c, systolic, diastolic, level, advice),
        )


def add_reminder(person_id, days_from_now, reason):
    due = (date.today() + timedelta(days=days_from_now)).isoformat()
    with get_conn() as conn:
        conn.execute(
            "INSERT INTO reminders (person_id, due_date, reason) VALUES (?,?,?)",
            (person_id, due, reason),
        )


def get_visits(limit=50):
    with get_conn() as conn:
        rows = conn.execute(
            """SELECT v.visit_date, p.name, p.village, v.symptoms, v.level
               FROM visits v JOIN people p ON p.id = v.person_id
               ORDER BY v.id DESC LIMIT ?""",
            (limit,),
        ).fetchall()
    return [dict(r) for r in rows]


def get_due_reminders(within_days=7):
    cutoff = (date.today() + timedelta(days=within_days)).isoformat()
    with get_conn() as conn:
        rows = conn.execute(
            """SELECT r.due_date, p.name, p.village, r.reason
               FROM reminders r JOIN people p ON p.id = r.person_id
               WHERE r.done = 0 AND r.due_date <= ?
               ORDER BY r.due_date""",
            (cutoff,),
        ).fetchall()
    return [dict(r) for r in rows]