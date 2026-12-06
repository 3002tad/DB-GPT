"""Bounded schema context from the selected connection's Semantic Center."""

import asyncio
import json
import logging
import re

logger = logging.getLogger(__name__)
_COMMON_WORDS = {
    "and", "the", "with", "from", "for", "data", "table",
    "của", "các", "mỗi", "trong", "được", "khi", "theo", "cho", "liệu",
}


def _terms(text):
    words = set(re.findall(r"[^\W_]{3,}", text.casefold())) - _COMMON_WORDS
    return words | {word[:-1] for word in words if len(word) > 4 and word.endswith("s")}


def semantic_context(result, question):
    if result.get("space_status") != "activated" or result.get("status") != "ok":
        return None
    terms = _terms(question)
    ranked = []
    for row in result["items"]:
        if row.get("is_sensitive") or not row.get("is_whitelisted"):
            continue
        table = row["table_name"]
        description = row.get("table_comment") or ""
        name_hits = terms & _terms(table.rsplit(".", 1)[-1])
        description_hits = terms & _terms(description)
        rank = (len(name_hits), len(description_hits))
        if rank == (0, 0):
            continue
        ranked.append((rank, {
            "table": table,
            "description": description[:290],
            "columns": [
                column["column_name"] for column in row.get("columns", [])
                if not column.get("is_sensitive")
            ][:16],
        }))
    ranked.sort(key=lambda item: item[0], reverse=True)
    tables = [row for _, row in ranked[:6]]
    if not tables:
        return None
    return {
        "source": "semantic_center",
        "connection": result["conn_id"],
        "space_id": result["ds_id"],
        "last_sync_at": result.get("last_sync_at"),
        "tables": tables,
    }


async def load_semantic_context(database, question):
    from dbgpt_serve.semantic.reader import SemanticReader

    try:
        result = await asyncio.wait_for(
            asyncio.to_thread(lambda: SemanticReader(database).metadata(limit=50)),
            timeout=3,
        )
        return semantic_context(result, question)
    except Exception as exc:
        logger.warning("Semantic metadata prefetch unavailable: %s", type(exc).__name__)
        return None


def semantic_context_json(context):
    return json.dumps(context, ensure_ascii=False).replace("<", "\\u003c")
