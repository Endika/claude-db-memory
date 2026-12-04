from claude_db_memory import db
from claude_db_memory.operations.add import main


def test_add_stores_every_field_and_source_file(memory_dir):
    res = main(
        {
            "name": "x3",
            "type": "project",
            "description": "desc",
            "body": "text",
            "tags": ["a", "b"],
            "project": "p",
        }
    )
    got = db.get_by_id(db.connect(), res["id"])
    assert (got.type, got.description, got.body, got.tags, got.project) == (
        "project",
        "desc",
        "text",
        ["a", "b"],
        "p",
    )
    assert got.source_file == "memories/x3.md"
    assert got.created_at == got.updated_at != ""
    assert res == {"id": res["id"], "name": "x3"}
