"""Resource selections and private replay references for owned conversations."""

import copy
import re
from typing import Any, Dict, Iterable, Optional

RESOURCE_KEYS = (
    "database_name", "database_type", "knowledge_space_name", "knowledge_space_id",
    "skill_name", "skill_id",
)


def skill_command_name(text: str, known_names: Iterable[str]) -> Optional[str]:
    """Resolve only a leading command naming an available registered skill."""
    text = re.sub(
        r"^\s*(?:\[(?:Database|Knowledge):[^\]\r\n]*\]\s*)+",
        "", text, flags=re.IGNORECASE,
    )
    command = re.match(r"^\s*/([\w-]+)(?=\s|$)", text)
    if not command:
        return None
    names = {name.casefold(): name for name in known_names}
    return names.get(command[1].casefold())


def resource_context_snapshot(ext_info: Any) -> Dict[str, Any]:
    # An explicit empty selection is meaningful: do not inherit an older turn.
    source = ext_info if isinstance(ext_info, dict) else {}
    source = dict(source)
    if not source.get("knowledge_space_name") and isinstance(source.get("knowledge_space"), str):
        source["knowledge_space_name"] = source["knowledge_space"]
    result = {key: None for key in RESOURCE_KEYS}
    # Exact references required for schedule replay; never store provider keys,
    # arbitrary extension objects or connection strings in replay metadata.
    allowed = (
        "database_name", "database_type", "knowledge_space_name", "knowledge_space_id",
        "skill_name", "skill_id", "connector_ids", "file_ids", "file_path", "file_paths",
        "input_files", "dataset_id", "suite", "suite_command", "harness_engine",
        "creation_mode", "dashboard_template", "locale",
    )
    result["replay_ext_info"] = {
        key: copy.deepcopy(source[key]) for key in allowed if key in source
    }
    for key in RESOURCE_KEYS:
        value = source.get(key)
        if isinstance(value, str) and 0 < len(value) <= 256:
            result[key] = value
        elif key.endswith("_id") and type(value) is int and value > 0:
            result[key] = value
    return result
