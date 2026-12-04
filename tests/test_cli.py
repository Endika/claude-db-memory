import json
import re

import pytest

from claude_db_memory import cli
from claude_db_memory.cli import _emit, build_parser
from claude_db_memory.cli import main as cli_main


def test_emit_json_is_indented(capsys):
    _emit({"a": 1}, True)
    assert capsys.readouterr().out == '{\n  "a": 1\n}\n'


OPS = ["add", "get", "list_", "delete", "search", "update", "reindex", "verify", "export"]

DISPATCH = [
    (
        ["add", "--name", "n", "--type", "t", "--description", "d", "--body", "b"]
        + ["--tags", "x, y", "--project", "p"],
        "add",
        {
            "name": "n",
            "type": "t",
            "description": "d",
            "body": "b",
            "tags": ["x", "y"],
            "project": "p",
        },
    ),
    (["list"], "list_", {"type": None, "project": None, "limit": 20, "offset": 0}),
    (
        ["list", "--type", "note", "--project", "p", "--limit", "3", "--offset", "4"],
        "list_",
        {"type": "note", "project": "p", "limit": 3, "offset": 4},
    ),
    (["delete", "k"], "delete", {"id_or_name": "k"}),
    (["search", "q"], "search", {"query": "q", "type": None, "project": None, "limit": 10}),
    (
        ["search", "q", "--type", "note", "--project", "p", "--limit", "2"],
        "search",
        {"query": "q", "type": "note", "project": "p", "limit": 2},
    ),
    (
        ["update", "k", "--description", "d", "--body", "b", "--project", "p", "--type", "note"],
        "update",
        {
            "id_or_name": "k",
            "fields": {"description": "d", "body": "b", "project": "p", "type": "note"},
        },
    ),
    (
        ["update", "k", "--tags", "a,b"],
        "update",
        {"id_or_name": "k", "fields": {"tags": ["a", "b"]}},
    ),
    (["reindex"], "reindex", {}),
    (["verify", "--fix"], "verify", {"fix": True}),
    (["export"], "export", {}),
]


@pytest.mark.parametrize(("argv", "op", "expected"), DISPATCH)
def test_dispatch_calls_only_the_matching_operation(argv, op, expected, monkeypatch, capsys):
    calls = []
    for name in OPS:
        module = getattr(cli, f"{name.rstrip('_')}_op")
        monkeypatch.setattr(
            module, "main", lambda args, name=name: calls.append((name, args)) or {"ok": 1}
        )
    assert cli_main(argv) == 0
    assert calls == [(op, expected)]
    assert capsys.readouterr().out == "ok: 1\n"


def test_json_flag_after_the_subcommand_switches_to_json(memory_dir, capsys):
    assert cli_main(["list", "--json"]) == 0
    assert json.loads(capsys.readouterr().out) == {"items": [], "total": 0}


def test_missing_memory_returns_one_with_error_on_stderr(memory_dir, capsys):
    assert cli_main(["get", "ghost"]) == 1
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err == "error: 'Memory not found: ghost'\n"


def test_invalid_input_returns_two_with_error_on_stderr(memory_dir, capsys):
    rc = cli_main(["add", "--name", "Bad", "--type", "note", "--description", "d", "--body", "b"])
    assert rc == 2
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err.startswith("error: Invalid memory name 'Bad'")


REQUIRED = [
    (["add", "--type", "note", "--description", "d", "--body", "b"], "--name"),
    (["add", "--name", "n", "--description", "d", "--body", "b"], "--type"),
    (["add", "--name", "n", "--type", "note", "--body", "b"], "--description"),
    (["add", "--name", "n", "--type", "note", "--description", "d"], "--body"),
    ([], "cmd"),
]


@pytest.mark.parametrize(("argv", "missing"), REQUIRED)
def test_missing_required_argument_returns_two_and_names_it(argv, missing, memory_dir, capsys):
    assert cli_main(argv) == 2
    err = capsys.readouterr().err
    assert f"the following arguments are required: {missing}" in err


@pytest.mark.parametrize(
    "argv",
    [
        ["get", "k"],
        ["delete", "k"],
        ["search", "q"],
        ["update", "k"],
        ["reindex"],
        ["verify"],
    ],
)
def test_every_subcommand_accepts_the_json_flag(argv):
    assert build_parser().parse_args([*argv, "--json"]).json is True
    assert build_parser().parse_args(argv).json is False


def test_help_returns_zero(capsys):
    assert cli_main(["--help"]) == 0
    assert "usage: memory" in capsys.readouterr().out


def test_help_texts_and_prog():
    parser = build_parser()
    assert parser.prog == "memory"
    top = parser.format_help()
    assert re.search(r"--json\s+Output JSON\n", top)
    sub = next(a for a in parser._actions if a.dest == "cmd")
    assert sorted(sub.choices) == sorted(
        ["add", "get", "list", "delete", "search", "update", "reindex", "verify", "export"]
    )
    add_help = sub.choices["add"].format_help()
    assert re.search(r"--tags TAGS\s+comma-separated\n", add_help)
    assert re.search(r"--json\s+Output JSON\n", add_help)
    assert re.search(r"--json\s+Output JSON\n", sub.choices["export"].format_help())
