from __future__ import annotations

from typing import Any

from claude_db_memory import db
from claude_db_memory.md_sync import regenerate_index, write_md
from claude_db_memory.models import Memory, now_iso


def main(args: dict[str, Any]) -> dict[str, Any]:
    now = now_iso()
    m = Memory(
        id=None,
        name=args["name"],
        type=args["type"],
        description=args["description"],
        body=args["body"],
        tags=args.get("tags") or [],
        project=args.get("project"),
        created_at=now,
        updated_at=now,
        source_file=f"memories/{args['name']}.md",
    )
    conn = db.connect()
    new_id = db.insert_memory(conn, m)
    write_md(m)
    regenerate_index(db.all_memories(conn))
    return {"id": new_id, "name": m.name}
