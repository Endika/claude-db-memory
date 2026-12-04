from __future__ import annotations

from typing import Any

from claude_db_memory import db


def main(args: dict[str, Any]) -> dict[str, Any]:
    query = args["query"]
    type_ = args.get("type")
    project = args.get("project")
    limit = int(args.get("limit") or 10)
    conn = db.connect()
    sql = """
        SELECT m.id, m.name, m.type, m.description, m.project,
               snippet(memories_fts, -1, '[', ']', '...', 10) AS snippet,
               bm25(memories_fts) AS score
        FROM memories_fts
        JOIN memories m ON m.id = memories_fts.rowid
        WHERE memories_fts MATCH ?
    """
    params: list = [query]
    if type_:
        # SQL keywords and identifiers are case-insensitive
        sql += " AND m.type = ?"  # pragma: no mutate
        params.append(type_)
    if project:
        # SQL keywords and identifiers are case-insensitive
        sql += " AND m.project = ?"  # pragma: no mutate
        params.append(project)
    # SQL keywords and identifiers are case-insensitive
    sql += " ORDER BY score LIMIT ?"  # pragma: no mutate
    params.append(limit)
    rows = conn.execute(sql, params).fetchall()
    items = [dict(r) for r in rows]
    return {"items": items}
