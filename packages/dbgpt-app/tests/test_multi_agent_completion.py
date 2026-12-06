"""Multi-agent completion regressions. No LLM calls or database writes."""

import json
import unittest
from dataclasses import replace
from types import SimpleNamespace
from unittest.mock import AsyncMock, PropertyMock, patch

from dbgpt.agent.core.action.base import ActionOutput
from dbgpt.agent.core.agent import AgentContext, AgentMessage
from dbgpt.agent.core.memory.gpts.base import GptsPlan
from dbgpt.agent.core.plan.task_evidence import (
    discovery_does_not_answer_task,
    is_catalog_query,
    missing_evidence_response,
    replayable_sql_result,
)
from dbgpt.agent.core.plan.team_auto_plan import AutoPlanChatManager
from dbgpt.agent.core.schema import Status
from dbgpt.agent.expand.data_scientist_agent import DataScientistAgent
from dbgpt.agent.expand.summary_assistant_agent import SummaryAssistantAgent


class EvidenceClassificationTests(unittest.TestCase):
    def test_recovery_does_not_replay_mutating_sql(self):
        self.assertTrue(
            replayable_sql_result(json.dumps({"sql": "SELECT * FROM sales"}))
        )
        for sql in (
            "UPDATE sales SET amount = 0 RETURNING *",
            "WITH x AS (DELETE FROM sales RETURNING *) SELECT * FROM x",
            "SELECT * FROM sales; DELETE FROM sales",
            "SELECT * INTO copied_sales FROM sales",
        ):
            self.assertFalse(replayable_sql_result(json.dumps({"sql": sql})))
        self.assertFalse(replayable_sql_result("not a SQL result"))

    def test_catalog_queries_include_ctes_quoted_names_and_multiple_sources(self):
        for sql in (
            "SELECT * FROM information_schema.tables",
            'SELECT * FROM "pg_catalog"."pg_class"',
            "WITH x AS (SELECT * FROM information_schema.columns) SELECT * FROM x",
            "SELECT * FROM information_schema.tables a, information_schema.columns b",
            "SELECT * FROM sqlite_master",
            "SELECT * FROM (SELECT * FROM information_schema.tables) t",
        ):
            with self.subTest(sql=sql):
                self.assertTrue(is_catalog_query(sql))

    def test_data_queries_and_literal_catalog_mentions_are_not_discovery(self):
        for sql in (
            "SELECT 'information_schema.tables' FROM commerce.orders",
            "SELECT * FROM information_schema.tables t JOIN commerce.orders o ON true",
            "/* FROM information_schema.tables */ SELECT * FROM commerce.orders",
            "WITH x AS (SELECT * FROM commerce.orders) SELECT * FROM x",
            "SELECT 1 AS row_count",
        ):
            with self.subTest(sql=sql):
                self.assertFalse(is_catalog_query(sql))

    def test_discovery_cannot_finish_analytical_tasks(self):
        for goal in (
            "Count sessions by traffic source",
            "Tính tổng đơn hàng theo tháng",
            "Check the schema and execute SELECT region, SUM(value) "
            "FROM commerce.sales GROUP BY region;",
        ):
            with self.subTest(goal=goal):
                self.assertTrue(
                    discovery_does_not_answer_task(
                        "SELECT * FROM information_schema.tables", goal
                    )
                )

    def test_metadata_tasks_remain_available(self):
        for goal in (
            "List all tables and columns",
            "Count tables by schema",
            "Inspect schema from database warehouse",
            "Liệt kê các bảng và kiểu dữ liệu",
            "Execute SELECT * FROM information_schema.columns;",
        ):
            with self.subTest(goal=goal):
                self.assertFalse(
                    discovery_does_not_answer_task(
                        "SELECT * FROM information_schema.tables", goal
                    )
                )

    def test_missing_marker_is_not_triggered_by_quoted_explanations(self):
        for answer in (
            "MISSING_DEPENDENCY_EVIDENCE: thiếu số liệu",
            "Did not find the information you want.",
            "<think>reasoning</think>Did not find the information you want.",
            "``````vis-thinking\nreasoning\n``````\n"
            "Did not find the information you want.",
        ):
            self.assertTrue(missing_evidence_response(answer))
        for answer in (
            "Kết quả hợp lệ: 42",
            'The old answer was "Did not find the information you want."; now 42.',
            "The error code MISSING_DEPENDENCY_EVIDENCE was resolved; result 42.",
        ):
            self.assertFalse(missing_evidence_response(answer))


class AgentCompletionTests(unittest.IsolatedAsyncioTestCase):
    async def test_summary_system_prompt_preserves_original_language_override(self):
        agent = SummaryAssistantAgent()
        original = "Phân tích số liệu và trả lời bằng tiếng Việt"
        prompt = await agent.build_system_prompt(
            question="Summarize the results in a table",
            context={"original_user_request": original},
        )
        self.assertTrue(prompt.endswith(f"Original user request: {original}"))
        self.assertIn("takes precedence over profile default language", prompt)

    async def test_discovery_returns_recovery_before_requerying_database(self):
        agent = DataScientistAgent()
        db = SimpleNamespace(query=AsyncMock(return_value=(["schema"], [("demo",)])))
        message = AgentMessage(
            current_goal="Count sessions by source",
            action_report=ActionOutput(
                content=json.dumps({"sql": "SELECT * FROM information_schema.tables"}),
                resource_value="warehouse",
            ),
        )
        with patch.object(
            DataScientistAgent, "database", new_callable=PropertyMock, return_value=db
        ):
            success, reason = await agent.correctness_check(message)
        self.assertFalse(success)
        self.assertIn("ANALYSIS_EVIDENCE_MISSING", reason)
        db.query.assert_not_awaited()

    async def test_real_data_and_metadata_tasks_still_complete(self):
        agent = DataScientistAgent()
        db = SimpleNamespace(query=AsyncMock(return_value=(["value"], [(42,)])))
        for sql, goal in (
            ("SELECT COUNT(*) FROM commerce.orders", "Count orders"),
            ("SELECT * FROM information_schema.columns", "Inspect columns"),
        ):
            message = AgentMessage(
                current_goal=goal,
                action_report=ActionOutput(
                    content=json.dumps({"sql": sql}), resource_value="warehouse"
                ),
            )
            with patch.object(
                DataScientistAgent,
                "database",
                new_callable=PropertyMock,
                return_value=db,
            ):
                self.assertEqual(await agent.correctness_check(message), (True, None))

    async def test_missing_synthesis_fails_without_repeating_synthesis(self):
        agent = SummaryAssistantAgent()
        for answer in (
            "MISSING_DEPENDENCY_EVIDENCE: thiếu số liệu",
            "Did not find the information you want.",
        ):
            message = agent._init_reply_message(
                AgentMessage(
                    context={
                        "plan_task_num": 2,
                        "original_user_request": "Trả lời bằng tiếng Việt",
                    }
                )
            )
            message.action_report = ActionOutput(content=answer)
            self.assertFalse((await agent.correctness_check(message))[0])
            self.assertTrue(message.context["missing_dependency_evidence"])
            self.assertEqual(
                message.context["original_user_request"], "Trả lời bằng tiếng Việt"
            )
            self.assertFalse(message.action_report.is_exe_success)
            self.assertFalse(message.action_report.have_retry)


class PlanMemory:
    def __init__(self, plans):
        self.plans = {p.sub_task_num: replace(p) for p in plans}
        self.completed = []

    def get_by_conv_id(self, conv_id):
        return [replace(p) for p in self.plans.values()]

    def get_by_conv_id_and_num(self, conv_id, nums):
        return [replace(self.plans[n]) for n in nums if n in self.plans]

    def complete_task(self, conv_id, num, result):
        self.plans[num].state = Status.COMPLETE.value
        self.plans[num].result = result
        self.completed.append(num)

    def update_task(
        self, conv_id, num, state, retries, agent=None, model=None, result=None
    ):
        self.plans[num].state = state
        self.plans[num].retry_times = retries
        self.plans[num].result = result


def make_plan(num, role="DataScientist", rely="", state=Status.TODO.value):
    return GptsPlan(
        "unit",
        num,
        f"Task {num}",
        sub_task_agent=role,
        rely=rely,
        state=state,
        max_retry_times=2,
        result=json.dumps({"sql": "SELECT COUNT(*) FROM sales"}),
    )


class ManagerCompletionTests(unittest.IsolatedAsyncioTestCase):
    def manager(self, plans):
        manager = AutoPlanChatManager()
        memory = PlanMemory(plans)
        object.__setattr__(manager, "memory", SimpleNamespace(plans_memory=memory))
        manager.agent_context = AgentContext(conv_id="unit")
        return manager, memory

    async def run_plan(self, manager, worker):
        with (
            patch.object(
                AutoPlanChatManager,
                "select_speaker",
                new=AsyncMock(return_value=(worker, None)),
            ),
            patch.object(AutoPlanChatManager, "send", new=AsyncMock()),
        ):
            return await manager.act(
                AgentMessage(content="Phân tích và trả lời bằng tiếng Việt"),
                SimpleNamespace(name="Human"),
            )

    async def test_missing_evidence_reexecutes_producer_then_synthesis(self):
        # Consumer comes first in storage: readiness, not row ordering, wins.
        manager, memory = self.manager(
            [
                make_plan(2, "Summarizer", "1"),
                make_plan(1),
            ]
        )
        calls = []

        async def generate(received_message, **kwargs):
            num = received_message.context["plan_task_num"]
            calls.append(num)
            self.assertIn(
                "Phân tích và trả lời bằng tiếng Việt", received_message.content
            )
            if calls == [1, 2]:
                return AgentMessage(
                    content="Did not find the information you want.",
                    action_report=ActionOutput(
                        content="Did not find the information you want."
                    ),
                )
            if len(calls) == 3:
                self.assertIn("Recovery feedback:", received_message.content)
            if len(calls) == 4:
                observations = kwargs["rely_messages"]
                self.assertEqual(json.loads(observations[-1].content)["count"], 42)
            content = (
                json.dumps({"sql": "SELECT COUNT(*) FROM sales", "count": 42})
                if num == 1
                else "Kết quả: 42"
            )
            return AgentMessage(
                content="fresh data" if num == 1 else "Kết quả: 42",
                action_report=ActionOutput(content=content),
            )

        worker = SimpleNamespace(
            name="Worker", generate_reply=generate, send=AsyncMock()
        )
        result = await self.run_plan(manager, worker)
        self.assertTrue(result.is_exe_success)
        self.assertEqual(result.content, "Kết quả: 42")
        self.assertEqual(calls, [1, 2, 1, 2])
        self.assertEqual(memory.completed, [1, 1, 2])

    async def test_failed_action_cannot_be_completed_even_if_agent_says_success(self):
        manager, memory = self.manager([make_plan(1)])
        worker = SimpleNamespace(
            name="Worker",
            send=AsyncMock(),
            generate_reply=AsyncMock(
                return_value=AgentMessage(
                    success=True,
                    content="failure",
                    action_report=ActionOutput(content="failure", is_exe_success=False),
                )
            ),
        )
        self.assertFalse((await self.run_plan(manager, worker)).is_exe_success)
        self.assertEqual(memory.completed, [])

    async def test_failed_plan_and_unresolved_dependencies_are_not_success(self):
        for plans in (
            [make_plan(1, state=Status.FAILED.value)],
            [make_plan(1, rely="9")],
            [make_plan(1, rely="2"), make_plan(2, rely="1")],
        ):
            manager, memory = self.manager(plans)
            worker = SimpleNamespace(generate_reply=AsyncMock())
            self.assertFalse((await self.run_plan(manager, worker)).is_exe_success)
            worker.generate_reply.assert_not_awaited()

    async def test_persistent_missing_evidence_stops_at_existing_retry_budget(self):
        manager, memory = self.manager([make_plan(1), make_plan(2, "Summarizer", "1")])

        async def generate(received_message, **kwargs):
            missing = received_message.context["plan_task_num"] == 2
            return AgentMessage(
                content=(
                    "MISSING_DEPENDENCY_EVIDENCE: no data"
                    if missing
                    else json.dumps({"sql": "SELECT COUNT(*) FROM sales"})
                )
            )

        worker = SimpleNamespace(
            name="Worker", generate_reply=generate, send=AsyncMock()
        )
        self.assertFalse((await self.run_plan(manager, worker)).is_exe_success)
        self.assertEqual(memory.completed, [1, 1, 1])
        self.assertEqual(memory.plans[2].state, Status.FAILED.value)

    def test_recovery_invalidates_descendants_but_keeps_independent_results(self):
        plans = [
            make_plan(1, state=Status.COMPLETE.value),
            make_plan(2, "Summarizer", "1", Status.COMPLETE.value),
            make_plan(3, "Summarizer", "1"),
            make_plan(4, state=Status.COMPLETE.value),
            make_plan(5, "Summarizer", "2", Status.COMPLETE.value),
        ]
        manager, memory = self.manager(plans)
        self.assertTrue(manager._retry_missing_dependencies(plans, plans[2], "missing"))
        for num in (1, 2, 3, 5):
            self.assertEqual(memory.plans[num].state, Status.RETRYING.value)
        self.assertEqual(memory.plans[4].state, Status.COMPLETE.value)
        self.assertEqual(memory.plans[4].retry_times, 0)

    def test_recovery_does_not_repeat_arbitrary_tool_actions(self):
        plans = [
            make_plan(1, "ToolExpert", state=Status.COMPLETE.value),
            make_plan(2, "Summarizer", "1"),
        ]
        manager, memory = self.manager(plans)
        self.assertFalse(
            manager._retry_missing_dependencies(plans, plans[1], "missing")
        )
        self.assertEqual(memory.plans[1].state, Status.COMPLETE.value)

    def test_recovery_leaves_unexecuted_downstream_tools_pending(self):
        plans = [
            make_plan(1, state=Status.COMPLETE.value),
            make_plan(2, "Summarizer", "1"),
            make_plan(3, "ToolExpert", "2"),
        ]
        manager, memory = self.manager(plans)
        self.assertTrue(manager._retry_missing_dependencies(plans, plans[1], "missing"))
        self.assertEqual(memory.plans[3].state, Status.TODO.value)
        self.assertEqual(memory.plans[3].retry_times, 0)

    async def test_empty_result_does_not_complete_task(self):
        manager, memory = self.manager([make_plan(1)])
        worker = SimpleNamespace(
            name="Worker",
            send=AsyncMock(),
            generate_reply=AsyncMock(
                return_value=AgentMessage(success=True, content="")
            ),
        )
        self.assertFalse((await self.run_plan(manager, worker)).is_exe_success)
        self.assertEqual(memory.completed, [])


if __name__ == "__main__":
    unittest.main()
