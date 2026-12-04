"""Deleted example connectors must not reappear in an integrated deployment."""

from dbgpt_app.default_datasources import default_file_datasources


def test_integrated_deployment_does_not_register_examples(monkeypatch):
    monkeypatch.setenv("DBGPT_PIPELINE_IDENTITY_URL", "http://pipeline/identity")
    assert default_file_datasources("/app", "/app/pilot") == []


def test_standalone_keeps_upstream_examples(monkeypatch):
    monkeypatch.delenv("DBGPT_PIPELINE_IDENTITY_URL", raising=False)
    names = {name for name, _, _ in default_file_datasources("/app", "/app/pilot")}
    assert {"Olist_Ecommerce", "Walmart_Sales"} <= names
