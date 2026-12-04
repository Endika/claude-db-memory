import sqlite3

import pytest

from claude_db_memory.db import (
    all_memories,
    connect,
    get_by_id,
    init_schema,
    insert_memory,
    list_all,
    schema_version,
    update_memory,
)
from claude_db_memory.models import Memory


def make_memory(name="m1", type_="feedback", project=None, updated_at="2026-05-05T10:00:00"):
    return Memory(
        id=None,
        name=name,
        type=type_,
        description="d",
        body="b",
        tags=["t1"],
        project=project,
        created_at="2026-05-05T10:00:00",
        updated_at=updated_at,
        source_file=f"memories/{name}.md",
    )


def test_insert_rejects_duplicate_name(memory_dir):
    conn = connect()
    init_schema(conn)
    insert_memory(conn, make_memory())
    try:
        insert_memory(conn, make_memory())
    except sqlite3.IntegrityError:
        return
    raise AssertionError("expected IntegrityError")


def test_connect_initializes_schema_once_per_db_path(memory_dir, monkeypatch):
    from claude_db_memory import db as db_mod

    calls = []
    real = db_mod.init_schema
    monkeypatch.setattr(db_mod, "init_schema", lambda conn: calls.append(1) or real(conn))
    connect()
    connect()
    assert len(calls) == 1


def test_connect_reinitializes_schema_for_a_new_db_path(memory_dir, tmp_path, monkeypatch):
    connect()
    other = tmp_path / "other"
    monkeypatch.setenv("CLAUDE_DB_MEMORY_DIR", str(other))
    assert schema_version(connect()) == 1


def test_init_schema_twice_keeps_single_version_row(memory_dir):
    conn = connect()
    init_schema(conn)
    init_schema(conn)
    assert conn.execute("SELECT version FROM schema_version").fetchall()[0][0] == 1
    assert conn.execute("SELECT COUNT(*) FROM schema_version").fetchone()[0] == 1


def test_update_memory_changes_several_fields_and_only_that_row(memory_dir):
    conn = connect()
    first = insert_memory(conn, make_memory("m1"))
    second = insert_memory(conn, make_memory("m2"))
    update_memory(
        conn,
        first,
        {
            "name": "renamed",
            "type": "note",
            "body": "nb",
            "tags": ["x", "y"],
            "project": "p",
            "source_file": "memories/renamed.md",
        },
    )
    got = get_by_id(conn, first)
    assert (got.name, got.type, got.body, got.tags, got.project, got.source_file) == (
        "renamed",
        "note",
        "nb",
        ["x", "y"],
        "p",
        "memories/renamed.md",
    )
    assert get_by_id(conn, second).name == "m2"


def test_update_memory_rejects_unknown_fields_listing_them(memory_dir):
    conn = connect()
    new_id = insert_memory(conn, make_memory())
    with pytest.raises(ValueError) as exc:
        update_memory(conn, new_id, {"id": 5, "zeta": 1, "description": "x"})
    assert str(exc.value) == "Cannot update fields: ['id', 'zeta']"
    assert get_by_id(conn, new_id).description == "d"


def test_update_memory_validates_name_and_type(memory_dir):
    conn = connect()
    new_id = insert_memory(conn, make_memory())
    with pytest.raises(ValueError):
        update_memory(conn, new_id, {"name": "Bad"})
    with pytest.raises(ValueError):
        update_memory(conn, new_id, {"type": "zzz"})


@pytest.fixture
def seeded(memory_dir):
    conn = connect()
    insert_memory(conn, make_memory("a1", "feedback", "p1", "2026-01-01T00:00:00"))
    insert_memory(conn, make_memory("a2", "feedback", "p2", "2026-03-01T00:00:00"))
    insert_memory(conn, make_memory("a3", "feedback", "p1", "2026-02-01T00:00:00"))
    insert_memory(conn, make_memory("b1", "note", "p1", "2026-01-01T00:00:00"))
    return conn


def names(memories):
    return [m.name for m in memories]


def test_list_all_default_limit_is_one_thousand(memory_dir):
    conn = connect()
    conn.executemany(
        "INSERT INTO memories (name, type, description, body, created_at, updated_at, source_file)"
        " VALUES (?, 'note', 'd', 'b', '', '', '')",
        [(f"n{i}",) for i in range(1001)],
    )
    assert len(list_all(conn)) == 1000
    assert len(all_memories(conn)) == 1001
