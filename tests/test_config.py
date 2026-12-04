from pathlib import Path

from claude_db_memory.config import (
    db_path,
    resolve_memory_dir,
)


def test_resolve_memory_dir_default_per_workspace(monkeypatch, tmp_path):
    monkeypatch.delenv("CLAUDE_DB_MEMORY_DIR", raising=False)
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("HOME", str(tmp_path / "home"))
    expected_encoded = str(tmp_path.resolve()).replace("/", "-")
    expected = Path(tmp_path / "home" / ".claude" / "projects" / expected_encoded / "memory")
    assert resolve_memory_dir() == expected


def test_db_path_under_memory_dir(memory_dir):
    assert db_path() == memory_dir / "memory.db"
