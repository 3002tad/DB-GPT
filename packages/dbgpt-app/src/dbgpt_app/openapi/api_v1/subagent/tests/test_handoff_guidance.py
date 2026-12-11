"""Offline checks of the actual sub-agent prompt, without model calls."""

import ast
from pathlib import Path
from types import SimpleNamespace


def prompt(goal, context=None, language="vi"):
    path = Path(__file__).resolve().parents[1] / "dispatcher.py"
    tree = ast.parse(path.read_text(encoding="utf-8"))
    nodes = [node for node in tree.body if
             isinstance(node, ast.Assign) and any(
                 isinstance(target, ast.Name) and target.id == "_SUB_AGENT_PROMPT_TEMPLATE"
                 for target in node.targets)
             or isinstance(node, ast.FunctionDef) and node.name == "_build_sub_prompt"]
    namespace = {"Optional": __import__("typing").Optional,
                 "PromptTemplate": lambda **kwargs: SimpleNamespace(**kwargs)}
    exec(compile(ast.Module(body=nodes, type_ignores=[]), str(path), "exec"), namespace)
    return namespace["_build_sub_prompt"](goal, context, language).template


def test_vietnamese_handoff_keeps_source_literals_but_localizes_prose():
    value = prompt("count orders", "status=pending; artifact=existing")
    assert "status=pending; artifact=existing" in value
    assert "headings, table labels" in value
    assert "mixed-language fragments" in value
    assert "literal status values" in value
    assert "Trạng thái: hoàn thành" in value


def test_counts_remain_open_to_needed_tools_without_scope_inflation():
    value = prompt("count sessions")
    assert "prefer one aggregate" in value
    assert "Reuse supplied schema and confirmed evidence" in value
    assert "specific ambiguity" in value
    assert "not query caps" in value
    assert "When done, call" in value


def test_handoff_does_not_equate_source_status_or_row_quality_to_other_scopes():
    value = prompt("check status")
    assert "neither the presence nor the absence" in value
    assert "dataset or semantic release" in value
    assert "without upgrading or downgrading other scopes" in value


def test_english_prompt_still_selects_english():
    value = prompt("count", language="en")
    assert "Write every user-visible text in English" in value
    assert "Status: completed" in value
