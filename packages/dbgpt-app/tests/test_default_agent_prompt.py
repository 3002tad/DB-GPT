"""Shared prompt must preserve native agent protocols and saved custom prompts."""

import unittest
from unittest.mock import AsyncMock, MagicMock, patch

from dbgpt.agent.core.default_prompt import (
    APPEND_AGENT_GUIDANCE,
    DEFAULT_AGENT_GUIDANCE,
    DEFAULT_AGENT_PROMPT_CODE,
    default_agent_template,
)
from dbgpt.agent.expand.data_scientist_agent import DataScientistAgent
from dbgpt.core import PromptTemplate
from dbgpt_serve.prompt.api.schemas import ServeRequest, ServerResponse
from dbgpt_serve.prompt.service.service import Service


class DefaultAgentPromptTests(unittest.IsolatedAsyncioTestCase):
    async def test_shared_prompt_keeps_native_protocol_and_resource_context(self):
        agent = DataScientistAgent().bind(default_agent_template())
        native = "DataScientist role; SQL JSON schema; database resources"
        with patch.object(
            DataScientistAgent, "build_prompt", new=AsyncMock(return_value=native)
        ) as build:
            prompt = await agent.build_system_prompt(
                question="Count orders",
                resource_vars={"dialect": "postgresql"},
                context={"display_type": "response_table"},
            )
        self.assertTrue(prompt.startswith(native))
        self.assertIn(DEFAULT_AGENT_GUIDANCE, prompt)
        self.assertEqual(
            build.await_args.kwargs["resource_vars"]["dialect"], "postgresql"
        )

    async def test_saved_custom_prompt_keeps_replacement_behavior(self):
        agent = DataScientistAgent().bind(PromptTemplate.from_literal("Custom system"))
        with patch.object(DataScientistAgent, "build_prompt", new=AsyncMock()) as build:
            self.assertEqual(await agent.build_system_prompt(), "Custom system")
            build.assert_not_awaited()

    async def test_empty_selection_uses_native_role(self):
        agent = DataScientistAgent()
        with patch.object(
            DataScientistAgent,
            "build_prompt",
            new=AsyncMock(return_value="Native role"),
        ):
            self.assertEqual(await agent.build_system_prompt(), "Native role")

    def test_builtin_template_resolves_without_database_record(self):
        service = Service.__new__(Service)
        template = service.get_template(DEFAULT_AGENT_PROMPT_CODE)
        self.assertEqual(template.template_define, APPEND_AGENT_GUIDANCE)
        self.assertEqual(template.format(), DEFAULT_AGENT_GUIDANCE)

    def test_opt_in_options_are_paginated_without_duplicates(self):
        service = Service.__new__(Service)
        service._dao = MagicMock()
        custom = ServerResponse(prompt_code="custom", prompt_name="Custom")
        service._dao.get_list.return_value = [custom]
        request = ServeRequest(include_agent_defaults=True)
        for _ in range(2):
            first = service.get_list_by_page(request, 1, 1)
            second = service.get_list_by_page(request, 2, 1)
            self.assertEqual(first.total_count, 2)
            self.assertEqual(first.items[0].prompt_code, DEFAULT_AGENT_PROMPT_CODE)
            self.assertEqual(second.items[0].prompt_code, "custom")
        self.assertNotIn("include_agent_defaults", request.model_dump())
        service._dao.get_list_page.assert_not_called()

    def test_regular_prompt_management_keeps_existing_query(self):
        service = Service.__new__(Service)
        service._dao = MagicMock()
        request = ServeRequest()
        result = service.get_list_by_page(request, 1, 20)
        self.assertIs(result, service._dao.get_list_page.return_value)
        service._dao.get_list.assert_not_called()


if __name__ == "__main__":
    unittest.main()
