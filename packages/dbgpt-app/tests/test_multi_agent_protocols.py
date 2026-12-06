"""Native multi-agent protocols must consume final answers, not reasoning."""

import json
import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from dbgpt.agent.core.action.base import ActionOutput
from dbgpt.agent.core.agent import AgentMessage
from dbgpt.agent.core.plan.task_evidence import missing_evidence_response
from dbgpt.agent.core.plan.team_auto_plan import AutoPlanChatManager
from dbgpt.agent.expand.actions.chart_action import ChartAction, SqlInput
from dbgpt.agent.expand.actions.dashboard_action import ChartItem, DashboardAction
from dbgpt.agent.expand.code_assistant_agent import CodeAssistantAgent
from dbgpt.util.model_output import answer_content, verification_verdict
from dbgpt.vis.tags.vis_chart import VisChart
from dbgpt.vis.tags.vis_dashboard import VisDashboard


class AnswerProtocolTests(unittest.TestCase):
    def test_reporter_receives_supported_chart_vocabulary(self):
        chart_prompt = VisChart().render_prompt()
        self.assertEqual(VisDashboard().render_prompt(), chart_prompt)
        self.assertIn("response_bar_chart", chart_prompt)

    def test_boolean_reads_final_verdict_not_thoughts(self):
        for wrapper in (
            "<think>False. Example True.</think>\n",
            '``````vis-thinking\nExample:\n```json\n{"ok": false}\n```\n``````\n',
        ):
            self.assertTrue(verification_verdict(wrapper + "True"))
            self.assertTrue(verification_verdict(wrapper + "```text\nTrue\n```"))
            self.assertFalse(verification_verdict(wrapper + "False. Missing evidence."))
        self.assertTrue(verification_verdict(" True. "))
        self.assertFalse(verification_verdict("```json\nfalse\n```"))

    def test_no_false_positive_from_missing_or_ambiguous_final_verdict(self):
        for text in (
            "",
            "trueish",
            "True/False",
            "1",
            "The answer is True",
            "<think>True</think>",
            "<think>True",
            "``````vis-thinking\nTrue\n``````",
            "``````vis-thinking\nTrue",
        ):
            with self.subTest(text=text), self.assertRaises(ValueError):
                verification_verdict(text)

    def test_markers_inside_sql_json_and_code_are_preserved(self):
        text = '```json\n{"sql":"SELECT \'<think>literal</think>\'"}\n```'
        self.assertEqual(answer_content(text), text)
        self.assertEqual(
            answer_content('```python\nprint("<think>literal")\n```'),
            '```python\nprint("<think>literal")\n```',
        )

    def test_chart_and_reporter_ignore_example_json_in_thinking(self):
        real = {
            "sql": "SELECT 42 AS n",
            "display_type": "response_table",
            "thought": "actual",
        }
        prefix = (
            '``````vis-thinking\nExample:\n```json\n{"sql":"SELECT 0"}\n```\n``````\n'
        )
        chart = ChartAction()._input_convert(prefix + json.dumps(real), SqlInput)
        self.assertEqual(chart.sql, real["sql"])
        report = DashboardAction()._input_convert(
            prefix + json.dumps([{**real, "title": "Real"}]), list[ChartItem]
        )
        self.assertEqual(report[0].title, "Real")
        with self.assertRaises(ValueError):
            ChartAction()._input_convert(prefix, SqlInput)

    def test_summary_missing_evidence_survives_nested_fences(self):
        text = "``````vis-thinking\n```text\nexample\n```\n``````\nMISSING_DEPENDENCY_EVIDENCE: data"
        self.assertTrue(missing_evidence_response(text))
        self.assertFalse(
            missing_evidence_response(
                "``````vis-thinking\nMISSING_DEPENDENCY_EVIDENCE: example\n``````\nResult: 42"
            )
        )


class CodeVerificationTests(unittest.IsolatedAsyncioTestCase):
    async def test_successful_execution_is_not_retried_because_judge_thinks(self):
        agent = CodeAssistantAgent()
        msg = AgentMessage(
            content="code",
            current_goal="Sum",
            action_report=ActionOutput(content="101750"),
        )
        judge = AsyncMock(
            return_value=(
                "``````vis-thinking\nThe total answers the task.\n``````\nTrue",
                "fixture",
            )
        )
        with patch.object(CodeAssistantAgent, "thinking", new=judge):
            ok, reason = await agent.correctness_check(msg)
        self.assertTrue(ok)
        self.assertIsNone(reason)
        judge.assert_awaited_once()

    async def test_failed_execution_never_goes_to_judge(self):
        msg = AgentMessage(
            content="code",
            action_report=ActionOutput(content="runtime error", is_exe_success=False),
        )
        with patch.object(CodeAssistantAgent, "thinking", new=AsyncMock()) as judge:
            ok, reason = await CodeAssistantAgent().correctness_check(msg)
        self.assertFalse(ok)
        self.assertEqual(reason, "runtime error")
        judge.assert_not_awaited()

    async def test_false_and_invalid_verdicts_remain_unverified(self):
        msg = AgentMessage(
            content="code", current_goal="Sum", action_report=ActionOutput(content="42")
        )
        for answer in ("<think>True</think>False. Wrong input.", "<think>True</think>"):
            with patch.object(
                CodeAssistantAgent,
                "thinking",
                new=AsyncMock(return_value=(answer, "fixture")),
            ):
                ok, reason = await CodeAssistantAgent().correctness_check(msg)
            self.assertFalse(ok)
            self.assertTrue(reason)
            self.assertNotIn("<think>", reason)


class ReporterFailureTests(unittest.IsolatedAsyncioTestCase):
    async def test_successful_report_keeps_native_chart_view_and_sql(self):
        action = DashboardAction()
        item = {
            "title": "Chart",
            "display_type": "response_bar",
            "sql": "SELECT 42",
            "thought": "chart",
        }
        db = SimpleNamespace(query_to_df=AsyncMock(return_value="fixture-dataframe"))
        with (
            patch(
                "dbgpt.agent.expand.actions.dashboard_action.DBResource.from_resource",
                return_value=[db],
            ),
            patch.object(
                type(action.render_protocol),
                "display",
                new=AsyncMock(return_value="chart-view"),
            ),
        ):
            result = await action.run(json.dumps([item]))
        self.assertTrue(result.is_exe_success)
        self.assertEqual(result.view, "chart-view")
        self.assertEqual(json.loads(result.content)[0]["sql"], "SELECT 42")

    async def test_query_failure_and_empty_report_cannot_be_complete(self):
        action = DashboardAction()
        item = {
            "title": "Chart",
            "display_type": "response_bar",
            "sql": "SELECT missing",
            "thought": "chart",
        }
        db = type("Database", (), {})()
        db.query_to_df = AsyncMock(side_effect=RuntimeError("column missing"))
        with patch(
            "dbgpt.agent.expand.actions.dashboard_action.DBResource.from_resource",
            return_value=[db],
        ):
            result = await action.run(json.dumps([item]))
        self.assertFalse(result.is_exe_success)
        self.assertIn("CHART_QUERY_FAILED", result.content)
        self.assertIn("column missing", result.content)
        self.assertFalse((await action.run("[]")).is_exe_success)


class SpeakerSelectionTests(unittest.IsolatedAsyncioTestCase):
    async def test_selects_final_agent_without_names_from_reasoning(self):
        worker = CodeAssistantAgent()
        other = CodeAssistantAgent()
        manager = AutoPlanChatManager()
        manager.agents = [worker]
        answer = (
            "``````vis-thinking\nMaybe Reporter or Summarizer.\n``````\n" + worker.name
        )
        selector = SimpleNamespace(thinking=AsyncMock(return_value=(answer, "fixture")))
        selected, model = await manager.select_speaker(other, selector, "Calculate")
        self.assertIs(selected, worker)
        self.assertEqual(model, "fixture")
        selector.thinking.reset_mock()
        selected, model = await manager.select_speaker(
            other, selector, "Calculate", pre_allocated=worker.role
        )
        self.assertIs(selected, worker)
        self.assertIsNone(model)
        selector.thinking.assert_not_awaited()


if __name__ == "__main__":
    unittest.main()
