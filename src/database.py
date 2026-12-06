"""
database.py
-----------
قاعدة بيانات SQLite لحفظ:
- documents      : الملفات التي رُفعت (الاسم، البصمة، عدد الصفحات والمقاطع)
- chat_messages  : المحادثات (السؤال، الإجابة، الصفحات المرجعية، درجة الثقة)
إذا تعذّر الوصول لقاعدة البيانات، يستمر النظام بالعمل بدون حفظ السجل.
"""
from __future__ import annotations

import json
import sqlite3
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path
from typing import List, Optional, Tuple

from .errors import DatabaseUnavailableError

SCHEMA = """
CREATE TABLE IF NOT EXISTS documents (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    file_name    TEXT    NOT NULL,
    file_hash    TEXT    NOT NULL UNIQUE,
    page_count   INTEGER NOT NULL,
    chunk_count  INTEGER NOT NULL,
    uploaded_at  TEXT    NOT NULL
);
CREATE TABLE IF NOT EXISTS chat_messages (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    document_id  INTEGER NOT NULL REFERENCES documents(id) ON DELETE CASCADE,
    role         TEXT    NOT NULL CHECK (role IN ('user', 'assistant')),
    content      TEXT    NOT NULL,
    source_pages TEXT    DEFAULT '[]',
    confidence   TEXT,
    created_at   TEXT    NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_messages_doc ON chat_messages(document_id);
"""


def _now() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


class ChatDatabase:
    def __init__(self, db_path: Path):
        self.db_path = Path(db_path)
        try:
            self.db_path.parent.mkdir(parents=True, exist_ok=True)
            with self._conn() as con:
                con.executescript(SCHEMA)
        except (sqlite3.Error, OSError) as exc:
            raise DatabaseUnavailableError(
                "قاعدة البيانات غير متاحة حالياً.",
                f"سيعمل النظام بدون حفظ السجل. ({exc})",
            ) from exc

    @contextmanager
    def _conn(self):
        con = sqlite3.connect(self.db_path, timeout=5)
        con.execute("PRAGMA foreign_keys = ON")
        try:
            yield con
            con.commit()
        finally:
            con.close()

    # ---------- المستندات ----------
    def upsert_document(self, file_name: str, file_hash: str, page_count: int, chunk_count: int) -> int:
        with self._conn() as con:
            row = con.execute("SELECT id FROM documents WHERE file_hash = ?", (file_hash,)).fetchone()
            if row:
                con.execute("UPDATE documents SET uploaded_at = ?, file_name = ? WHERE id = ?", (_now(), file_name, row[0]))
                return int(row[0])
            cur = con.execute(
                "INSERT INTO documents (file_name, file_hash, page_count, chunk_count, uploaded_at) VALUES (?,?,?,?,?)",
                (file_name, file_hash, page_count, chunk_count, _now()),
            )
            return int(cur.lastrowid)

    def list_documents(self) -> List[dict]:
        with self._conn() as con:
            rows = con.execute(
                """SELECT d.id, d.file_name, d.page_count, d.chunk_count, d.uploaded_at,
                          (SELECT COUNT(*) FROM chat_messages m WHERE m.document_id = d.id AND m.role = 'user')
                   FROM documents d ORDER BY d.uploaded_at DESC"""
            ).fetchall()
        keys = ("id", "file_name", "page_count", "chunk_count", "uploaded_at", "questions")
        return [dict(zip(keys, r)) for r in rows]

    # ---------- الرسائل ----------
    def add_message(self, document_id: int, role: str, content: str,
                    source_pages: Optional[List[int]] = None, confidence: Optional[str] = None) -> None:
        with self._conn() as con:
            con.execute(
                "INSERT INTO chat_messages (document_id, role, content, source_pages, confidence, created_at) VALUES (?,?,?,?,?,?)",
                (document_id, role, content, json.dumps(source_pages or []), confidence, _now()),
            )

    def get_messages(self, document_id: int) -> List[dict]:
        with self._conn() as con:
            rows = con.execute(
                "SELECT role, content, source_pages, confidence, created_at FROM chat_messages WHERE document_id = ? ORDER BY id",
                (document_id,),
            ).fetchall()
        return [
            {"role": r[0], "content": r[1], "pages": json.loads(r[2] or "[]"), "confidence": r[3], "time": r[4]}
            for r in rows
        ]

    def history_pairs(self, document_id: int) -> List[Tuple[str, str]]:
        return [(m["role"], m["content"]) for m in self.get_messages(document_id)]

    def clear_chat(self, document_id: int) -> None:
        with self._conn() as con:
            con.execute("DELETE FROM chat_messages WHERE document_id = ?", (document_id,))

    def stats(self) -> dict:
        with self._conn() as con:
            docs = con.execute("SELECT COUNT(*) FROM documents").fetchone()[0]
            qs = con.execute("SELECT COUNT(*) FROM chat_messages WHERE role='user'").fetchone()[0]
        return {"documents": docs, "questions": qs}
