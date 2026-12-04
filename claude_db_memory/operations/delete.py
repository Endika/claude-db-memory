from __future__ import annotations

from typing import Any

from claude_db_memory import db
from claude_db_memory.md_sync import delete_md, regenerate_index


def main(args: dict[str, Any]) -> dict[str, Any]:
    key = args["id_or_name"]
    conn = db.connect()
    id_, m = db.find_memory(conn, key)
    db.delete_memory(conn, id_)
    delete_md(m.name)
    regenerate_index(db.all_memories(conn))
    return {"deleted": True, "name": m.name}
