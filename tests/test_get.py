from claude_db_memory.operations.get import main


def test_get_numeric_name_falls_back_to_name_lookup(add):
    add("a")
    add("77")
    assert main({"id_or_name": "77"})["name"] == "77"
