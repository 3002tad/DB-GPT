"""Describe evidence from an executed SQL statement and its returned rows."""

import re
from typing import Any, Sequence

import sqlglot
from sqlglot import exp
from sqlglot.optimizer.scope import traverse_scope

_MAX_ITEMS = 6
_ISO_DATE_START = re.compile(r"^\d{4}-\d{2}-\d{2}(?:[ T]|$)")


def _sql_text(expression: exp.Expression, dialect: str) -> str:
    text = expression.sql(dialect=dialect, comments=False)
    return text if len(text) <= 240 else text[:240] + " …"


def _dataset_result(
    select: exp.Select, columns: Sequence[str], rows: Sequence[Any]
) -> dict:
    # A constant or computed expression aliased as dataset_id is not lineage.
    direct_names = {
        field.alias_or_name
        for field in select.expressions
        if isinstance(field.unalias(), exp.Column)
        and field.unalias().name == "dataset_id"
    }
    positions = [i for i, name in enumerate(columns) if name in direct_names]
    if len(positions) != 1 or columns.count(columns[positions[0]]) != 1 or not rows:
        return {}

    position = positions[0]
    values = {}
    partial = len(rows) > 128
    for row in rows[:128]:
        value = row[position] if position < len(row) else None
        if (type(value) is int or isinstance(value, str)) and len(str(value)) <= 80:
            values[str(value)] = None
        else:
            # NULL can be an aggregate subtotal or a row without a source key.
            partial = True
        if len(values) > _MAX_ITEMS:
            partial = True
            break
    if not values:
        return {}
    return {
        "returned_ids": list(values)[:_MAX_ITEMS],
        "returned_ids_partial": partial,
    }


def _literal_dataset_filter(terms: list[exp.Expression]) -> list[str]:
    for term in terms:
        if isinstance(term, exp.EQ):
            if isinstance(term.this, exp.Column) and term.this.name == "dataset_id":
                values = [term.expression]
            elif (
                isinstance(term.expression, exp.Column)
                and term.expression.name == "dataset_id"
            ):
                values = [term.this]
            else:
                continue
        elif (
            isinstance(term, exp.In)
            and isinstance(term.this, exp.Column)
            and term.this.name == "dataset_id"
        ):
            values = term.expressions
        else:
            continue
        if 0 < len(values) <= _MAX_ITEMS and all(
            isinstance(value, exp.Literal)
            and (value.is_string or value.is_int)
            and len(value.this) <= 80
            for value in values
        ):
            return list(dict.fromkeys(value.this for value in values))
    return []


def _has_date_literal(expression: exp.Expression) -> bool:
    return any(
        value.is_string and _ISO_DATE_START.match(value.this)
        for value in expression.find_all(exp.Literal)
    )


def _field_definitions(query: exp.Select, columns: Sequence[str], dialect: str) -> dict:
    """Retain each metric's own SQL expression, including local FILTER or subquery."""
    if len(columns) != len(query.expressions) or any(
        field.is_star for field in query.expressions
    ):
        return {}
    definitions = {}
    for column, field in zip(columns, query.expressions):
        expression = field.unalias()
        if columns.count(column) != 1 or not expression.find(
            exp.AggFunc, exp.Subquery, exp.Window
        ):
            continue
        definitions[column] = _sql_text(expression, dialect)
        if len(definitions) == 12:
            break
    return definitions


def describe_sql_result_scope(
    sql: str, columns: Sequence[str], rows: Sequence[Any], *, dialect: str | None
) -> dict:
    """Record query scope without assigning catalog meaning or issuing extra SQL."""
    dataset = {"status": "unknown"}
    scope: dict[str, Any] = {"dataset": dataset}
    evidence = {"scope": scope}
    if len(sql) > 32_000:
        return evidence
    dialect = {"postgresql": "postgres", "mssql": "tsql"}.get(dialect, dialect)
    try:
        query = sqlglot.parse_one(sql, read=dialect)
        while isinstance(query, exp.Subquery):
            query = query.this
        sources = traverse_scope(query)
        relations = dict.fromkeys(
            ".".join(part.sql(dialect=dialect) for part in source.parts)
            for block in sources
            for _, source in block.selected_sources.values()
            if isinstance(source, exp.Table) and isinstance(source.this, exp.Identifier)
        )
    except (sqlglot.errors.SqlglotError, ValueError, RecursionError):
        return evidence
    if relations:
        scope["relations"] = list(relations)[:_MAX_ITEMS]
        if len(relations) > _MAX_ITEMS:
            scope["relations_partial"] = True
    if isinstance(query, exp.Select):
        if returned := _dataset_result(query, columns, rows):
            dataset.update(status="returned_values", **returned)

        if where := query.args.get("where"):
            evidence["parameters"] = {"top_level_where": _sql_text(where.this, dialect)}
            predicate = where.this.unnest()
            terms = (
                [term.unnest() for term in predicate.flatten()]
                if isinstance(predicate, exp.And)
                else [predicate]
            )
            # Only a simple one-source query can establish its full dataset filter.
            # Scalar subqueries, CTEs and joins can have independent scopes.
            if len(sources) == 1 and len(relations) == 1 and not query.args.get("joins"):
                if filtered := _literal_dataset_filter(terms):
                    dataset.update(status="sql_filter", filter_ids=filtered)
            date_terms = [
                _sql_text(term, dialect)
                for term in terms
                if isinstance(term, (exp.EQ, exp.GT, exp.GTE, exp.LT, exp.LTE, exp.Between))
                and _has_date_literal(term)
            ]
            if date_terms:
                evidence["time_window"] = {
                    "top_level_date_predicates": date_terms[:_MAX_ITEMS]
                }

        grain = {}
        group = query.args.get("group")
        if group and group.expressions and not set(group.args) - {"expressions"}:
            grain["group_by"] = [
                _sql_text(key, dialect) for key in group.expressions[:_MAX_ITEMS]
            ]
        if len(columns) == len(query.expressions):
            distinct_counts = {
                name: _sql_text(field.unalias().this, dialect)
                for name, field in zip(columns, query.expressions)
                if isinstance(field.unalias(), exp.Count)
                and isinstance(field.unalias().this, exp.Distinct)
                and columns.count(name) == 1
            }
            if distinct_counts:
                grain["distinct_count_keys"] = dict(
                    list(distinct_counts.items())[:_MAX_ITEMS]
                )
        if grain:
            evidence["grain"] = grain
        if definitions := _field_definitions(query, columns, dialect):
            evidence["field_definitions"] = definitions
    elif isinstance(query, exp.SetOperation):
        # Returned rows cannot be attributed to a branch (especially totals).
        # Keep branch scopes separate instead of promoting any filter globally.
        branches, operators = [], []
        partial = False

        def visit(node, path="root"):
            nonlocal partial
            if len(branches) >= 12 or path.count(".") > 32:
                partial = True
                return
            if isinstance(node, exp.Subquery):
                visit(node.this, path)
            elif isinstance(node, exp.SetOperation):
                if len(operators) < 12:
                    operators.append({"path": path, "operator": node.key.upper(),
                                      "distinct": node.args.get("distinct", True)})
                else:
                    partial = True
                visit(node.this, path + ".left")
                visit(node.expression, path + ".right")
            elif isinstance(node, exp.Select):
                item = {"path": path, "projection": [_sql_text(field, dialect) for field in node.expressions[:12]]}
                if len(node.expressions) > 12:
                    item["partial"] = True
                for key in ("where", "group", "having", "qualify", "order", "limit"):
                    if clause := node.args.get(key):
                        item[key] = _sql_text(clause, dialect)
                branches.append(item)
            else:
                partial = True

        visit(query)
        evidence["set_operation"] = {
            "operators": operators, "branches": branches,
            "partial": partial or any(item.get("partial") or "\u2026" in str(item) for item in branches),
            "meaning": "Separate SQL branches; returned rows are not attributed to a branch and branch filters do not establish a global dataset scope.",
        }
        for key in ("order", "limit", "offset"):
            if clause := query.args.get(key):
                evidence["set_operation"][key] = _sql_text(clause, dialect)
        if "\u2026" in str(evidence["set_operation"]):
            evidence["set_operation"]["partial"] = True
    # Observe nested predicates; do not invent business definitions or horizons.
    contexts = []
    for block in sources:
        select = block.expression
        if not isinstance(select, exp.Select):
            continue
        item = {}
        if definitions := _field_definitions(
            select, [field.alias_or_name for field in select.expressions], dialect
        ):
            item["field_definitions"] = definitions
        if where := select.args.get("where"):
            item["where"] = _sql_text(where.this, dialect)
        joins = [
            join.args["on"]
            for join in select.args.get("joins", [])
            if join.args.get("on") is not None
        ]
        if joins:
            item["join_on"] = [_sql_text(on, dialect) for on in joins[:4]]
            if len(joins) > 4:
                item["partial"] = True
        time_expressions = {
            field.alias_or_name: _sql_text(field.unalias(), dialect)
            for field in select.expressions
            if field.alias_or_name
            and (_has_date_literal(field) or field.find(exp.Interval))
        }
        if time_expressions:
            item["time_expressions"] = dict(list(time_expressions.items())[:4])
            if len(time_expressions) > 4:
                item["partial"] = True
        if item:
            item["block"] = len(contexts) + 1
            contexts.append(item)
    if contexts:
        evidence["query_contexts"] = {
            "blocks": contexts[:8],
            "partial": len(contexts) > 8
            or any(item.get("partial") or " …" in str(item) for item in contexts),
            "meaning": "Observed SQL predicates only. Read captured SQL for full CTE lineage, cohort and outcome horizon; no business meaning or missing upper bound is inferred.",
        }
    return evidence
