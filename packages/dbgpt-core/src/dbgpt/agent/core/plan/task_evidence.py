"""Small evidence checks for planned tasks, without another model call."""

import json
import re
from typing import Optional, Set, Tuple

import sqlparse
from sqlparse import tokens as T
from sqlparse.sql import Identifier, IdentifierList, Parenthesis

MISSING_DEPENDENCY_EVIDENCE = "MISSING_DEPENDENCY_EVIDENCE"


def replayable_sql_result(result: Optional[str]) -> bool:
    """Retry SELECT results only; datasource permissions remain authoritative."""
    try:
        payload = json.loads(result)
        sql = payload.get("sql") if isinstance(payload, dict) else None
        if not isinstance(sql, str):
            return False
        statements = sqlparse.parse(sql)
        return bool(statements) and all(
            statement.get_type() == "SELECT"
            and not any(
                (token.ttype in T.Keyword.DML and token.normalized != "SELECT")
                or (token.ttype in T.Keyword and token.normalized == "INTO")
                for token in statement.flatten()
            )
            for statement in statements
        )
    except (TypeError, ValueError):
        return False


def _relations(sql: str) -> Set[Tuple[str, str]]:
    """Read FROM/JOIN sources, including subqueries and CTE definitions.

    Ignore strings/comments so mentioning a system catalog in a value does not
    turn a data query into discovery. Unknown sources are kept as non-catalog.
    """
    sources: Set[Tuple[str, str]] = set()
    ctes: Set[str] = set()

    def add_source(token):
        if isinstance(token, IdentifierList):
            for item in token.get_identifiers():
                add_source(item)
        elif isinstance(token, Identifier):
            if not any(isinstance(t, Parenthesis) for t in token.tokens):
                sources.add(
                    (
                        (token.get_parent_name() or "").lower(),
                        (token.get_real_name() or token.value).lower(),
                    )
                )
        elif not isinstance(token, Parenthesis):
            sources.add(("", token.value.lower()))

    def walk(group):
        tokens = [
            t for t in group.tokens if not t.is_whitespace and t.ttype not in T.Comment
        ]
        for index, token in enumerate(tokens):
            if token.ttype in T.Keyword.CTE and index + 1 < len(tokens):
                definitions = tokens[index + 1]
                items = (
                    definitions.get_identifiers()
                    if isinstance(definitions, IdentifierList)
                    else [definitions]
                )
                for item in items:
                    if isinstance(item, Identifier):
                        ctes.add((item.get_real_name() or "").lower())
            if (
                token.ttype in T.Keyword
                and (token.normalized == "FROM" or token.normalized.endswith("JOIN"))
                and index + 1 < len(tokens)
            ):
                add_source(tokens[index + 1])
            if token.is_group:
                walk(token)

    for statement in sqlparse.parse(sql):
        walk(statement)
    return {source for source in sources if source[0] or source[1] not in ctes}


def is_catalog_query(sql: str) -> bool:
    """Recognize queries whose physical relations are all system catalogs."""
    sources = _relations(sql)
    return bool(sources) and all(
        schema in {"information_schema", "pg_catalog", "sys"}
        or (not schema and table in {"sqlite_master", "sqlite_schema"})
        for schema, table in sources
    )


def discovery_does_not_answer_task(sql: str, goal: str) -> bool:
    """Reject schema-only evidence for a data task; allow metadata tasks.

    This is a narrow check, not certification that arbitrary SQL answers an
    arbitrary question. Explicit requested data SQL takes precedence over
    prose that also suggests checking the schema first.
    """
    if not is_catalog_query(sql):
        return False
    requested_sql = re.search(r"\b(?:SELECT|WITH)\b", goal, re.IGNORECASE)
    if requested_sql and any(
        schema not in {"information_schema", "pg_catalog", "sys"}
        and table not in {"sqlite_master", "sqlite_schema"}
        for schema, table in _relations(goal[requested_sql.start() :])
    ):
        return True
    metadata_goal = re.search(
        r"\b(schema|metadata|information_schema|pg_catalog|sqlite_master|"
        r"sqlite_schema|table names?|column names?|columns?|data types?|"
        r"primary keys?|foreign keys?|indexes|constraints)\b|"
        r"\b(list|show|describe|discover|enumerate|inspect)\b.{0,45}\btables?\b|"
        r"cấu trúc|siêu dữ liệu|tên bảng|tên cột|kiểu dữ liệu|khóa chính|"
        r"khoá chính|khóa ngoại|khoá ngoại|liệt kê.{0,35}bảng|"
        r"表结构|元数据|列名|表名|数据库结构",
        goal,
        re.IGNORECASE | re.DOTALL,
    )
    return metadata_goal is None


def missing_evidence_response(text: str) -> bool:
    """Recognize the explicit handoff signal and the legacy exact fallback."""
    answer = re.sub(
        r"<think>.*?</think>", "", text, flags=re.DOTALL | re.IGNORECASE
    ).strip()
    answer = re.sub(
        r"(?P<fence>`{3,})vis-thinking\b.*?(?P=fence)", "", answer, flags=re.DOTALL
    ).strip()
    return answer.startswith(MISSING_DEPENDENCY_EVIDENCE) or answer.rstrip(".! ") == (
        "Did not find the information you want"
    )
