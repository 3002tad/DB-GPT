"""Real tool patches and set-query evidence, without calling an LLM."""

import json
from concurrent.futures import ThreadPoolExecutor

import pytest

from dbgpt_app.openapi.api_v1.tools.todowrite import make_todowrite
from dbgpt_app.openapi.api_v1.tools.sql_result_scope import describe_sql_result_scope
from dbgpt_app.openapi.api_v1.tools.session_evidence import _safe_metadata, SCOPE_FIELDS


@pytest.mark.parametrize("operator", ["UNION ALL", "UNION", "INTERSECT", "EXCEPT"])
def test_set_branches_do_not_promote_independent_scopes(operator):
    result = describe_sql_result_scope(
        "WITH ranked AS (SELECT source, DENSE_RANK() OVER (ORDER BY COUNT(*) DESC) AS r "
        "FROM events WHERE happened_at >= DATE '2026-10-01' GROUP BY source) "
        "SELECT source, r FROM ranked WHERE r < 3 "
        f"{operator} SELECT source, 0 AS r FROM events WHERE dataset_id = 'other'",
        ["source", "r"], [["facebook", 1]], dialect="postgresql",
    )
    assert result["scope"]["dataset"] == {"status": "unknown"}
    assert "parameters" not in result
    branches = result["set_operation"]["branches"]
    assert "r < 3" in branches[0]["where"]
    assert "other" in branches[1]["where"]
    assert "2026-10-01" in str(result["query_contexts"])
    assert "DENSE_RANK" in str(result["query_contexts"])
    assert "set_operation" in SCOPE_FIELDS
    assert "other" in str(_safe_metadata(result["set_operation"]))


def test_nested_sets_and_cte_horizon_remain_separate():
    result = describe_sql_result_scope(
        "WITH p AS (SELECT TIMESTAMP '2026-11-01' AS cutoff, INTERVAL '24 hours' AS horizon) "
        "SELECT 1 AS n UNION ALL (SELECT 2 AS n EXCEPT SELECT 3 AS n) LIMIT 5",
        ["n"], [[1]], dialect="postgresql",
    )
    assert len(result["set_operation"]["branches"]) == 3
    assert len(result["set_operation"]["operators"]) == 2
    assert "5" in result["set_operation"]["limit"]
    assert "horizon" in str(result["query_contexts"])
    assert "SELECT 3" not in str(result["set_operation"]["branches"][0])


def test_parallel_patches_preserve_unrelated_tasks_and_evidence():
    plan, published = [], []
    tool = make_todowrite(plan, published.append)
    tool(json.dumps([
        {"content": "definitions", "status": "in_progress", "evidence_ids": ["kb-1"]},
        {"content": "coverage", "status": "in_progress"},
        {"content": "answer", "kind": "final_response"},
    ]))
    ids = [item["id"] for item in plan]
    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(lambda task_id: tool(
            json.dumps([{"id": task_id, "status": "completed"}]), update_mode="merge"
        ), ids[:2]))
    assert all("__todos__" in json.loads(result) for result in results)
    assert [item["status"] for item in plan] == ["completed", "completed", "pending"]
    assert plan[0]["evidence_ids"] == ["kb-1"]
    assert plan[2]["kind"] == "final_response"
    assert [item["id"] for item in plan] == ids
    assert published[0][0]["status"] == "in_progress"
    tool(json.dumps([{"id": ids[0], "content": "definitions checked"}]))
    assert plan[0]["id"] == ids[0]
    assert len(plan) == 3


def test_invalid_patch_is_atomic_and_new_plan_is_explicit():
    plan = []
    tool = make_todowrite(plan, lambda *_: None)
    tool('[{"content":"first"},{"content":"second"}]')
    before = json.dumps(plan)
    result = json.loads(tool(json.dumps([
        {"id": plan[0]["id"], "status": "completed"},
        {"id": "missing", "status": "completed"},
    ]), update_mode="merge"))
    assert result["success"] is False
    assert json.dumps(plan) == before
    tool('[{"content":"new work"}]', update_mode="replace")
    assert len(plan) == 1 and plan[0]["content"] == "new work"


def test_duplicate_task_ids_cannot_silently_overwrite():
    plan = []
    tool = make_todowrite(plan, lambda *_: None)
    result = json.loads(tool('[{"id":"a","content":"A"},{"id":"a","content":"B"}]'))
    assert result["success"] is False
    assert plan == []


def test_set_scope_is_bounded_and_parenthesized_queries_are_supported():
    sql = " UNION ALL ".join(f"SELECT {i} AS n" for i in range(20))
    result = describe_sql_result_scope(sql, ["n"], [], dialect="postgresql")
    assert result["set_operation"]["partial"] is True
    assert len(result["set_operation"]["branches"]) <= 12
    wrapped = describe_sql_result_scope(
        "(SELECT 1 AS n UNION ALL SELECT 2 AS n)", ["n"], [], dialect="postgresql"
    )
    assert len(wrapped["set_operation"]["branches"]) == 2


def test_legacy_task_without_priority_can_be_updated_and_cancelled_is_excluded():
    plan = [{"content": "legacy", "status": "pending"}]
    tool = make_todowrite(plan, lambda *_: None)
    tool('[{"content":"legacy","status":"completed"}]')
    result = json.loads(tool('[{"content":"not needed","status":"cancelled"}]', update_mode="merge"))
    assert result["chunks"][0]["content"] == "Todo list updated: 1/1 completed"
