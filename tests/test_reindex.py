from claude_db_memory import db
from claude_db_memory.config import db_path
from claude_db_memory.operations.add import main as add_main
from claude_db_memory.operations.reindex import main


def test_reindex_rebuilds_db_from_md(memory_dir):
    add_main(
        {"name": "r1", "type": "note", "description": "d", "body": "b", "tags": [], "project": None}
    )
    add_main(
        {"name": "r2", "type": "note", "description": "d", "body": "b", "tags": [], "project": None}
    )
    db_path().unlink()
    res = main({})
    assert res["rebuilt"] == 2
    conn = db.connect()
    assert db.get_by_name(conn, "r1") is not None
    assert db.get_by_name(conn, "r2") is not None


def test_reindex_error_entries_name_file_and_reason(memory_dir):
    from claude_db_memory.config import md_dir

    md_dir().mkdir(parents=True, exist_ok=True)
    bad = md_dir() / "broken.md"
    bad.write_text("not valid")
    res = main({})
    assert res["errors"] == [{"file": str(bad), "error": f"{bad}: missing frontmatter delimiter"}]


def test_reindex_restores_all_fields(add):
    add("full", type="project", description="desc", body="text", tags=["x"], project="p")
    before = db.get_by_name(db.connect(), "full")
    main({})
    after = db.get_by_name(db.connect(), "full")
    assert after.id is not None
    after.id = before.id
    assert after == before
