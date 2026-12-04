from __future__ import annotations

from dataclasses import asdict
from typing import Any

from claude_db_memory import db


def main(args: dict[str, Any]) -> dict[str, Any]:
    key = args["id_or_name"]
    conn = db.connect()
    _, m = db.find_memory(conn, key)
    return asdict(m)
