"""Regressions from the four-Agent UI run. No LLM calls or database writes."""

import json
import tempfile
import unittest
from unittest.mock import AsyncMock, patch

from dbgpt.agent.core.memory.gpts.base import GptsMessage
from dbgpt.agent.core.memory.gpts.gpts_memory import GptsMemory
from dbgpt.agent.expand.actions.code_action import CodeAction
from dbgpt.util.execution_code import extract_execution_code
from dbgpt_app.pipeline_identity import (
    PipelineActor,
    PipelineIdentityError,
    PipelineIdentityMiddleware,
)


class CodeExtractionTests(unittest.TestCase):
    def test_reasoning_examples_and_output_are_not_executed(self):
        answer = (
            "``````vis-thinking\nExample:\n```python\nraise RuntimeError('thought')\n"
            "```\n``````\nActual code:\n```python\nprint(6 * 7)\n```\n"
            "Expected output:\n```\n42\n```"
        )
        self.assertEqual(extract_execution_code(answer), [("python", "print(6 * 7)")])

    def test_xml_reasoning_is_removed_but_strings_inside_code_are_preserved(self):
        answer = (
            "<think>Example:\n```python\nprint('thought')\n```\n</think>\n"
            '```python\nprint("<think>literal</think>")\n```'
        )
        self.assertEqual(
            extract_execution_code(answer),
            [("python", 'print("<think>literal</think>")')],
        )

    def test_native_bare_unlabelled_shell_aliases_and_multiple_blocks(self):
        for text, expected in (
            ("print(42)", [("python", "print(42)")]),
            (
                "``````vis-thinking\nreasoning\n``````\nprint(42)",
                [("python", "print(42)")],
            ),
            ("```\nprint(42)\n```", [("python", "print(42)")]),
            ("~~~Python3\nprint(42)\n~~~", [("python", "print(42)")]),
            ("```sh\nprintf 42\n```", [("sh", "printf 42")]),
            (
                "```python\nprint(1)\n```\n```py\nprint(2)\n```",
                [("python", "print(1)"), ("python", "print(2)")],
            ),
        ):
            with self.subTest(text=text):
                self.assertEqual(extract_execution_code(text), expected)

    def test_no_action_for_reasoning_only_or_display_blocks(self):
        for answer in (
            "``````vis-thinking\n```python\nprint(42)\n```\n``````",
            "``````vis-thinking\n```python\nprint(42)\n```",
            "<think>```python\nprint(42)\n```",
            "```text\nTotal: 42\n```",
            "I will calculate the total for you.",
            "",
        ):
            self.assertEqual(extract_execution_code(answer), [])

    def test_unclosed_executable_block_is_not_run(self):
        with self.assertRaisesRegex(ValueError, "Incomplete code fence"):
            extract_execution_code("```python\nprint(42)")


class CodeActionTests(unittest.IsolatedAsyncioTestCase):
    async def test_real_python_executes_once_without_running_sample_output(self):
        action = CodeAction()
        with tempfile.TemporaryDirectory() as work_dir:
            action._code_execution_config = {"work_dir": work_dir, "use_docker": False}
            result = await action.run(
                "``````vis-thinking\n```python\nraise RuntimeError('not code')\n"
                "```\n``````\n```python\nprint(sum([1750, 100000]))\n```\n"
                "```\n101750\n```"
            )
        self.assertTrue(result.is_exe_success, result.content)
        self.assertEqual(result.content.strip(), "101750")

    async def test_missing_code_gives_repair_feedback_without_execution(self):
        with patch.object(CodeAction, "execute_code_blocks") as execute:
            result = await CodeAction().run("```text\n101750\n```")
        execute.assert_not_called()
        self.assertFalse(result.is_exe_success)
        self.assertIn("complete ```python", result.content)

    async def test_runtime_failure_remains_failure(self):
        action = CodeAction()
        with tempfile.TemporaryDirectory() as work_dir:
            action._code_execution_config = {"work_dir": work_dir, "use_docker": False}
            result = await action.run("```python\nraise ValueError('test error')\n```")
        self.assertFalse(result.is_exe_success)
        self.assertIn("test error", result.content)


class PlanVisualizationTests(unittest.IsolatedAsyncioTestCase):
    def message(self, success=True, report=None):
        return GptsMessage(
            conv_id="test",
            sender="CodeEngineer",
            receiver="PlanManager",
            role="assistant",
            content="output",
            is_success=success,
            action_report=report,
        )

    async def test_stream_and_reloaded_history_keep_failure_status(self):
        memory = GptsMemory()
        report = json.dumps({"is_exe_success": False, "content": "execution failed"})
        group = {"Run Python": [self.message(report=report)]}
        for render in (
            lambda: memory._plan_vis_build(group),
            lambda: memory._message_group_vis_build(group, []),
        ):
            with patch.object(
                memory, "_messages_to_agents_vis", new=AsyncMock(return_value="result")
            ):
                rendered = await render()
            self.assertIn('"status": "failed"', rendered)
            self.assertNotIn('"status": "complete"', rendered)

    def test_success_running_failure_and_retry_status(self):
        good = json.dumps({"is_exe_success": True, "content": "42"})
        failed = json.dumps({"is_exe_success": False, "content": "error"})
        status = GptsMemory._message_group_status
        self.assertEqual(status([]), "todo")
        self.assertEqual(status([self.message()]), "running")
        self.assertEqual(status([self.message(report=good)]), "complete")
        self.assertEqual(status([self.message(success=False, report=good)]), "failed")
        self.assertEqual(status([self.message(report="not json")]), "failed")
        self.assertEqual(
            status([self.message(report=failed), self.message(report=good)]), "complete"
        )


class RuntimeBridgeTests(unittest.IsolatedAsyncioTestCase):
    async def test_runtime_origin_is_session_bound_and_not_client_controlled(self):
        class Verifier:
            async def verify(self, authorization):
                if authorization != "Bearer valid":
                    raise PipelineIdentityError(401)
                return PipelineActor(id="fixture", role="analyst")

        middleware = PipelineIdentityMiddleware(
            None,
            verifier=Verifier(),
            ui_origin="https://pipeline.example.test",
            ai_origin="https://ai.example.test",
        )
        for credential, expected in ((b"Bearer valid", 200), (b"Bearer revoked", 401)):
            messages = []

            async def send(message):
                messages.append(message)

            await middleware(
                {
                    "type": "http",
                    "method": "GET",
                    "path": "/api/auth/funnelmetry/me",
                    "headers": [
                        (b"authorization", credential),
                        (b"origin", b"https://evil.example.test"),
                    ],
                },
                None,
                send,
            )
            self.assertEqual(messages[0]["status"], expected)
            if expected == 200:
                payload = json.loads(messages[1]["body"])
                self.assertEqual(payload["actor"], {"id": "fixture", "role": "analyst"})
                self.assertEqual(payload["ui_origin"], "https://pipeline.example.test")
                self.assertEqual(
                    dict(messages[0]["headers"])[b"cache-control"], b"no-store"
                )


if __name__ == "__main__":
    unittest.main()
