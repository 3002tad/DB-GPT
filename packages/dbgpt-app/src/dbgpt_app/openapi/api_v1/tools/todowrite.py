"""todowrite tool — maintain a session-level structured task list."""

import copy
import json
import threading
import uuid
from typing import Any, Callable, Dict, List, Optional

from dbgpt.agent.resource.tool.base import tool


def make_todowrite(
    todo_list: List[Dict[str, Any]],
    publish_plan: Callable[[List[Dict[str, Any]]], None],
    execution_state: Optional[Dict[str, Any]] = None,
):
    """Return a ``todowrite`` FunctionTool that mutates ``todo_list`` in-place."""

    plan_lock = threading.RLock()

    @tool(
        description=(
            "Create and manage a structured task list for the current session. "
            "Use this tool to plan complex tasks (3+ steps) or tasks containing "
            "2 or more mutually independent subtasks, track progress, and show "
            "the user what you are doing. "
            "Create the initial plan, then use update_mode=merge with only changed items and their stable id returned in __todos__. "
            "Use update_mode=replace only to deliberately create or replace a plan. "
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
            "Independent tasks may be in_progress simultaneously. Update each task promptly when its evidence is ready; "
            "do not wait for unrelated parallel work. Tool success alone does not prove a business task complete. "
            "Before terminate, update changed tasks with confirmed "
            "completed items and their evidence_ids; keep unverified items "
            "pending with a blocker. The final_response item may stay pending "
            "until the final answer is delivered. Skip plans for trivial tasks."
            " Optionally provide estimated_model_calls: your rough total model "
            "calls for the task; revise it if the plan changes. It is not a limit."
            '\nParameter: {"todos": [{"content": "...", "status": "...", '
            '"priority": "..."}]}'
        )
    )
    def todowrite(
        todos: str, estimated_model_calls: Optional[int] = None,
        update_mode: str = "auto",
    ) -> str:
        """Patch tasks by stable ID; accept legacy full snapshots without IDs."""
        with plan_lock:
            parsed: List[Dict[str, Any]] = []
            try:
                raw = json.loads(todos) if isinstance(todos, str) else todos
                items = raw if isinstance(raw, list) else raw.get("todos")
                if not isinstance(items, list) or not all(isinstance(item, dict) for item in items):
                    raise ValueError("Expected a list of tasks")
                if update_mode not in {"auto", "merge", "replace"}:
                    raise ValueError("Invalid update_mode")
                merge = update_mode == "merge" or (
                    update_mode == "auto" and any(item.get("id") for item in items)
                )
                # Stage the entire mutation before committing: invalid patches never
                # partially update a plan. The outer lock serializes tool invocations.
                parsed = copy.deepcopy(todo_list) if merge else []
                seen = set()
                for item in items:
                    task_id = item.get("id")
                    if task_id is not None and (not isinstance(task_id, str) or not task_id.strip() or len(task_id) > 160):
                        raise ValueError("Invalid task id")
                    previous = next((task for task in todo_list if (
                        task.get("id") == task_id if task_id else task.get("content") == item.get("content")
                    )), None)
                    if task_id and previous is None and not str(item.get("content", "")).strip():
                        raise ValueError("Unknown task id requires content")
                    task = copy.deepcopy(previous) if previous else {
                        "id": task_id or "task-" + uuid.uuid4().hex[:12],
                        "status": "pending", "priority": "medium",
                    }
                    task.setdefault("id", task_id or "task-" + uuid.uuid4().hex[:12])
                    task.setdefault("status", "pending")
                    task.setdefault("priority", "medium")
                    for key in ("content", "status", "priority"):
                        if key in item:
                            task[key] = str(item[key])
                    if not str(task.get("content", "")).strip():
                        raise ValueError("Task content is required")
                    if task["status"] not in {"pending", "in_progress", "completed", "cancelled"}:
                        raise ValueError("Invalid task status")
                    if task["priority"] not in {"high", "medium", "low"}:
                        raise ValueError("Invalid task priority")
                    if task["id"] in seen:
                        raise ValueError("Duplicate task id")
                    seen.add(task["id"])
                    if "kind" in item:
                        if item["kind"] == "final_response":
                            task["kind"] = "final_response"
                        else:
                            task.pop("kind", None)
                    if "evidence_ids" in item:
                        if not isinstance(item["evidence_ids"], list):
                            raise ValueError("evidence_ids must be a list")
                        task["evidence_ids"] = list(dict.fromkeys(
                            value for value in item["evidence_ids"][:8]
                            if isinstance(value, str) and 0 < len(value) <= 160
                        ))[:4]
                    if "blocker" in item:
                        task["blocker"] = str(item["blocker"] or "").strip()[:240]
                    index = next((i for i, old in enumerate(parsed) if old.get("id") == task["id"]), None)
                    if index is not None:
                        parsed[index] = task
                    else:
                        parsed.append(task)
            except (ValueError, TypeError, AttributeError):
                return json.dumps({"success": False, "error_code": "INVALID_TODO_PATCH",
                    "chunks": [{"output_type": "text", "content":
                        "Invalid todo update. Use existing task IDs for patches, valid statuses and unique IDs; new tasks need content."}],
                    "__todos__": copy.deepcopy(todo_list)}, ensure_ascii=False)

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

            active = [task for task in parsed if task["status"] != "cancelled"]
            total = len(active)
            done = sum(1 for task in active if task["status"] == "completed")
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
