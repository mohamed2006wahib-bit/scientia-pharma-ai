"""Persistent, session-isolated research events and human-review state."""
import json
import sqlite3
from datetime import datetime, timezone
from .config import ROOT

DB = ROOT / "research_memory.sqlite3"


def now():
    return datetime.now(timezone.utc).isoformat()


def connect():
    db = sqlite3.connect(DB, timeout=30)
    db.execute("PRAGMA journal_mode=WAL")
    db.execute("CREATE TABLE IF NOT EXISTS sessions (research_id TEXT PRIMARY KEY, objective TEXT NOT NULL, created_at TEXT NOT NULL, updated_at TEXT NOT NULL, status TEXT NOT NULL, review_status TEXT NOT NULL, model_version TEXT, dataset_version TEXT, result_path TEXT, limitations TEXT NOT NULL)")
    db.execute("CREATE TABLE IF NOT EXISTS events (id INTEGER PRIMARY KEY AUTOINCREMENT, research_id TEXT NOT NULL, agent_name TEXT NOT NULL, status TEXT NOT NULL, started_at TEXT NOT NULL, completed_at TEXT NOT NULL, input_refs TEXT NOT NULL, output_refs TEXT NOT NULL, decision_summary TEXT, validation_status TEXT, error TEXT, runtime_seconds REAL NOT NULL, iteration INTEGER NOT NULL, payload TEXT NOT NULL, FOREIGN KEY(research_id) REFERENCES sessions(research_id))")
    return db


def start(research_id, objective, model_version=None, dataset_version=None):
    timestamp = now()
    with connect() as db:
        if db.execute("SELECT 1 FROM sessions WHERE research_id=?", (research_id,)).fetchone():
            raise ValueError("Research session already exists")
        db.execute("INSERT INTO sessions VALUES (?,?,?,?,?,?,?,?,?,?)", (research_id, objective, timestamp, timestamp, "running", "pending", model_version, dataset_version, None, "[]"))


def event(research_id, agent_name, status, started_at, input_refs=None, output_refs=None, decision_summary=None, validation_status=None, error=None, runtime_seconds=0, iteration=0, payload=None):
    with connect() as db:
        if not db.execute("SELECT 1 FROM sessions WHERE research_id=?", (research_id,)).fetchone():
            raise KeyError("Unknown research session")
        db.execute("INSERT INTO events(research_id,agent_name,status,started_at,completed_at,input_refs,output_refs,decision_summary,validation_status,error,runtime_seconds,iteration,payload) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",
                   (research_id, agent_name, status, started_at, now(), json.dumps(input_refs or []), json.dumps(output_refs or []), decision_summary, validation_status, error, float(runtime_seconds), int(iteration), json.dumps(payload or {}, default=str)))


def finish(research_id, status, result_path, model_version=None, dataset_version=None, limitations=None):
    with connect() as db:
        db.execute("UPDATE sessions SET updated_at=?,status=?,result_path=?,model_version=?,dataset_version=?,limitations=? WHERE research_id=?",
                   (now(), status, result_path, model_version, dataset_version, json.dumps(limitations or []), research_id))


def review(research_id, decision):
    if decision not in ("approved", "rejected", "needs_revision"):
        raise ValueError("Invalid human review state")
    with connect() as db:
        if not db.execute("SELECT 1 FROM sessions WHERE research_id=?", (research_id,)).fetchone():
            raise KeyError("Unknown research session")
        db.execute("UPDATE sessions SET review_status=?,updated_at=? WHERE research_id=?", (decision, now(), research_id))


def session(research_id, current_model_version=None, current_dataset_version=None):
    with connect() as db:
        db.row_factory = sqlite3.Row
        row = db.execute("SELECT * FROM sessions WHERE research_id=?", (research_id,)).fetchone()
    if row is None:
        raise KeyError("Unknown research session")
    result = dict(row)
    result["limitations"] = json.loads(result["limitations"])
    result["compatible_with_current_versions"] = (current_model_version is None or result["model_version"] == current_model_version) and (current_dataset_version is None or result["dataset_version"] == current_dataset_version)
    return result


def history(research_id):
    session(research_id)
    with connect() as db:
        db.row_factory = sqlite3.Row
        rows = db.execute("SELECT * FROM events WHERE research_id=? ORDER BY id", (research_id,)).fetchall()
    return [{**dict(row), "input_refs": json.loads(row["input_refs"]), "output_refs": json.loads(row["output_refs"]), "payload": json.loads(row["payload"])} for row in rows]


def list_sessions(limit=50):
    with connect() as db:
        db.row_factory = sqlite3.Row
        return [dict(r) for r in db.execute("SELECT research_id,objective,status,review_status,updated_at FROM sessions ORDER BY updated_at DESC LIMIT ?", (max(1,min(limit,100)),)).fetchall()]
