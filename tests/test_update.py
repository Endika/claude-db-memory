import pytest

from claude_db_memory.config import md_dir
from claude_db_memory.operations.update import main


def test_update_by_id_sets_tags_project_type_and_rewrites_md_and_index(add, memory_dir):
    created = add("u3", description="d3")
    res = main(
        {
            "id_or_name": str(created["id"]),
            "fields": {"tags": ["a"], "project": "p", "type": "project", "body": "nb"},
        }
    )
    assert (res["tags"], res["project"], res["type"], res["body"]) == (["a"], "p", "project", "nb")
    assert res["id"] == created["id"]
    assert '"project"' in (md_dir() / "u3.md").read_text()
    assert "## project" in (memory_dir / "MEMORY.md").read_text()


def test_update_fails_loudly_if_the_row_vanishes(add, monkeypatch):
    from claude_db_memory import db

    add("u6")
    monkeypatch.setattr(db, "get_by_id", lambda conn, id_: None)
    with pytest.raises(RuntimeError) as exc:
        main({"id_or_name": "u6", "fields": {"description": "z"}})
    assert str(exc.value) == "Memory disappeared after update: u6"
