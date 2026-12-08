"""Scope carried into synthesis must preserve nested filters and rank criteria."""

import importlib.util
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location(
    "scope_under_test", ROOT / "src/dbgpt_app/openapi/api_v1/tools/sql_result_scope.py"
)
scope = importlib.util.module_from_spec(spec)
spec.loader.exec_module(scope)


class NestedScopeTests(unittest.TestCase):
    def test_nested_cohort_outcome_and_ranks_remain_distinct(self):
        query = """WITH starts AS (
          SELECT session_id, MIN(occurred_at) AS started FROM demo.events
          WHERE occurred_at >= TIMESTAMPTZ '2026-10-01' AND occurred_at < TIMESTAMPTZ '2026-11-01'
          GROUP BY session_id), linked AS (
          SELECT *, EXISTS(SELECT 1 FROM demo.orders o WHERE o.session_id=s.session_id
            AND o.created_at>=s.started AND o.created_at<s.started+INTERVAL '24 hours') AS has_order
          FROM starts s)
          SELECT session_id, DENSE_RANK() OVER(ORDER BY started DESC) AS rank_by_start FROM linked"""
        result = scope.describe_sql_result_scope(
            query, ["session_id", "rank_by_start"], [["a", 1]], dialect="postgresql"
        )
        self.assertIn("DENSE_RANK", result["field_definitions"]["rank_by_start"])
        contexts = str(result["query_contexts"])
        self.assertIn("2026-10-01", contexts)
        self.assertIn("24", contexts)
        self.assertIn("o.created_at <", contexts)
        self.assertNotIn("time_window", result)  # no invented outer WHERE

    def test_unbounded_outcome_is_not_given_a_horizon(self):
        result = scope.describe_sql_result_scope(
            "SELECT EXISTS(SELECT 1 FROM orders o WHERE o.created_at >= s.started) AS ok FROM sessions s",
            ["ok"],
            [[True]],
            dialect="postgresql",
        )
        observed = str(result["query_contexts"]["blocks"])
        self.assertNotIn("INTERVAL", observed)
        self.assertNotIn("created_at <", observed)

    def test_more_than_six_metric_definitions_keep_tail_rank(self):
        columns = [f"n{i}" for i in range(9)]
        query = (
            "SELECT "
            + ", ".join("COUNT(*) AS " + name for name in columns)
            + " FROM sessions"
        )
        result = scope.describe_sql_result_scope(
            query, columns, [[1] * 9], dialect="postgresql"
        )
        self.assertIn("n8", result["field_definitions"])

    def test_time_parameter_cte_keeps_literal_cutoff(self):
        result = scope.describe_sql_result_scope(
            "WITH p AS (SELECT TIMESTAMPTZ '2026-11-01' AS cutoff, INTERVAL '24 hours' AS wait) SELECT cutoff FROM p",
            ["cutoff"],
            [],
            dialect="postgresql",
        )
        self.assertIn("2026-11-01", str(result["query_contexts"]))
        self.assertIn("24", str(result["query_contexts"]))

    def test_followup_inventory_keeps_nested_context(self):
        from datetime import datetime, timezone
        from types import SimpleNamespace
        from dbgpt_app.openapi.api_v1.tools.session_evidence import _entry

        contexts = {
            "blocks": [
                {"block": 1, "where": "o.created_at < s.started + interval 24 hour"}
            ],
            "partial": False,
        }
        artifact = SimpleNamespace(
            artifact_id="sql-test",
            type="sql",
            execution=SimpleNamespace(run_id="run"),
            created_at=datetime.now(timezone.utc),
            metadata={"query_contexts": contexts},
            input_artifact_ids=[],
        )
        self.assertEqual(_entry(artifact)["recorded_scope"]["query_contexts"], contexts)


if __name__ == "__main__":
    unittest.main()
