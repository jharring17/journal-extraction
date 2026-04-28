import json
import sqlite3
from contextlib import contextmanager

import dagster as dg


class SQLiteStorageResource(dg.ConfigurableResource):
    """Dagster resource that persists extracted journal data to SQLite."""

    db_path: str

    def init_db(self) -> None:
        with self._connect() as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS journals (
                    id               TEXT PRIMARY KEY,
                    file_name        TEXT NOT NULL,
                    file_path        TEXT NOT NULL,
                    title            TEXT,
                    authors          TEXT,
                    abstract         TEXT,
                    keywords         TEXT,
                    doi              TEXT,
                    journal_name     TEXT,
                    publication_year TEXT,
                    main_findings    TEXT,
                    methodology      TEXT,
                    sections         TEXT,
                    raw_content      TEXT,
                    extracted_at     TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)

    @contextmanager
    def _connect(self):
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        try:
            yield conn
            conn.commit()
        finally:
            conn.close()

    def upsert_journal(self, journal: dict) -> None:
        self.init_db()
        with self._connect() as conn:
            conn.execute(
                """
                INSERT OR REPLACE INTO journals
                    (id, file_name, file_path, title, authors, abstract, keywords,
                     doi, journal_name, publication_year, main_findings,
                     methodology, sections, raw_content)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    journal["id"],
                    journal["file_name"],
                    journal["file_path"],
                    journal.get("title"),
                    json.dumps(journal.get("authors") or []),
                    journal.get("abstract"),
                    json.dumps(journal.get("keywords") or []),
                    journal.get("doi"),
                    journal.get("journal_name"),
                    journal.get("publication_year"),
                    journal.get("main_findings"),
                    journal.get("methodology"),
                    json.dumps(journal.get("sections") or []),
                    journal.get("content"),
                ),
            )

    def get_all_journals(self) -> list[dict]:
        self.init_db()
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT * FROM journals ORDER BY extracted_at DESC"
            ).fetchall()
        return [self._deserialize(dict(row)) for row in rows]

    def get_journal_by_id(self, journal_id: str) -> dict | None:
        self.init_db()
        with self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM journals WHERE id = ?", (journal_id,)
            ).fetchone()
        return self._deserialize(dict(row)) if row else None

    def get_journal_by_file_path(self, file_path: str) -> dict | None:
        self.init_db()
        with self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM journals WHERE file_path = ?", (file_path,)
            ).fetchone()
        return self._deserialize(dict(row)) if row else None

    def get_processed_file_paths(self) -> set[str]:
        self.init_db()
        with self._connect() as conn:
            rows = conn.execute("SELECT file_path FROM journals").fetchall()
        return {row["file_path"] for row in rows}

    @staticmethod
    def _deserialize(row: dict) -> dict:
        row["authors"] = json.loads(row.get("authors") or "[]")
        row["keywords"] = json.loads(row.get("keywords") or "[]")
        row["sections"] = json.loads(row.get("sections") or "[]")
        return row
