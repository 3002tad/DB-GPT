"""Browser-run lifetime and ownership without loading a model or database."""

import ast
import asyncio
import importlib.util
import sys
import types
from pathlib import Path

import pytest


ROOT = Path(__file__).resolve().parents[1]


def load_file(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def api_function(name, namespace):
    # Execute the actual endpoint/stream wrapper with external services replaced.
    tree = ast.parse((ROOT / "agentic_data_api.py").read_text(encoding="utf-8"))
    node = next(node for node in tree.body if isinstance(node, ast.AsyncFunctionDef) and node.name == name)
    node.decorator_list = []
    isolated = ast.Module(body=[*ast.parse("from __future__ import annotations").body, node], type_ignores=[])
    exec(compile(ast.fix_missing_locations(isolated), "agentic_data_api.py", "exec"), namespace)
    return namespace[name]


@pytest.fixture
def context(monkeypatch):
    runs = load_file("run_presence_fixture.browser_runs", ROOT / "browser_runs.py")
    manager = load_file("run_presence_fixture.tools.question_manager", ROOT / "tools/question_manager.py")
    package = types.ModuleType("run_presence_fixture")
    package.browser_runs = runs
    monkeypatch.setitem(sys.modules, package.__name__, package)
    monkeypatch.setitem(sys.modules, "run_presence_fixture.tools.question_manager", manager)
    return runs, manager.question_manager


def test_old_cleanup_cannot_remove_a_new_run(context):
    runs, _ = context
    old = runs.register("A", "owner")
    new = runs.register("A", "owner")
    runs.release("A", old)
    assert runs.active["A"] == (new, "owner")
    runs.release("A", new)
    assert runs.active == {}


def test_presence_keeps_question_scope_and_filters_resolved_questions(context):
    runs, manager = context
    runs.register("A", "owner")
    pending = manager.create("A", [{"question": "Choose a source"}], owner_id="owner")
    closed = manager.create("A", [{"question": "Old"}], owner_id="owner")
    manager.reply(closed.request_id, [["done"]])
    manager.create("A", [{"question": "Private"}], owner_id="other")
    manager.create("B", [{"question": "Another chat"}], owner_id="owner")
    def require_owner(conv, actor):
        if conv != "A" or actor != "owner":
            raise LookupError("Conversation not found")
    endpoint = api_function("run_presence", {
        "__package__": "run_presence_fixture", "Depends": lambda value: None,
        "get_user_from_headers": None, "_require_owned_conversation": require_owner,
        "Result": types.SimpleNamespace(succ=lambda value: value),
        "HTTPException": lambda **kwargs: LookupError("Conversation not found"),
    })
    result = asyncio.run(endpoint("A", types.SimpleNamespace(user_id="owner")))
    assert result["active"] is True
    assert [q["request_id"] for q in result["questions"]] == [pending.request_id]
    for conv, actor in [("A", "other"), ("missing", "owner"), ("A", None)]:
        with pytest.raises(LookupError, match="Conversation not found"):
            asyncio.run(endpoint(conv, types.SimpleNamespace(user_id=actor)))
    runs.active.clear()
    assert asyncio.run(endpoint("A", types.SimpleNamespace(user_id="owner")))["active"] is False


@pytest.mark.parametrize("outcome", ["complete", "cancel", "error", "cleanup_error"])
def test_presence_releases_only_after_stream_cleanup(context, outcome):
    runs, _ = context
    closed = []
    async def inner(*args):
        try:
            yield "first-event"
            if outcome == "error":
                raise RuntimeError("transport failed")
        finally:
            assert "A" in runs.active
            closed.append(True)
            if outcome == "cleanup_error":
                raise RuntimeError("cleanup failed")
    stream = api_function("_react_agent_stream", {
        "__package__": "run_presence_fixture", "_react_agent_stream_inner": inner,
    })
    async def scenario():
        gen = stream(types.SimpleNamespace(conv_uid="A", user_name="owner"))
        assert await anext(gen) == "first-event"
        assert runs.active["A"][1] == "owner"
        if outcome == "cancel":
            await gen.aclose()
        elif outcome in {"error", "cleanup_error"}:
            with pytest.raises(RuntimeError):
                await anext(gen)
        else:
            with pytest.raises(StopAsyncIteration):
                await anext(gen)
        assert runs.active == {}
        assert closed == [True]
    asyncio.run(scenario())


def test_replay_snapshot_preserves_references_without_provider_credentials():
    resources = load_file("resources_fixture", ROOT / "conversation_resources.py")
    source = {"database_name": "demo", "knowledge_space": "approved-kb", "connector_ids": ["connector-1"],
              "file_ids": ["file-1"], "input_files": [{"display_key": "one", "name": "demo.csv"}],
              "api_key": "MUST-NOT-PERSIST", "connection_string": "MUST-NOT-PERSIST"}
    snapshot = resources.resource_context_snapshot(source)
    replay = snapshot["replay_ext_info"]
    assert replay["file_ids"] == ["file-1"]
    assert replay["connector_ids"] == ["connector-1"]
    assert replay["knowledge_space_name"] == "approved-kb"
    assert "api_key" not in replay and "connection_string" not in replay
    assert resources.resource_context_snapshot({})["replay_ext_info"] == {}


def test_public_share_redacts_replay_execution_references():
    import re
    tree = ast.parse((ROOT / "agentic_data_api.py").read_text(encoding="utf-8"))
    nodes = [node for node in tree.body if
             (isinstance(node, ast.Assign) and any(isinstance(target, ast.Name) and target.id in
              {"_SHARED_UPLOAD_PATH_RE", "_SHARED_UPLOAD_DATABASE_RE"} for target in node.targets))
             or (isinstance(node, ast.FunctionDef) and node.name == "_redact_shared_content")]
    namespace = {"Any": object, "re": re}
    exec(compile(ast.Module(body=nodes, type_ignores=[]), "agentic_data_api.py", "exec"), namespace)
    value = {"resource_context": {"database_name": "demo", "replay_ext_info": {"file_ids": ["private"], "connector_ids": ["private"]}}}
    assert namespace["_redact_shared_content"](value) == {"resource_context": {"database_name": "demo"}}
