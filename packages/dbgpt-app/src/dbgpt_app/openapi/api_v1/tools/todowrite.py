"""todowrite tool — maintain a session-level structured task list."""

import copy
import json
from typing import Any, Callable, Dict, List, Optional

from dbgpt.agent.resource.tool.base import tool


def make_todowrite(
    todo_list: List[Dict[str, Any]],
    publish_plan: Callable[[List[Dict[str, Any]]], None],
    execution_state: Optional[Dict[str, Any]] = None,
):
    """Return a ``todowrite`` FunctionTool that mutates ``todo_list`` in-place."""

    @tool(
        description=(
            "Create and manage a structured task list for the current session. "
            "Use this tool to plan complex tasks (3+ steps) or tasks containing "
            "2 or more mutually independent subtasks, track progress, and show "
            "the user what you are doing. "
            "Pass the FULL todo list every time (not incremental). "
            "Each todo has: content (brief description), "
            "status (pending | in_progress | completed | cancelled), "
            "priority (high | medium | low). "
            "Set kind='final_response' on the final explanation task, only for delivering the final "
            "chat explanation; never for data collection, calculations, exports "
            "or report generation. On analytical items, optionally attach "
            "evidence_ids (successful artifact IDs) and blocker (what could not "
            "be verified and why). Preserve relevant links when updating the "
            "plan. Keep blocked required work pending. Mark "
            "analysis complete after checking evidence matches the objective. "
            "Use one in_progress task at a time. Batch updates with useful "
            "work. Before terminate, update the FULL plan with confirmed "
            "completed items and their evidence_ids; keep unverified items "
            "pending with a blocker. The final_response item may stay pending "
            "until the final answer is delivered. Skip plans for trivial tasks."
            " Optionally provide estimated_model_calls: your rough total model "
            "calls for the task; revise it if the plan changes. It is not a limit."
            '\nParameter: {"todos": [{"content": "...", "status": "...", '
            '"priority": "..."}]}'
        )
    )
    def todowrite(todos: str, estimated_model_calls: Optional[int] = None) -> str:
        """Update the session todo list (full replacement)."""
        parsed: List[Dict[str, Any]] = []
        try:
            raw = json.loads(todos) if isinstance(todos, str) else todos
            items = raw if isinstance(raw, list) else raw.get("todos", raw)
            if isinstance(items, list):
                for item in items:
                    task = {
                        "content": str(item.get("content", "")),
                        "status": str(item.get("status", "pending")),
                        "priority": str(item.get("priority", "medium")),
                    }
                    if item.get("kind") == "final_response":
                        task["kind"] = "final_response"
                    else:
                        ids = item.get("evidence_ids")
                        if isinstance(ids, list):
                            refs = list(dict.fromkeys(
                                value for value in ids[:8]
                                if isinstance(value, str) and 0 < len(value) <= 160
                            ))
                            if refs:
                                task["evidence_ids"] = refs[:4]
                        blocker = item.get("blocker")
                        if isinstance(blocker, str) and blocker.strip():
                            task["blocker"] = blocker.strip()[:240]
                    parsed.append(task)
        except Exception:
            return json.dumps(
                {
                    "chunks": [
                        {
                            "output_type": "text",
                            "content": "Error: invalid todos JSON",
                        }
                    ]
                },
                ensure_ascii=False,
            )

        # A completed plan may be revised with different work. Reopening the
        # exact same completed tasks is the observed no-progress loop; keep the
        # completed plan visible and ask the model to recover without stopping
        # a potentially valid multi-step analysis.
        same_tasks = (
            len(todo_list) > 1
            and len(todo_list) == len(parsed)
            and [item["content"] for item in todo_list]
            == [item["content"] for item in parsed]
        )
        completed_reset = (
            same_tasks
            and all(item["status"] == "completed" for item in todo_list)
            and all(item["status"] in {"pending", "in_progress"} for item in parsed)
        )
        if execution_state is not None and completed_reset:
            count = execution_state.get("_completed_plan_reset_count", 0) + 1
            execution_state["_completed_plan_reset_count"] = count
            return json.dumps(
                {
                    "success": False,
                    "error_code": "PLAN_ALREADY_COMPLETE",
                    "chunks": [{"output_type": "text", "content": (
                        "This exact plan is already complete. Reuse the existing "
                        "results and call terminate with the answer, or create a "
                        "new plan describing genuinely different remaining work."
                    )}],
                    "tool_recovery": {
                        "status": "RECOVERY_SUGGESTED",
                        "reason": "completed_plan_reopened",
                        "attempts": count,
                    },
                    "__todos__": list(todo_list),
                },
                ensure_ascii=False,
            )
        if execution_state is not None:
            execution_state["_completed_plan_reset_count"] = 0
            from dbgpt.agent.expand.model_progress import set_estimate

            set_estimate(execution_state, estimated_model_calls)

        if todo_list != parsed:
            todo_list[:] = parsed
            publish_plan(copy.deepcopy(parsed))

        total = len(parsed)
        done = sum(1 for t in parsed if t["status"] == "completed")
        return json.dumps(
            {
                "chunks": [
                    {
                        "output_type": "text",
                        "content": f"Todo list updated: {done}/{total} completed",
                    }
                ],
                "__todos__": parsed,
            },
            ensure_ascii=False,
        )

    return todowrite
