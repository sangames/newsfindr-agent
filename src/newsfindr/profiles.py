"""Reader profiles, kept in SQLite. The sample readers are made up."""

from __future__ import annotations

import json
import sqlite3
from contextlib import closing
from pathlib import Path

SAMPLE = {
    "asha@example.com": ["Technology", "Business"],
    "ben@example.com": ["Travel", "Aviation"],
    "chen@example.com": ["Electric vehicles", "Energy"],
}


def create_sample(path: Path) -> None:
    """Write the made-up readers, unless the file is already there."""
    if path.exists():
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    with closing(sqlite3.connect(path)) as db, db:
        db.execute("CREATE TABLE readers (email TEXT PRIMARY KEY, interests TEXT NOT NULL)")
        db.executemany("INSERT INTO readers VALUES (?, ?)", [(email, json.dumps(topics)) for email, topics in SAMPLE.items()])


def find_interests(path: Path, email: str) -> list[str]:
    """Look up one reader. The email stays here: it is never sent to the model or the search."""
    with closing(sqlite3.connect(f"{path.resolve().as_uri()}?mode=ro", uri=True)) as db:
        row = db.execute("SELECT interests FROM readers WHERE email = ?", (email.strip().lower(),)).fetchone()
    return json.loads(row[0]) if row else []
