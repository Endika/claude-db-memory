from pathlib import Path

import pytest


@pytest.fixture
def memory_dir(tmp_path: Path, monkeypatch) -> Path:
    """Isolated memory directory for tests."""
    d = tmp_path / "memory"
    d.mkdir()
    monkeypatch.setenv("CLAUDE_DB_MEMORY_DIR", str(d))
    return d


@pytest.fixture
def add(memory_dir):
    """Add a memory through the real operation; keyword overrides replace the defaults."""
    from claude_db_memory.operations.add import main

    def _add(name, **overrides):
        args = {"name": name, "type": "note", "description": "d", "body": "b", "tags": []}
        return main({**args, **overrides})

    return _add
