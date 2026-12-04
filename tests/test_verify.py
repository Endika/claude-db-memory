import pytest

from claude_db_memory.config import md_dir
from claude_db_memory.operations.verify import main


def test_verify_detects_orphan_file(memory_dir):
    md_dir().mkdir(parents=True, exist_ok=True)
    (md_dir() / "ghost.md").write_text(
        '---\nname: "ghost"\ntype: "note"\ndescription: "x"\n'
        'tags: []\nproject: null\ncreated_at: "2026-05-05T10:00:00"\n'
        'updated_at: "2026-05-05T10:00:00"\n---\n\nbody\n'
    )
    res = main({})
    assert "ghost" in res["orphan_files"]


def edit_md(name, old, new):
    md = md_dir() / f"{name}.md"
    md.write_text(md.read_text().replace(old, new))


@pytest.mark.parametrize(
    ("create", "old", "new"),
    [
        ({"type": "note"}, '"note"', '"project"'),
        ({"tags": ["a"]}, '["a"]', '["b"]'),
    ],
    ids=["type", "tags"],
)
def test_verify_detects_drift_in_each_compared_field(add, create, old, new):
    add("v1", **create)
    edit_md("v1", old, new)
    assert main({})["drift"] == ["v1"]


def test_verify_ignores_whitespace_around_body_and_unrelated_fields(add):
    add("v1", body="text")
    edit_md("v1", "text", "  text  \n\n")
    assert main({})["drift"] == []


def test_verify_lists_are_sorted(add):
    for name in ("b", "a", "c"):
        add(name)
        (md_dir() / f"{name}.md").unlink()
    for name in ("z", "y"):
        (md_dir() / f"{name}.md").write_text("x")
    res = main({})
    assert res["orphan_rows"] == ["a", "b", "c"]
    assert res["orphan_files"] == ["y", "z"]


def test_verify_checks_every_file_and_sorts_drift(add):
    for name in ("b", "a", "c"):
        add(name)
    edit_md("b", '"d"', '"changed"')
    (md_dir() / "a.md").write_text("garbage")
    (md_dir() / "c.md").write_text("garbage")
    assert main({})["drift"] == ["a", "b", "c"]


def test_verify_fix_note_text(add):
    res = main({"fix": True})
    assert res["fix_note"] == (
        "Auto-fix is not yet implemented (planned for v0.2). "
        "To resolve drift now: edit .md files to the desired state and run "
        "`memory reindex`. To resolve orphan rows: run `memory export`. "
        "To resolve orphan files: run `memory reindex`."
    )
    assert res["fix_applied"] is False
