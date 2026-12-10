"""Focused regressions; no LLM calls or application database writes."""

import json
import unittest
from datetime import timedelta
from types import SimpleNamespace

from dbgpt.core.interface.report_capture import (
    normalize_artifact_value,
    restore_artifact_value,
)
from dbgpt_serve.agent.db.gpts_app import GptsAppDao
from dbgpt_app.openapi.api_v1.dashboard.gallery_templates import gallery_plan_context, load_gallery_reference
from dbgpt_app.openapi.api_v1.dashboard.planner import DashboardPlannerService
from dbgpt_app.openapi.api_v1.dashboard.schemas import DashboardPlan
from dbgpt_serve.flow.service.generation_service import MessageRequest, NeedsResourceChoice


class FourModuleRegressions(unittest.TestCase):
    def test_workflow_resource_choice_preserves_ids_and_uses_request_locale(self):
        request = MessageRequest(client_message_id="test", expected_draft_revision=0,
                                 expected_context_revision=0, text="Create a workflow", locale="vi")
        for field in ("knowledge", "datasources"):
            catalog = {field: ["funnelmetry-resource"]}
            for locale in (request.locale, "en"):
                choice = NeedsResourceChoice(field, catalog, locale)
                self.assertEqual(choice.questions[0].options[0], "funnelmetry-resource")
                self.assertFalse(any('\u4e00' <= char <= '\u9fff' for char in choice.summary))
                self.assertFalse(any('\u4e00' <= char <= '\u9fff' for char in choice.questions[0].text))

    def test_sql_intervals_round_trip_without_precision_or_unit_loss(self):
        for value in (timedelta(), timedelta(days=39, seconds=12, microseconds=7),
                      timedelta(microseconds=-1), timedelta(days=-12, seconds=4)):
            with self.subTest(value=value):
                encoded = normalize_artifact_value({"age": value})
                persisted = json.loads(json.dumps(encoded))
                self.assertEqual(restore_artifact_value(persisted), {"age": value})

    def test_empty_teams_and_blank_priority_fail_before_execution(self):
        for mode in ("single_agent", "auto_plan"):
            with self.subTest(mode=mode):
                with self.assertRaisesRegex(ValueError, "at least one agent"):
                    GptsAppDao.validate_agent_configuration(mode, [])
                agent = SimpleNamespace(agent_name="DataScientist", llm_strategy="priority", llm_strategy_value=" , ")
                with self.assertRaisesRegex(ValueError, "priority model"):
                    GptsAppDao.validate_agent_configuration(mode, [agent])
                agent.llm_strategy_value = "model-a,model-b"
                GptsAppDao.validate_agent_configuration(mode, [agent])
                agent.llm_strategy = "default"
                agent.llm_strategy_value = None
                GptsAppDao.validate_agent_configuration(mode, [agent])

    def test_three_widget_template_retains_style_and_exact_layout_membership(self):
        selection = "catalog:store-marketing"
        reference = gallery_plan_context(selection)
        plan = DashboardPlan.model_validate({
            "title": "Traffic report", "business_theme": "Traffic", "metrics": ["Sessions"],
            "widgets": [{"id": item["id"], "type": "kpi", "title": "Sessions",
                         "business_question": "How many sessions?", "metric": "Sessions"}
                        for item in reference["widgets"][:3]],
        })
        schema = DashboardPlannerService(None)._build_schema(
            plan=plan, query_map={}, data_source_id="test", conversation_id=None,
            prompt="Only three widgets", model_name=None,
            compatibility={"gallery_template": selection},
        )
        self.assertEqual(len(schema.widgets), 3)
        self.assertEqual({w.id for w in schema.widgets}, {item.widget_id for item in schema.layouts.desktop})
        originals = {item['id']: item for item in load_gallery_reference(selection)['widgets']}
        for widget in schema.widgets:
            self.assertEqual(widget.presentation.colors, originals[widget.id]['colors'])
        plan.widgets[0].id = "not-a-template-slot"
        with self.assertRaisesRegex(ValueError, "slot ids"):
            DashboardPlannerService(None)._build_schema(
                plan=plan, query_map={}, data_source_id="test", conversation_id=None,
                prompt=None, model_name=None, compatibility={"gallery_template": selection},
            )


if __name__ == "__main__":
    unittest.main()
