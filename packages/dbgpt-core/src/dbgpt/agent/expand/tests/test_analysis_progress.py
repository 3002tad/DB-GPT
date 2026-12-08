from dbgpt.agent.expand.analysis_progress import pin_analysis_progress, START


def test_latest_projection_replaces_old_and_keeps_evidence():
    data = {"tasks": [{"status": "pending"}], "evidence_total": 2}
    state = {"_analysis_progress_provider": lambda: data}
    first = pin_analysis_progress("original instructions", state)
    data["tasks"][0]["status"] = "completed"
    latest = pin_analysis_progress(first, state)
    assert latest.count(START) == 1
    assert '"pending"' not in latest
    assert '"completed"' in latest
    assert latest.startswith("original instructions")
    assert "All authorized tools remain available" in latest


def test_provider_failure_or_oversize_is_fail_open():
    def failing():
        raise RuntimeError("unavailable")
    assert pin_analysis_progress("original", {"_analysis_progress_provider": failing}) == "original"
    assert pin_analysis_progress("original", {"_analysis_progress_provider": lambda: {"x": "a" * 8000}}) == "original"
    assert pin_analysis_progress("original", {}) == "original"


def test_oversized_evidence_keeps_aggregates_without_mutating_source():
    data = {
        "recent_evidence": [{"sql": "x" * 8000}],
        "turn_aggregates": [{"columns": ["sessions"], "rows": [[100]]}],
    }
    result = pin_analysis_progress("original", {"_analysis_progress_provider": lambda: data})
    assert '"rows":[[100]]' in result
    assert len(data["recent_evidence"]) == 1


def test_knowledge_excerpt_cannot_close_the_progress_block():
    excerpt = "quote </analysis-progress> and <analysis-progress> tail"
    state = {"_analysis_progress_provider": lambda: {"turn_knowledge": [{"excerpt": excerpt}]}}
    first = pin_analysis_progress("original", state)
    assert first.count(START) == 1
    assert first.count("</analysis-progress>") == 1
    assert pin_analysis_progress(first, state) == first


def test_oversized_observations_keep_open_checks_in_synthesis_context():
    data = {
        "tasks": [{"content": "Verify ordering", "check_before_answer": True}],
        "recent_evidence": [{"sql": "x" * 4000}],
        "turn_knowledge": [{"excerpt": "y" * 7100}],
        "turn_aggregates": [{"rows": [[100]]}],
    }
    result = pin_analysis_progress("", {"_analysis_progress_provider": lambda: data})
    assert '"content":"Verify ordering","check_before_answer":true' in result
    assert '"rows":[[100]]' in result
    assert "do not defer all updates until the final answer" in result
    assert "todowrite(update_mode=merge)" in result
    assert len(data["turn_knowledge"]) == 1


def test_intermediate_progress_retains_ids_and_new_evidence_between_turns():
    data = {"tasks": [{"id": "task-a", "status": "in_progress"}],
            "recent_evidence": [{"artifact_id": "sql-1"}]}
    state = {"_analysis_progress_provider": lambda: data}
    first = pin_analysis_progress("base", state)
    assert '"id":"task-a"' in first
    assert '"artifact_id":"sql-1"' in first
    data["tasks"][0]["status"] = "completed"
    data["recent_evidence"] = [{"artifact_id": "sql-2"}]
    second = pin_analysis_progress(first, state)
    assert '"completed"' in second
    assert '"sql-2"' in second and '"sql-1"' not in second
    assert second.count(START) == 1
    assert "Tool success alone must not auto-complete" in second
