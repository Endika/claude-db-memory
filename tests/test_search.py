from claude_db_memory.operations.add import main as add_main
from claude_db_memory.operations.search import main


def seed():
    add_main(
        {
            "name": "feedback_commits",
            "type": "feedback",
            "description": "Never run git writes",
            "body": "User runs git operations themselves",
            "tags": ["git"],
            "project": None,
        }
    )
    add_main(
        {
            "name": "project_tramita",
            "type": "project",
            "description": "Tramita lives in tramita-web",
            "body": "Frontend module is in tramita-web repo",
            "tags": ["frontend"],
            "project": "tramita",
        }
    )


def test_search_filter_by_type(memory_dir):
    seed()
    res = main({"query": "tramita", "type": "feedback"})
    assert res["items"] == []


def test_search_filter_by_project(memory_dir):
    seed()
    assert main({"query": "tramita", "project": "other"})["items"] == []
    assert [i["name"] for i in main({"query": "tramita", "project": "tramita"})["items"]] == [
        "project_tramita"
    ]


def test_search_filters_combine(memory_dir):
    seed()
    res = main({"query": "tramita", "type": "project", "project": "tramita"})
    assert len(res["items"]) == 1


def test_search_limit_defaults_to_ten_and_can_be_set(add):
    for i in range(12):
        add(f"n{i}", body="needle")
    assert len(main({"query": "needle"})["items"]) == 10
    assert len(main({"query": "needle", "limit": 3})["items"]) == 3
    assert len(main({"query": "needle", "limit": None})["items"]) == 10
