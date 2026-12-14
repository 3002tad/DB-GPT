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


def api_function(name, namespace, path=None):
    # Execute the actual endpoint/stream wrapper with external services replaced.
    tree = ast.parse((path or ROOT / "agentic_data_api.py").read_text(encoding="utf-8"))
    node = next(node for node in tree.body if isinstance(node, (ast.AsyncFunctionDef, ast.FunctionDef)) and node.name == name)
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


def test_detach_finishes_and_keeps_attachments_until_completion(context):
    runs, _ = context
    async def scenario():
        proceed = asyncio.Event()
        saved, closed = [], []
        async def inner():
            yield "first"
            await proceed.wait()
            for i in range(1000):
                saved.append(i)
                yield str(i)
        delivery = runs.start("A", "owner", inner, lambda: closed.append(True))
        task = runs.tasks["A"]
        assert await anext(delivery) == "first"
        await delivery.aclose()
        assert "A" in runs.active and not closed
        with pytest.raises(ValueError, match="conversation_run_active"):
            runs.start("A", "owner", inner, lambda: None)
        proceed.set()
        await asyncio.wait_for(task, 1)
        assert len(saved) == 1000 and closed == [True]
        assert not runs.active and not runs.tasks
    asyncio.run(scenario())


def test_stop_cleans_up_and_allows_next_turn(context):
    runs, _ = context
    async def scenario():
        closed = []
        async def inner():
            yield "first"
            await asyncio.Event().wait()
        delivery = runs.start("A", "owner", inner, lambda: closed.append(True))
        assert await anext(delivery) == "first"
        assert await runs.stop("A")
        assert closed == [True] and not runs.active
        await delivery.aclose()
        next_delivery = runs.start("A", "owner", inner, lambda: closed.append(True))
        # Stop immediately, before the producer coroutine has entered.
        assert await runs.stop("A")
        await next_delivery.aclose()
        assert closed == [True, True] and not runs.active
    asyncio.run(scenario())


def test_full_delivery_queue_does_not_block_detached_generation(context):
    runs, _ = context
    async def scenario():
        async def inner():
            for i in range(2000):
                yield str(i)
        delivery = runs.start("A", "owner", inner, lambda: None)
        task = runs.tasks["A"]
        await asyncio.sleep(0)
        assert not task.done()
        await delivery.aclose()
        await asyncio.wait_for(task, 1)
        assert not runs.active
    asyncio.run(scenario())


def test_detach_before_first_event_still_drains(context):
    runs, _ = context
    async def scenario():
        async def inner():
            for i in range(2000):
                yield str(i)
        delivery = runs.start("A", "owner", inner, lambda: None)
        task = runs.tasks["A"]
        await delivery.aclose()
        await asyncio.wait_for(task, 1)
        assert not runs.active
    asyncio.run(scenario())


def test_failed_generation_releases_slot_and_attachment(context):
    runs, _ = context
    async def scenario():
        closed = []
        async def inner():
            yield "first"
            raise RuntimeError("provider unavailable")
        delivery = runs.start("A", "owner", inner, lambda: closed.append(True))
        assert await anext(delivery) == "first"
        with pytest.raises(RuntimeError, match="provider unavailable"):
            await anext(delivery)
        await delivery.aclose()
        assert not runs.active and closed == [True]
    asyncio.run(scenario())


def test_stop_endpoint_enforces_owner(context):
    runs, _ = context
    def require_owner(conv, actor):
        raise LookupError("Not owner")
    endpoint = api_function("stop_browser_run", {
        "__package__": "run_presence_fixture", "Depends": lambda value: None,
        "get_user_from_headers": None, "_require_owned_conversation": require_owner,
        "Result": types.SimpleNamespace(succ=lambda value: value),
        "HTTPException": lambda **kwargs: LookupError("Not owner"),
    })
    async def scenario():
        async def inner():
            yield "first"
            await asyncio.Event().wait()
        delivery = runs.start("A", "owner", inner, lambda: None)
        await anext(delivery)
        with pytest.raises(LookupError):
            await endpoint("A", types.SimpleNamespace(user_id="other"))
        assert "A" in runs.active
        assert (await endpoint("A", types.SimpleNamespace(user_id="owner")))["stopped"]
        await delivery.aclose()
    asyncio.run(scenario())


def test_real_http_disconnect_does_not_cancel_producer(context):
    import logging
    from starlette.responses import StreamingResponse
    runs, _ = context
    tree = ast.parse((ROOT / "agentic_data_api.py").read_text(encoding="utf-8"))
    node = next(n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == "_AgentStreamingResponse")
    namespace = {"StreamingResponse": StreamingResponse, "Any": object,
                 "asyncio": asyncio, "logger": logging.getLogger(__name__)}
    exec(compile(ast.Module(body=[node], type_ignores=[]), "response", "exec"), namespace)
    async def scenario():
        sent, proceed = asyncio.Event(), asyncio.Event()
        saved = []
        async def inner():
            yield "data: first\n\n"
            await proceed.wait()
            saved.append("final answer persisted")
            yield "data: done\n\n"
        delivery = runs.start("A", "owner", inner, lambda: None)
        task = runs.tasks["A"]
        async def send(message):
            if message["type"] == "http.response.body":
                sent.set()
                await asyncio.Event().wait()
        async def receive():
            await sent.wait()
            return {"type": "http.disconnect"}
        response = namespace["_AgentStreamingResponse"](delivery, media_type="text/event-stream")
        await asyncio.wait_for(response({"type": "http", "asgi": {"spec_version": "2.0"}}, receive, send), 2)
        assert not task.done() and "A" in runs.active
        proceed.set()
        await asyncio.wait_for(task, 1)
        assert saved == ["final answer persisted"] and not runs.active
    asyncio.run(scenario())


def test_http_wrapper_rejects_duplicate_before_headers(context):
    runs, _ = context
    class Conflict(Exception):
        def __init__(self, status_code, detail):
            self.status_code = status_code
    async def scenario():
        closed = []
        async def inner(*args):
            yield "first"
            await asyncio.Event().wait()
        start = api_function("_react_agent_stream", {
            "__package__": "run_presence_fixture", "_react_agent_stream_inner": inner,
            "_close_turn_attachments_quietly": lambda ctx: closed.append(ctx),
            "HTTPException": Conflict,
        })
        dialogue = types.SimpleNamespace(conv_uid="A", user_name="owner")
        delivery = start(dialogue, attachment_ctx="files", detach_on_disconnect=True)
        await anext(delivery)
        with pytest.raises(Conflict) as error:
            start(dialogue, detach_on_disconnect=True)
        assert error.value.status_code == 409
        await delivery.aclose()
        assert not closed
        await runs.stop("A")
        assert closed == ["files"]
    asyncio.run(scenario())


def test_in_process_caller_retains_cancellation_ownership(context):
    runs, _ = context
    async def scenario():
        started, cancelled = asyncio.Event(), asyncio.Event()
        closed = []
        async def inner(*args):
            started.set()
            try:
                yield "first"
                await asyncio.Event().wait()
            finally:
                cancelled.set()
        stream = api_function("_react_agent_stream", {
            "__package__": "run_presence_fixture", "_react_agent_stream_inner": inner,
            "_close_turn_attachments_quietly": lambda ctx: closed.append(ctx),
        })
        async def scheduled_replay():
            async for event in stream(types.SimpleNamespace(conv_uid="schedule", user_name="owner")):
                pass
        task = asyncio.create_task(scheduled_replay())
        await started.wait()
        task.cancel()
        with pytest.raises(asyncio.CancelledError):
            await task
        assert cancelled.is_set() and closed == [None]
        assert not runs.active and not runs.tasks
    asyncio.run(scenario())


def test_stop_wakes_a_waiting_http_reader(context):
    runs, _ = context
    async def scenario():
        started = asyncio.Event()
        async def inner():
            started.set()
            await asyncio.Event().wait()
            yield "never"
        delivery = runs.start("A", "owner", inner, lambda: None)
        read = asyncio.create_task(anext(delivery))
        await started.wait()
        assert await runs.stop("A")
        with pytest.raises(StopAsyncIteration):
            await asyncio.wait_for(read, 1)
    asyncio.run(scenario())


def test_completion_when_delivery_queue_is_exactly_full_releases_task(context):
    runs, _ = context
    async def scenario():
        async def inner():
            for i in range(256):
                yield str(i)
        delivery = runs.start("A", "owner", inner, lambda: None)
        task = runs.tasks["A"]
        await asyncio.wait_for(task, 1)
        assert not runs.active and not runs.tasks
        assert [event async for event in delivery] == [str(i) for i in range(256)]
    asyncio.run(scenario())


@pytest.mark.parametrize("operation", ["delete", "clear"])
@pytest.mark.parametrize("can_stop", [True, False])
def test_history_mutation_waits_for_run_cleanup(context, monkeypatch, operation, can_stop):
    runs, _ = context
    monkeypatch.setitem(sys.modules, "dbgpt_app.openapi.api_v1.browser_runs", runs)
    endpoint_path = ROOT.parents[4] / "dbgpt-serve/src/dbgpt_serve/conversation/api/endpoints.py"
    calls = []
    class Conflict(Exception):
        def __init__(self, status_code, detail):
            self.status_code = status_code
    helper = api_function("_stop_background_chat_before_mutation", {"HTTPException": Conflict}, endpoint_path)
    endpoint = api_function(operation, {
        "Depends": lambda value: None, "get_service": None,
        "_pipeline_actor": lambda request: types.SimpleNamespace(id="owner"),
        "_require_conversation_owner": lambda *args: calls.append("authorize"),
        "_stop_background_chat_before_mutation": helper,
        "ServeRequest": lambda **kwargs: kwargs,
        "Result": types.SimpleNamespace(succ=lambda value: value),
    }, endpoint_path)
    service = types.SimpleNamespace(**{operation: lambda request: calls.append(operation)})
    async def scenario():
        async def inner():
            yield "first"
            await asyncio.Event().wait()
        delivery = runs.start("A", "owner", inner, lambda: calls.append("cleanup"))
        await anext(delivery)
        if not can_stop:
            async def unavailable(conv):
                return False
            monkeypatch.setattr(runs, "stop", unavailable)
            with pytest.raises(Conflict) as error:
                await endpoint("A", service=service)
            assert error.value.status_code == 409
            assert calls == ["authorize"]
            runs.tasks["A"].cancel()
            try:
                await runs.tasks["A"]
            except asyncio.CancelledError:
                pass
        else:
            await endpoint("A", service=service)
            assert calls == ["authorize", "cleanup", operation]
        await delivery.aclose()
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
