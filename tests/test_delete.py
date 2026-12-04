from claude_db_memory.config import md_dir
from claude_db_memory.operations.add import main as add_main
from claude_db_memory.operations.delete import main


def test_delete_removes_row_and_md(memory_dir):
    add_main(
        {"name": "d1", "type": "note", "description": "d", "body": "b", "tags": [], "project": None}
    )
    md = md_dir() / "d1.md"
    assert md.exists()
    res = main({"id_or_name": "d1"})
    assert res["deleted"] is True
    assert not md.exists()


def test_delete_by_id_removes_that_row_and_reports_name(add, memory_dir):
    first = add("d1")
    add("d2")
    res = main({"id_or_name": str(first["id"])})
    assert res == {"deleted": True, "name": "d1"}
    index = (memory_dir / "MEMORY.md").read_text()
    assert "d1" not in index
    assert "d2" in index
    assert (md_dir() / "d2.md").exists()
