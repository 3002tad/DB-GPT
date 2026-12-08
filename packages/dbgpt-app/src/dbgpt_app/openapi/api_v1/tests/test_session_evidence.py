"""Follow-up reuse from real persisted captures, without source queries or LLMs."""
import ast
import json
from decimal import Decimal
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import pytest

from dbgpt.core.interface import report_capture
from dbgpt.core.interface.report_capture import ArtifactCaptureContext, capture_sql_execution, capture_python_execution
from dbgpt_app.openapi.api_v1.tools.evidence_catalog import EvidenceCatalog, SessionArtifactSink
from dbgpt_app.openapi.api_v1.tools.session_evidence import evidence_page, inventory_prompt, make_session_evidence
from dbgpt_app.openapi.api_v1.tools.sql_query import make_sql_query
from dbgpt_app.openapi.api_v1.tools.sql_result_scope import describe_sql_result_scope
from dbgpt_app.openapi.api_v1.tools.todowrite import make_todowrite


def test_progress_tasks_preserve_patch_ids_without_certifying_completion():
    from dbgpt_app.openapi.api_v1.tools.session_evidence import _task_evidence
    tasks = [{"id": "task-check", "content": "Verify coverage", "status": "in_progress"}]
    result = _task_evidence(tasks, [])
    assert result[0]["id"] == "task-check"
    assert result[0]["check_before_answer"] is True
    assert result[0]["status"] == "in_progress"
from dbgpt.agent.expand.analysis_progress import pin_analysis_progress
from dbgpt_app.openapi.api_v1.suite_binder import SuiteBinding
from dbgpt_app.openapi.api_v1.tools.tool_catalog import BASE_TOOLS
from dbgpt.agent.resource.tool.pack import ToolPack
from dbgpt_app.openapi.api_v1.react_prompt import build_react_prompt_template


@pytest.fixture
def captures(tmp_path, monkeypatch):
    blob_root = tmp_path / 'blobs'
    blob_root.mkdir()
    monkeypatch.setattr(report_capture, 'artifact_storage_root', lambda: blob_root)
    catalog = EvidenceCatalog(tmp_path / 'catalog.sqlite3', owner_id='alice')
    first = SessionArtifactSink(ArtifactCaptureContext(conv_uid='thread', run_id='turn-1'), catalog)
    sql = capture_sql_execution(sql="SELECT COUNT(*) AS ticket_count FROM support_tickets WHERE priority='high'",
        database='service-desk', duration_ms=1, columns=['ticket_count'], rows=[[42]], artifact_sink=first)
    python = capture_python_execution(code="REPORT_RESULT={'median_duration': 3.5}",
        duration_ms=1, status='succeeded', exit_code=0, stdout='', stderr='',
        result_inline={'median_duration': 3.5}, artifact_sink=first)
    capture_sql_execution(sql='SELECT missing_column', database='service-desk',
        duration_ms=1, error='column missing', artifact_sink=first)
    followup = SessionArtifactSink(ArtifactCaptureContext(conv_uid='thread', run_id='turn-2'),
                                  catalog, include_prior=True)
    return catalog, first, followup, sql, python


def test_initial_inventory_metadata_only_prior_scope_and_literal_prompt_render(captures):
    _, _, sink, sql, python = captures
    with patch.object(report_capture, 'read_artifact_result', side_effect=AssertionError('no eager data loads')):
        prompt = inventory_prompt(sink, current_database='another-database')
    assert sql in prompt and python in prompt
    assert 'another-database' in prompt and 'service-desk' in prompt
    assert 'source freshness' in prompt and 'unknown scope' in prompt
    assert 'SELECT missing_column' not in prompt
    assert '42' not in json.dumps([x['recorded_scope'] for x in evidence_page(sink)['artifacts']])
    assert all(x['recorded_scope'] is None for x in evidence_page(sink)['artifacts'])
    assert 'uri' not in json.dumps(evidence_page(sink))
    rendered = build_react_prompt_template(prompt + '\nCurrent request', financial_enabled=False).format(
        native_function_calling=True, action_space='', action_space_names='session_evidence,sql_query,code,terminate')
    assert rendered.count('## Prior session evidence inventory') == 1
    assert 'Current request' in rendered and 'sql_query,code' in rendered


def test_exact_old_sql_and_python_values_survive_restart(captures):
    _, _, sink, sql, python = captures
    tool = make_session_evidence({'_report_artifact_sink': sink})
    result = json.loads(tool(artifact_id=sql, read_values=True))
    assert result['scalars'][0]['value'] == 42
    assert result['scalars'][0]['status'] == 'captured_value'
    assert result['artifacts'][0]['run_id'] == 'turn-1'
    assert result['freshness'] == 'not_refreshed'
    assert result['business_meaning'] == 'producer_label_not_certified'
    result = json.loads(tool(artifact_id=python, read_values=True, query='median'))
    assert result['scalars'][0]['value'] == 3.5
    assert json.loads(tool(artifact_id=python, query='absent'))['scalar_total'] == 0
    assert evidence_page(sink, query='median_duration')['total'] == 1
    assert 'median_duration' in inventory_prompt(sink)
    assert '3.5' not in inventory_prompt(sink)


def test_progress_counts_only_include_compact_current_turn_sql(captures):
    _, _, sink, old_sql, _ = captures
    current = capture_sql_execution(
        sql="SELECT event_type, COUNT(*) AS sessions FROM fixture GROUP BY event_type",
        database="fixture", columns=["event_type", "sessions"],
        rows=[["product_viewed", 57475], ["checkout_started", 3709]],
        duration_ms=1, artifact_sink=sink,
    )
    for index in range(7):
        capture_sql_execution(
            sql=f"SELECT {index} AS diagnostic", database="fixture",
            columns=["diagnostic"], rows=[[index]], duration_ms=1, artifact_sink=sink,
        )
    page = evidence_page(sink, limit=6, include_turn_aggregates=True)
    assert current not in {item["artifact_id"] for item in page["artifacts"]}
    item, = page["turn_aggregates"]
    assert item["artifact_id"] == current and item["artifact_id"] != old_sql
    assert item["columns"] == ["event_type", "sessions"]
    assert item["rows"] == [["product_viewed", 57475], ["checkout_started", 3709]]
    assert "turn_aggregates" not in evidence_page(sink, artifact_id=current)


def test_progress_flags_unverified_objectives_even_when_plan_says_complete(captures):
    _, _, sink, existing_sql, _ = captures
    tasks = []
    make_todowrite(tasks, lambda *_: None)(todos=json.dumps([
        {"content": "Verify coverage", "status": "completed",
         "evidence_ids": [existing_sql, existing_sql]},
        {"content": "Verify ordered chain", "status": "completed",
         "evidence_ids": ["sql-missing"]},
        {"content": "Verify observed linkage", "status": "pending",
         "blocker": "No common key in authorized data"},
        {"content": "Return answer", "status": "pending", "kind": "final_response"},
    ]))
    checks = evidence_page(sink, task_plan=tasks)["tasks"]
    by_name = {item["content"]: item for item in checks}
    assert "tasks" not in evidence_page(sink, task_plan=[])
    assert "Return answer" not in by_name
    assert by_name["Verify coverage"]["evidence_ids"] == [existing_sql]
    assert "check_before_answer" not in by_name["Verify coverage"]
    assert by_name["Verify ordered chain"]["check_before_answer"] is True
    assert by_name["Verify ordered chain"]["missing_evidence_ids"] is True
    assert by_name["Verify observed linkage"]["blocker"] == (
        "No common key in authorized data"
    )
    assert checks[0]["content"] == "Verify ordered chain"


def test_progress_keeps_matched_kb_excerpt_once_with_current_turn_provenance(captures):
    _, first, sink, _, _ = captures
    locator = {"knowledge_id": "kb", "document_id": 7, "chunk_id": "correlation"}
    rule = "Observed search-to-cart has insufficient correlation."
    with report_capture.bind_artifact_sink(first):
        report_capture.capture_reference_artifact(
            reference_type="knowledge", source_id="old", source_name="old KB",
            action="knowledge.cat", duration_ms=1, excerpt="Prior rule.",
            locator={**locator, "chunk_id": "old"},
        )
    with report_capture.bind_artifact_sink(sink):
        for _ in range(2):
            report_capture.capture_reference_artifact(
                reference_type="knowledge", source_id="correlation",
                source_name="Semantic guide", action="knowledge.grep", duration_ms=1,
                excerpt="Other context " * 32 + "\n" + rule,
                locator={**locator, "chunk_start_line": 20, "matched_lines": [21]},
            )
    entry, = evidence_page(sink, include_turn_knowledge=True)["turn_knowledge"]
    assert entry["source"] == "Semantic guide"
    assert entry["chunk_id"] == "correlation" and entry["excerpt"] == rule
    assert "turn_knowledge" not in evidence_page(sink)


def test_wide_summary_retains_counts_and_time_bounds(captures):
    _, _, sink, _, _ = captures
    count_fields = [
        "sessions_count", "product_view_sessions", "checkout_start_sessions",
        "cart_linked_sessions", "order_records", "order_records_on",
    ]
    bounds = [f"{domain}_{edge}" for domain in ("sessions", "events", "cartlinks", "orders")
              for edge in ("min", "max")]
    counts = [101750, 57475, 3709, 5661, 2539, 2428]
    timestamps = ["2025-11-01T00:00:02+00:00", "2026-11-04T23:56:42+00:00"] * 4
    artifact_id = capture_sql_execution(
        sql="SELECT COUNT(*) FROM example", database="fixture", duration_ms=1,
        columns=count_fields + bounds, rows=[counts + timestamps], artifact_sink=sink,
    )
    entry, = evidence_page(sink, include_turn_aggregates=True)["turn_aggregates"]
    assert entry["artifact_id"] == artifact_id
    assert entry["columns"] == count_fields + bounds
    assert entry["rows"] == [counts + timestamps]
    assert entry["omitted_columns"] == 0


def test_sql_aggregate_keeps_its_own_scope_in_prompt_and_after_restart(captures):
    catalog, _, sink, _, _ = captures

    class Connector:
        _db_name = "fixture"
        dialect = "postgresql"

        def run(self, sql):
            if "dataset_coverage" in sql:
                return [["dataset_id"], ["historical"]]
            return [["sessions", "orders"], [101750, 2539]]

    query = make_sql_query({"_report_artifact_sink": sink}, Connector())
    coverage = json.loads(query(sql="SELECT dataset_id FROM demo.dataset_coverage"))
    assert coverage["recorded_scope"]["scope"]["dataset"]["returned_ids"] == ["historical"]
    metrics = json.loads(query(sql=(
        "SELECT (SELECT COUNT(DISTINCT (dataset_id, session_id)) FROM demo.sessions)"
        " AS sessions, (SELECT COUNT(*) FROM demo.orders) AS orders"
    )))
    expected = {
        "scope": {
            "dataset": {"status": "unknown"},
            "relations": ["demo.sessions", "demo.orders"],
        }
    }
    assert metrics["recorded_scope"]["scope"] == expected["scope"]
    assert "FROM demo.orders" in metrics["recorded_scope"]["field_definitions"]["orders"]

    page = evidence_page(sink, include_turn_aggregates=True)
    entry, = page["turn_aggregates"]
    assert entry["artifact_id"] == metrics["artifact_id"]
    assert entry["recorded_scope"] == metrics["recorded_scope"]
    assert entry["rows"] == [[101750, 2539]]
    prompt = pin_analysis_progress(
        "", {"_analysis_progress_provider": lambda: {"turn_aggregates": [entry]}}
    )
    assert "A coverage lookup does not scope" in prompt
    assert '"dataset":{"status":"unknown"}' in prompt

    restored = SessionArtifactSink(
        ArtifactCaptureContext(conv_uid="thread", run_id="turn-3"),
        catalog,
        include_prior=True,
    )
    saved = evidence_page(restored, artifact_id=metrics["artifact_id"])["artifacts"][0]
    assert saved["recorded_scope"] == metrics["recorded_scope"]


def test_synthesis_preserves_subgroup_labels_field_filters_and_decimal_values(captures):
    _, _, sink, _, _ = captures

    class Connector:
        dialect = "postgresql"

        def run(self, sql):
            return [
                ["period", "orders", "on_orders", "amount"],
                ["Nov", 360, 350, Decimal("123.45")],
                ["Dec", 413, 400, Decimal("987.60")],
            ]

    query = make_sql_query({"_report_artifact_sink": sink}, Connector())
    result = json.loads(query(sql=(
        "SELECT period, COUNT(*) AS orders, "
        "COUNT(*) FILTER (WHERE reference_state = 'ON') AS on_orders, "
        "SUM(amount) AS amount FROM demo.orders GROUP BY period"
    )))
    entry, = evidence_page(sink, include_turn_aggregates=True)["turn_aggregates"]
    assert entry["artifact_id"] == result["artifact_id"]
    assert entry["columns"] == ["period", "orders", "on_orders", "amount"]
    assert entry["rows"] == [
        ["Nov", 360, 350, {"$decimal": "123.45"}],
        ["Dec", 413, 400, {"$decimal": "987.60"}],
    ]
    fields = entry["recorded_scope"]["field_definitions"]
    assert fields["orders"] == "COUNT(*)"
    assert "WHERE reference_state = 'ON'" in fields["on_orders"]


def test_sql_scope_preserves_dataset_filter_date_predicates_and_grouping():
    result = describe_sql_result_scope(
        "SELECT utm_source, COUNT(DISTINCT (dataset_id, session_id)) AS sessions "
        "FROM demo.sessions WHERE dataset_id = 'historical' "
        "AND started_at >= DATE '2025-11-01' AND started_at < DATE '2026-11-01' "
        "GROUP BY utm_source",
        ["utm_source", "sessions"],
        [["facebook", 23971]],
        dialect="postgresql",
    )
    assert result["scope"]["dataset"] == {
        "status": "sql_filter",
        "filter_ids": ["historical"],
    }
    assert result["grain"] == {
        "group_by": ["utm_source"],
        "distinct_count_keys": {"sessions": "DISTINCT (dataset_id, session_id)"},
    }
    lower, upper = result["time_window"]["top_level_date_predicates"]
    assert "started_at >=" in lower and "2025-11-01" in lower
    assert "started_at <" in upper and "2026-11-01" in upper


@pytest.mark.parametrize("sql", [
    "SELECT COUNT(*) FROM demo.sessions WHERE dataset_id = 'historical' OR campaign = 'x'",
    "SELECT 'historical' AS dataset_id FROM demo.sessions",
    "SELECT (SELECT COUNT(*) FROM demo.orders) AS n FROM demo.sessions "
    "WHERE dataset_id = 'historical'",
])
def test_sql_scope_leaves_unproven_dataset_unknown(sql):
    evidence = describe_sql_result_scope(
        sql, ["dataset_id"], [["historical"]], dialect="postgresql"
    )
    assert evidence["scope"]["dataset"] == {"status": "unknown"}


def test_recorded_scope_quality_and_private_locators_are_not_guessed_or_leaked(captures):
    _, first, sink, sql, _ = captures
    item = next(a for a in first.snapshot() if a.artifact_id == sql).model_copy(deep=True)
    item.artifact_id = 'sql-explicit-scope'
    item.metadata.update(grain='ticket', scope={'priority': 'high'},
        time_window={'start': '2024-01-01', 'end_exclusive': '2024-02-01'},
        quality={'status': 'UNVERIFIED'},
        parameters={'region': 'north', 'api_key': 'private-value', 'uri': 'file:///private'})
    first.record(item)
    result = evidence_page(sink, artifact_id=item.artifact_id)['artifacts'][0]
    assert result['recorded_scope']['grain'] == 'ticket'
    assert result['recorded_scope']['quality']['status'] == 'UNVERIFIED'
    assert result['recorded_scope']['time_window']['start'] == '2024-01-01'
    assert result['recorded_scope']['parameters'] == {'region': 'north'}
    assert 'private-value' not in json.dumps(result)


def test_no_other_owner_session_or_current_turn_in_initial_inventory(captures):
    catalog, _, sink, _, _ = captures
    for other in (
        SessionArtifactSink(ArtifactCaptureContext(conv_uid='other-thread', run_id='turn-2'), catalog, include_prior=True),
        SessionArtifactSink(ArtifactCaptureContext(conv_uid='thread', run_id='turn-2'),
            EvidenceCatalog(catalog.path, owner_id='bob'), include_prior=True),
    ):
        assert inventory_prompt(other) == ''
        assert evidence_page(other)['total'] == 0
    current = capture_sql_execution(sql='SELECT 777 AS current', database='test', duration_ms=1,
        columns=['current'], rows=[[777]], artifact_sink=sink)
    assert current not in inventory_prompt(sink)
    assert current in json.dumps(evidence_page(sink))


def test_bounded_inventory_and_full_catalog_remain_accessible(captures):
    catalog, first, _, _, _ = captures
    for i in range(15):
        capture_sql_execution(sql=f'SELECT {i} AS measurement', database='weather', duration_ms=1,
            columns=['measurement'], rows=[[i]], artifact_sink=first)
    sink = SessionArtifactSink(ArtifactCaptureContext(conv_uid='thread', run_id='turn-3'), catalog, include_prior=True)
    with patch.object(report_capture, 'read_artifact_result', side_effect=AssertionError('metadata only')):
        prompt = inventory_prompt(sink, max_chars=1200)
    data = json.loads(prompt.split('\n')[-1])
    assert data['omitted'] > 0 and data['shown'] < data['total']
    assert len(json.dumps(data)) < 1400
    found = []
    offset = 0
    while True:
        result = evidence_page(sink, offset=offset, limit=4)
        found.extend(x['artifact_id'] for x in result['artifacts'])
        if result['next_offset'] is None:
            break
        offset = result['next_offset']
    assert len(set(found)) == data['total'] == 17
    assert evidence_page(sink, query='weather')['total'] == 15


def test_corrupt_or_missing_blob_is_not_replaced_with_invented_value(captures):
    _, _, sink, sql, _ = captures
    artifact = next(a for a in sink.snapshot() if a.artifact_id == sql)
    report_capture.artifact_content_path(artifact.result.uri).write_text('corrupted')
    tool = make_session_evidence({'_report_artifact_sink': sink})
    value = json.loads(tool(artifact_id=sql, read_values=True))['scalars'][0]
    assert value['status'] == 'unavailable' and 'value' not in value
    assert json.loads(tool(artifact_id='sql-not-owned', read_values=True))['status'] == 'not_found'
    assert json.loads(tool(offset=-1))['status'] == 'unavailable'


def test_scalar_pages_read_once_and_never_copy_all_results_into_prompt(captures):
    _, first, sink, _, _ = captures
    artifact_id = capture_sql_execution(sql='SELECT measured_fields', database='arbitrary-source',
        duration_ms=1, columns=['a', 'b', 'c'], rows=[[12, 24, 36]], artifact_sink=first)
    from dbgpt_app.openapi.api_v1.tools import session_evidence as module
    original = module.read_artifact_result
    tool = make_session_evidence({'_report_artifact_sink': sink})
    with patch.object(module, 'read_artifact_result', wraps=original) as reader:
        first_page = json.loads(tool(artifact_id=artifact_id, read_values=True, limit=2))
        assert reader.call_count == 1
    assert [x['value'] for x in first_page['scalars']] == [12, 24]
    assert first_page['scalar_next_offset'] == 2
    last_page = json.loads(tool(artifact_id=artifact_id, read_values=True, offset=2, limit=2))
    assert [x['value'] for x in last_page['scalars']] == [36]
    assert last_page['scalar_next_offset'] is None
    assert '"value"' not in inventory_prompt(sink)


def test_missing_scope_is_not_fabricated_from_sql_and_no_result_rows_are_injected(captures):
    _, first, sink, _, _ = captures
    capture_sql_execution(sql="SELECT id FROM arbitrary_source WHERE happened_at >= '2024-01-01'",
        database='arbitrary-source', duration_ms=1, columns=['id'], rows=[['private-row-a'], ['private-row-b']],
        artifact_sink=first)
    prompt = inventory_prompt(sink)
    assert 'private-row-a' not in prompt and 'private-row-b' not in prompt
    entry = evidence_page(sink, query='arbitrary_source')['artifacts'][0]
    assert entry['recorded_scope'] is None
    assert entry['row_count'] == 2
    assert entry['freshness'] == 'snapshot_at_capture_not_refreshed'


def test_tool_is_available_at_followup_start_without_widening_suite_sql_scope(captures):
    _, _, sink, _, _ = captures
    resource = ToolPack([make_session_evidence({'_report_artifact_sink': sink})]).sub_resources[0]
    assert resource.name == 'session_evidence' and resource.name in BASE_TOOLS
    assert 'artifact_id' in resource.parameters_schema()['properties']
    bound = SuiteBinding(name='test', version='1', allow={'sql_query'}, deny={'bash'})
    assert bound.violation('session_evidence') is None
    assert bound.violation('bash') is not None


def test_unavailable_catalog_does_not_block_analysis():
    class Broken:
        def snapshot(self):
            raise OSError('private/server/location')
    assert inventory_prompt(Broken()) == ''
    assert json.loads(make_session_evidence({})())['status'] == 'unavailable'


def test_production_progress_is_live_and_does_not_inject_duplicate_static_inventory(captures):
    source = Path(__file__).parents[1] / 'agentic_data_api.py'
    tree = ast.parse(source.read_text(encoding='utf-8'))
    fn = next(n for n in tree.body if isinstance(n, ast.AsyncFunctionDef) and n.name == '_react_agent_stream_impl')
    start = next(i for i, n in enumerate(fn.body) if isinstance(n, ast.FunctionDef) and n.name == 'analysis_progress')
    tasks = [{"content": "requested count", "status": "pending"}]
    _, _, sink, artifact_id, _ = captures
    context = {"workflow_prompt": "Selected skill, KB and current task", "artifact_sink": sink,
               "database_name": "selected", "_todo_list": tasks, "react_state": {}, "greeting": False,
               "evidence_page": evidence_page,
               "tool_pack": SimpleNamespace(sub_resources=[SimpleNamespace(name='session_evidence')])}
    code = compile(ast.Module(body=fn.body[start:start + 2], type_ignores=[]), str(source), 'exec')
    exec(code, context)
    provider = context['react_state']['_analysis_progress_provider']
    assert provider()['tasks'][0]['status'] == 'pending'
    assert provider()['tasks'][0]['check_before_answer']
    tasks[0]['status'] = 'completed'
    tasks[0]['evidence_ids'] = [artifact_id]
    assert provider()['tasks'][0]['status'] == 'completed'
    assert provider()['tasks'][0]['evidence_ids'] == [artifact_id]
    assert 'check_before_answer' not in provider()['tasks'][0]
    aggregate_id = capture_sql_execution(
        sql="SELECT SUM(amount) AS amount FROM demo.orders",
        database="selected", duration_ms=1,
        columns=["amount"], rows=[[Decimal("42.50")]], artifact_sink=sink,
    )
    progress = provider()
    assert aggregate_id in {item["artifact_id"] for item in progress["turn_aggregates"]}
    assert aggregate_id not in {item["artifact_id"] for item in progress["recent_evidence"]}
    assert context['workflow_prompt'] == 'Selected skill, KB and current task'
    context.update(react_state={}, tool_pack=SimpleNamespace(sub_resources=[]))
    exec(code, context)
    assert not context['react_state']
    context.update(greeting=True, tool_pack=SimpleNamespace(sub_resources=[SimpleNamespace(name='session_evidence')]))
    exec(code, context)
    assert not context['react_state']
