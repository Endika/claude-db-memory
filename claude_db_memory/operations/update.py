from __future__ import annotations

from dataclasses import asdict
from typing import Any

from claude_db_memory import db
from claude_db_memory.md_sync import regenerate_index, write_md
from claude_db_memory.models import now_iso


def main(args: dict[str, Any]) -> dict[str, Any]:
    key = args["id_or_name"]
    fields = dict(args["fields"])
    fields["updated_at"] = now_iso()
    conn = db.connect()
    id_, _ = db.find_memory(conn, key)
    db.update_memory(conn, id_, fields)
    updated = db.get_by_id(conn, id_)
    if updated is None:
        raise RuntimeError(f"Memory disappeared after update: {key}")
    write_md(updated)
    regenerate_index(db.all_memories(conn))
    return asdict(updated)
