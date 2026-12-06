"""Regression coverage for Agent routes that skip initial tool discovery."""

import ast
from pathlib import Path
from types import SimpleNamespace

import pytest

from dbgpt_app.openapi.api_v1.tool_names import tool_availability_guidance


@pytest.mark.parametrize(
    ("route", "tool_names", "expects_progress"),
    [
        ({"dashboard_agent_mode": True}, ["sql_query"], False),
        ({"suite_binding": object()}, ["session_evidence"], True),
        ({"creation_mode": "expert_suite"}, ["session_evidence"], True),
        ({"tool_mode": "knowledge"}, [], False),
    ],
)
def test_progress_setup_runs_when_initial_tool_discovery_is_skipped(
    route, tool_names, expects_progress
):
    source = Path(__file__).parents[1] / "agentic_data_api.py"
    tree = ast.parse(source.read_text(encoding="utf-8"))
    fn = next(
        node for node in tree.body
        if isinstance(node, ast.AsyncFunctionDef)
        and node.name == "_react_agent_stream_impl"
    )
    start = next(
        index for index, node in enumerate(fn.body)
        if isinstance(node, ast.Assign)
        and any(
            isinstance(target, ast.Name) and target.id == "discovery_catalog_names"
            for target in node.targets
        )
    )
    provider = next(
        index for index, node in enumerate(fn.body)
        if isinstance(node, ast.FunctionDef) and node.name == "analysis_progress"
    )
    code = ast.Module(
        body=[
            node for node in fn.body[start:provider + 2]
            if not isinstance(node, ast.ImportFrom)
        ],
        type_ignores=[],
    )
    context = {
        "suite_binding": None,
        "dashboard_agent_mode": False,
        "creation_mode": None,
        "tool_mode": None,
        "tool_pack": SimpleNamespace(
            sub_resources=[SimpleNamespace(name=name) for name in tool_names]
        ),
        "tool_availability_guidance": tool_availability_guidance,
        "workflow_prompt": "",
        "react_state": {},
        **route,
    }
    exec(compile(code, str(source), "exec"), context)
    assert ("_analysis_progress_provider" in context["react_state"]) == expects_progress
