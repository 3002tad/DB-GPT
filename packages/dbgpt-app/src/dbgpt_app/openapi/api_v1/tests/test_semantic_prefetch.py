from dbgpt_app.openapi.api_v1.semantic_prefetch import semantic_context
from dbgpt_app.openapi.api_v1.task_progress import chat_delivery_status
from dbgpt_app.openapi.api_v1.conversation_resources import (
    resource_context_snapshot,
    skill_command_name,
)


def test_registered_skill_prefix_resolves_with_ui_resource_labels():
    name = "funnelmetry-ecommerce-analysis"
    for text in (
        "/" + name + " Analyse sessions",
        "[Database: db] [Knowledge: kb] /FUNNELMETRY-ECOMMERCE-ANALYSIS Analyse sessions",
    ):
        resolved = skill_command_name(text, [name])
        assert resolved == name
        assert resource_context_snapshot({"skill_name": resolved})["skill_name"] == name
    for text in (
        "Explain /" + name,
        "/unknown Analyse sessions",
        "/" + name + "/../../x",
        "[untrusted: x] /" + name,
    ):
        assert skill_command_name(text, [name]) is None


def test_metadata_prefetch_uses_relevant_fields_from_active_space():
    def table(name, **extra):
        return {
            "table_name": name,
            "table_comment": "",
            "is_whitelisted": True,
            "columns": [
                {"column_name": "session_id"},
                {"column_name": "sensitive", "is_sensitive": True},
            ],
            **extra,
        }

    result = {
        "space_status": "activated", "status": "ok", "conn_id": "db",
        "ds_id": 12, "last_sync_at": "2026-12-06T00:00:00",
        "items": [
            table("demo.sessions"),
            table("demo.session_credentials", is_sensitive=True),
            table("demo.inventory"),
        ],
    }
    context = semantic_context(result, "How many sessions?")
    assert context["source"] == "semantic_center"
    assert context["space_id"] == 12
    assert context["tables"] == [
        {"table": "demo.sessions", "description": "", "columns": ["session_id"]},
    ]
    assert semantic_context({**result, "space_status": "not_activated"}, "sessions") is None


def test_delivery_does_not_certify_pending_or_blocked_objectives():
    tasks = [{"status": "completed"}, {"status": "pending"}]
    assert chat_delivery_status(tasks) == "answer_delivered"
    assert tasks[-1]["status"] == "pending"
    assert chat_delivery_status([{"status": "pending", "blocker": "Missing coverage"}]) == "incomplete"
    assert chat_delivery_status([{"status": "completed"}, {"status": "cancelled"}]) == "completed"
