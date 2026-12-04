from claude_db_memory.operations.add import main as add_main
from claude_db_memory.operations.list_ import main


def seed(memory_dir):
    add_main(
        {
            "name": "fb1",
            "type": "feedback",
            "description": "d",
            "body": "b",
            "tags": [],
            "project": "p1",
        }
    )
    add_main(
        {
            "name": "fb2",
            "type": "feedback",
            "description": "d",
            "body": "b",
            "tags": [],
            "project": "p2",
        }
    )
    add_main(
        {
            "name": "pr1",
            "type": "project",
            "description": "d",
            "body": "b",
            "tags": [],
            "project": "p1",
        }
    )


def test_list_default_limit_is_twenty(add):
    for i in range(25):
        add(f"n{i}")
    res = main({})
    assert (len(res["items"]), res["total"]) == (20, 25)


def test_list_offset_and_limit_none_use_defaults(add):
    for i in range(25):
        add(f"n{i}")
    res = main({"limit": None, "offset": 22})
    assert len(res["items"]) == 3
    res = main({"limit": "2", "offset": "1"})
    assert len(res["items"]) == 2


def test_list_total_ignores_pagination_and_honours_both_filters(memory_dir):
    seed(memory_dir)
    res = main({"type": "feedback", "project": "p1", "limit": 1})
    assert res["total"] == 1
    assert [i["name"] for i in res["items"]] == ["fb1"]
    assert main({"type": "project", "project": "p2"}) == {"items": [], "total": 0}
