import pytest

from claude_db_memory.md_sync import (
    parse_md_file,
    regenerate_index,
    serialize_memory,
    write_md,
)
from claude_db_memory.models import Memory


def make_memory(name="m1", type_="feedback") -> Memory:
    return Memory(
        id=1,
        name=name,
        type=type_,
        description=f"desc for {name}",
        body="body content",
        tags=["a", "b"],
        project=None,
        created_at="2026-05-05T10:00:00",
        updated_at="2026-05-05T10:00:00",
        source_file=f"memories/{name}.md",
    )


def test_parse_md_file_missing_frontmatter_delimiter(tmp_path):
    f = tmp_path / "broken.md"
    f.write_text("no frontmatter here\nbody only\n")
    with pytest.raises(ValueError, match="missing frontmatter delimiter"):
        parse_md_file(f)


def test_parse_md_file_unterminated_frontmatter(tmp_path):
    f = tmp_path / "broken.md"
    f.write_text('---\nname: "x"\nno closing delimiter\n')
    with pytest.raises(ValueError, match="unterminated frontmatter"):
        parse_md_file(f)


def test_parse_md_file_rejects_yaml_list_for_tags(tmp_path):
    content = """---
name: "x"
type: "note"
description: "d"
tags: [a, b]
project: null
created_at: "2026-05-05T10:00:00"
updated_at: "2026-05-05T10:00:00"
---

body
"""
    f = tmp_path / "bad.md"
    f.write_text(content)
    with pytest.raises(ValueError, match="not valid JSON"):
        parse_md_file(f)


def test_serialize_memory_exact_format():
    m = make_memory()
    m.body = "line one\nline two\n\n"
    m.project = "p"
    assert serialize_memory(m) == (
        "---\n"
        'name: "m1"\n'
        'type: "feedback"\n'
        'description: "desc for m1"\n'
        'tags: ["a", "b"]\n'
        'project: "p"\n'
        'created_at: "2026-05-05T10:00:00"\n'
        'updated_at: "2026-05-05T10:00:00"\n'
        "---\n\n"
        "line one\nline two\n"
    )


def write(tmp_path, text):
    f = tmp_path / "f.md"
    f.write_text(text)
    return f


def test_parse_strips_body_and_skips_blank_frontmatter_lines(tmp_path):
    f = write(
        tmp_path,
        '---\nname: "n"\n\n   \ntype: "note"\ndescription: "d"\n---\n\n\n  body\n\nmore  \n\n',
    )
    m = parse_md_file(f)
    assert m.body == "body\n\nmore"
    assert m.name == "n"


def test_parse_defaults_when_optional_keys_are_absent(tmp_path):
    m = parse_md_file(write(tmp_path, '---\nname: "n"\ntype: "note"\ndescription: "d"\n---\nb\n'))
    assert (m.tags, m.project, m.created_at, m.updated_at) == ([], None, "", "")
    assert m.body == "b"


def test_parse_accepts_unquoted_string_fields(tmp_path):
    f = write(
        tmp_path,
        "---\nname: n\ntype: note\ndescription: a: b\n"
        "created_at: 2026-05-05T10:00:00\nupdated_at: 2026-05-06T10:00:00\n---\nb\n",
    )
    m = parse_md_file(f)
    assert (m.name, m.type, m.description) == ("n", "note", "a: b")
    assert (m.created_at, m.updated_at) == ("2026-05-05T10:00:00", "2026-05-06T10:00:00")


def test_parse_ignores_delimiter_inside_the_opening_line(tmp_path):
    f = write(tmp_path, '---\n---\nname: "n"')
    with pytest.raises(ValueError, match="unterminated"):
        parse_md_file(f)


def test_write_md_writes_serialized_content(memory_dir):
    m = make_memory()
    assert write_md(m) == memory_dir / "memories" / "m1.md"
    assert (memory_dir / "memories" / "m1.md").read_text() == serialize_memory(m)


def test_regenerate_index_exact_output_sorted_newest_first(memory_dir):
    old = make_memory("old", "project")
    old.updated_at = "2026-01-01T00:00:00"
    new = make_memory("new", "project")
    new.updated_at = "2026-02-01T00:00:00"
    fb = make_memory("fb", "feedback")
    path = regenerate_index([old, new, fb])
    assert path == memory_dir / "MEMORY.md"
    assert path.read_text() == (
        "# Memory Index\n"
        "\n"
        "## feedback\n"
        "- [fb](memories/fb.md) — desc for fb\n"
        "\n"
        "## project\n"
        "- [new](memories/new.md) — desc for new\n"
        "- [old](memories/old.md) — desc for old\n"
    )


def test_parse_stops_at_the_first_closing_delimiter(tmp_path):
    f = write(
        tmp_path,
        '---\nname: "n"\ntype: "note"\ndescription: "d"\n---\nabove\n---\nbelow\n',
    )
    assert parse_md_file(f).body == "above\n---\nbelow"


def test_parse_requires_the_mandatory_keys(tmp_path):
    with pytest.raises(KeyError, match="name"):
        parse_md_file(write(tmp_path, "---\n\n---\nbody\n"))
