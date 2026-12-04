from __future__ import annotations

import json
import sqlite3
import sys
from typing import Any

from claude_db_memory.config import db_path, ensure_dirs
from claude_db_memory.models import Memory, validate_name, validate_type

SCHEMA_VERSION = 1

DDL = [
    """
    CREATE TABLE IF NOT EXISTS schema_version (version INTEGER PRIMARY KEY)
    """,
    """
    CREATE TABLE IF NOT EXISTS memories (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT UNIQUE NOT NULL,
        type TEXT NOT NULL CHECK (type IN ('user','feedback','project','reference','note')),
        description TEXT NOT NULL,
        body TEXT NOT NULL,
        tags TEXT NOT NULL DEFAULT '[]',
        project TEXT,
        created_at TEXT NOT NULL,
        updated_at TEXT NOT NULL,
        source_file TEXT NOT NULL
    )
    """,
    """
    CREATE VIRTUAL TABLE IF NOT EXISTS memories_fts USING fts5(
        name, description, body, tags, project,
        content='memories', content_rowid='id'
    )
    """,
    """
    CREATE TRIGGER IF NOT EXISTS memories_ai AFTER INSERT ON memories BEGIN
        INSERT INTO memories_fts(rowid, name, description, body, tags, project)
        VALUES (new.id, new.name, new.description, new.body, new.tags, new.project);
    END
    """,
    """
    CREATE TRIGGER IF NOT EXISTS memories_ad AFTER DELETE ON memories BEGIN
        INSERT INTO memories_fts(memories_fts, rowid, name, description, body, tags, project)
        VALUES ('delete', old.id, old.name, old.description, old.body, old.tags, old.project);
    END
    """,
    """
    CREATE TRIGGER IF NOT EXISTS memories_au AFTER UPDATE ON memories BEGIN
        INSERT INTO memories_fts(memories_fts, rowid, name, description, body, tags, project)
        VALUES ('delete', old.id, old.name, old.description, old.body, old.tags, old.project);
        INSERT INTO memories_fts(rowid, name, description, body, tags, project)
        VALUES (new.id, new.name, new.description, new.body, new.tags, new.project);
    END
    """,
]


_schema_initialized: dict[str, bool] = {}


def connect() -> sqlite3.Connection:
    ensure_dirs()
    path_key = str(db_path())
    conn = sqlite3.connect(path_key)
    conn.row_factory = sqlite3.Row
    # SQL keywords and identifiers are case-insensitive
    conn.execute("PRAGMA foreign_keys = ON")  # pragma: no mutate
    # SQL keywords and identifiers are case-insensitive
    conn.execute("PRAGMA journal_mode = WAL")  # pragma: no mutate
    # SQL keywords and identifiers are case-insensitive
    conn.execute("PRAGMA busy_timeout = 5000")  # pragma: no mutate
    if not _schema_initialized.get(path_key):
        init_schema(conn)
        _schema_initialized[path_key] = True
    return conn


def init_schema(conn: sqlite3.Connection) -> None:
    for stmt in DDL:
        conn.execute(stmt)
    if schema_version(conn) == 0:
        # SQL keywords and identifiers are case-insensitive
        sql = "INSERT INTO schema_version (version) VALUES (?)"  # pragma: no mutate
        conn.execute(sql, (SCHEMA_VERSION,))
    conn.commit()


def schema_version(conn: sqlite3.Connection) -> int:
    # SQL keywords and identifiers are case-insensitive
    cur = conn.execute("SELECT version FROM schema_version LIMIT 1")  # pragma: no mutate
    row = cur.fetchone()
    return int(row[0]) if row else 0


def _row_to_memory(row: sqlite3.Row) -> Memory:
    data = dict(row)
    data["tags"] = json.loads(data["tags"])
    return Memory(**data)


def insert_memory(conn: sqlite3.Connection, m: Memory) -> int:
    validate_name(m.name)
    validate_type(m.type)
    cur = conn.execute(
        """
        INSERT INTO memories
            (name, type, description, body, tags, project, created_at, updated_at, source_file)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            m.name,
            m.type,
            m.description,
            m.body,
            json.dumps(m.tags),
            m.project,
            m.created_at,
            m.updated_at,
            m.source_file,
        ),
    )
    conn.commit()
    assert cur.lastrowid is not None
    return cur.lastrowid


def update_memory(conn: sqlite3.Connection, id_: int, fields: dict[str, Any]) -> None:
    if not fields:
        return
    allowed = {
        "name",
        "type",
        "description",
        "body",
        "tags",
        "project",
        "updated_at",
        "source_file",
    }
    bad = set(fields) - allowed
    if bad:
        raise ValueError(f"Cannot update fields: {sorted(bad)}")
    if "name" in fields:
        validate_name(fields["name"])
    if "type" in fields:
        validate_type(fields["type"])
    if "tags" in fields:
        fields = {**fields, "tags": json.dumps(fields["tags"])}
    cols = ", ".join(f"{k} = ?" for k in fields)
    params = list(fields.values()) + [id_]
    conn.execute(f"UPDATE memories SET {cols} WHERE id = ?", params)
    conn.commit()


def delete_memory(conn: sqlite3.Connection, id_: int) -> None:
    # SQL keywords and identifiers are case-insensitive
    conn.execute("DELETE FROM memories WHERE id = ?", (id_,))  # pragma: no mutate
    conn.commit()


def get_by_name(conn: sqlite3.Connection, name: str) -> Memory | None:
    # SQL keywords and identifiers are case-insensitive
    sql = "SELECT * FROM memories WHERE name = ?"  # pragma: no mutate
    row = conn.execute(sql, (name,)).fetchone()
    return _row_to_memory(row) if row else None


def get_by_id(conn: sqlite3.Connection, id_: int) -> Memory | None:
    # SQL keywords and identifiers are case-insensitive
    sql = "SELECT * FROM memories WHERE id = ?"  # pragma: no mutate
    row = conn.execute(sql, (id_,)).fetchone()
    return _row_to_memory(row) if row else None


def _where(type_: str | None, project: str | None) -> tuple[str, list[Any]]:
    clauses = ["1 = 1"]
    params: list[Any] = []
    if type_:
        # SQL keywords and identifiers are case-insensitive
        clauses.append("type = ?")  # pragma: no mutate
        params.append(type_)
    if project:
        # SQL keywords and identifiers are case-insensitive
        clauses.append("project = ?")  # pragma: no mutate
        params.append(project)
    # SQL keywords and identifiers are case-insensitive
    return f"WHERE {' AND '.join(clauses)}", params  # pragma: no mutate


def list_all(
    conn: sqlite3.Connection,
    type_: str | None = None,
    project: str | None = None,
    limit: int = 1000,
    offset: int = 0,
) -> list[Memory]:
    where, params = _where(type_, project)
    params.extend([limit, offset])
    rows = conn.execute(
        f"SELECT * FROM memories {where} ORDER BY type, updated_at DESC LIMIT ? OFFSET ?",
        params,
    ).fetchall()
    return [_row_to_memory(r) for r in rows]


def all_memories(conn: sqlite3.Connection) -> list[Memory]:
    return list_all(conn, limit=sys.maxsize)


def count_memories(
    conn: sqlite3.Connection, type_: str | None = None, project: str | None = None
) -> int:
    where, params = _where(type_, project)
    return int(conn.execute(f"SELECT COUNT(*) FROM memories {where}", params).fetchone()[0])


def find_memory(conn: sqlite3.Connection, key: str) -> tuple[int, Memory]:
    m = get_by_id(conn, int(key)) if key.isdigit() else None
    if m is None:
        m = get_by_name(conn, key)
    if m is None or m.id is None:
        raise KeyError(f"Memory not found: {key}")
    return m.id, m
