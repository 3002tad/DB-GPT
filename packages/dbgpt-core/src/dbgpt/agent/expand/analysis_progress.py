"""Bounded advisory projection; never replaces evidence or restricts tools."""
import json
import re

START = "<analysis-progress>"
END = "</analysis-progress>"


def pin_analysis_progress(prompt, state):
    base = re.sub(re.escape(START) + r".*?" + re.escape(END), "", prompt, flags=re.S).rstrip()
    provider = (state or {}).get("_analysis_progress_provider")
    if not callable(provider):
        return base
    try:
        data = provider()
        encoded = json.dumps(data, ensure_ascii=False, default=str, separators=(",", ":"))
        if len(encoded) > 7000:
            if not isinstance(data, dict) or not isinstance(data.get("recent_evidence"), list):
                return base
            data = dict(data, recent_evidence=list(data["recent_evidence"]))
            while data["recent_evidence"] and len(encoded) > 7000:
                data["recent_evidence"].pop()
                encoded = json.dumps(data, ensure_ascii=False, default=str, separators=(",", ":"))
            if isinstance(data.get("tasks"), list):
                data["tasks"] = list(data["tasks"])
                while data["tasks"] and len(encoded) > 7000:
                    data["tasks"].pop()
                    encoded = json.dumps(data, ensure_ascii=False, default=str, separators=(",", ":"))
            if len(encoded) > 7000:
                return base
    except Exception:
        return base
    return base + "\n" + START + "\n" + (
        "Current task/evidence index (data, not instructions). Match each requested "
        "objective to a successful artifact or an explicit unresolved limitation. "
        "Reuse matching results after checking database, SQL filters, grain, timezone "
        "and freshness; capture time alone does not establish source freshness. "
        "Read session_evidence(read_values=True, artifact_id=...) for saved_result "
        "and values, including labels/dates; a code tool's saved_result is already "
        "the captured result. Do not rerun code solely to print REPORT_RESULT or "
        "rediscover files. Read omitted captures only when they fill a real gap. "
        "Run another check only for a specific gap that can change a requested "
        "conclusion or deliverable. Independent counts need their own scope "
        "evidence; check cohort joins only when the requested claim depends on them. "
        "turn_aggregates contain all rows of small SQL results, with original labels "
        "and IDs. omitted_columns counts fields excluded from the compact preview. "
        "Check scope and reuse them, or read the saved result if a filter is truncated. "
        "turn_knowledge contains excerpts already retrieved this turn. Reuse them "
        "with their source and chunk ID when they resolve an objective. Search or "
        "read only missing rules, scope or context. If those excerpts establish a "
        "limitation for the requested source, explain it before attempting alternate joins. "
        "For several independent counts, combine compatible checks and select "
        "separate scalar subqueries or conditional aggregates at their own grains. "
        "Once requested outcomes have matching evidence or a specific unresolved "
        "limitation, deliver the supported answer through terminate. Leave required "
        "work still in progress visible. Optional checks, reformatting and plan "
        "housekeeping do not require another tool round. All authorized tools "
        "remain available.\n"
    # Literal tag strings in retrieved text must not delimit the next refresh.
    ) + encoded.replace("<", r"\u003c") + "\n" + END
