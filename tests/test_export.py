from claude_db_memory.config import index_path, md_dir
from claude_db_memory.operations.export import main


def test_export_writes_exact_md_and_index(add, memory_dir):
    add("e1", description="first")
    (md_dir() / "e1.md").write_text("stale")
    main({})
    assert "first" in (md_dir() / "e1.md").read_text()
    assert "[e1](memories/e1.md) — first" in index_path().read_text()


def test_export_with_no_memories_exports_zero(memory_dir):
    assert main({}) == {"exported": 0}
