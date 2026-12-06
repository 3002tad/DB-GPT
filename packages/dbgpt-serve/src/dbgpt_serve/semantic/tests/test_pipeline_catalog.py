"""Regression for catalog replay and scoped cleanup."""

from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from dbgpt_serve.semantic.models import (
    SemDatasourceEntity, SemEntryEntity, SemExampleEntity, SemMetricVersionEntity,
    SemRelationEntity, SemTableEntity,
)
from dbgpt_serve.semantic.pipeline_catalog import CONNECTION, delete_space, import_release


def test_repeat_import_and_scoped_cleanup():
    engine = create_engine("sqlite://")
    SemDatasourceEntity.metadata.create_all(engine)
    release = {
        "release_id": "demo-commerce-analysis@1.2.4",
        "assets": [
            {"id": "asset.sessions", "view": "funnelmetry_demo.sessions",
             "grain": ["session_id"], "fields": ["session_id"]},
            {"id": "asset.events", "view": "funnelmetry_demo.events",
             "grain": ["event_id"], "fields": ["event_id", "session_id"]},
        ],
        "measures": [{"id": "measure.sessions", "asset": "sessions",
                      "unit": "sessions", "expression": "count(*)"}],
        "relationships": [{"from": "sessions", "to": "events",
                           "cardinality": "one-to-many", "keys": ["session_id"]}],
        "quality": {"not_established": "live coverage"},
        "time_zone": "UTC",
        "unsupported_claims": ["paid revenue"],
    }
    examples = [{"id": "Q01", "question": "Count sessions",
                 "sql": "select count(*) from funnelmetry_demo.sessions"}]
    physical = {asset["view"]: dict.fromkeys(asset["fields"], "text") for asset in release["assets"]}
    with Session(engine) as session:
        source = SemDatasourceEntity(conn_id=CONNECTION)
        other = SemDatasourceEntity(conn_id="other_connection")
        session.add_all([source, other])
        session.flush()
        session.add(SemTableEntity(ds_id=other.id, table_name="private_other_table"))
        session.add(SemTableEntity(ds_id=source.id, table_name="current_products"))
        for _ in range(2):
            result = import_release(session, source.id, release, "digest", examples, physical)
            session.commit()
            assert result["assets"] == 2
        assert session.query(SemTableEntity).filter_by(ds_id=source.id).count() == 3
        session_view = session.query(SemTableEntity).filter_by(
            ds_id=source.id, table_name="funnelmetry_demo.sessions"
        ).one()
        assert "Phiên truy cập demo" in session_view.table_comment
        assert session.query(SemEntryEntity).filter_by(target_id=session_view.id).one().entry_name == "asset.sessions"
        reference_view = session.query(SemTableEntity).filter_by(
            ds_id=source.id, table_name="current_products"
        ).one()
        assert reference_view.table_type == "view"
        assert reference_view.table_comment
        assert session.query(SemEntryEntity).filter_by(ds_id=source.id).count() == 2
        assert session.query(SemRelationEntity).filter_by(ds_id=source.id).count() == 1
        assert session.query(SemExampleEntity).filter_by(ds_id=source.id).count() == 1
        assert session.query(SemMetricVersionEntity).one().version == 1
        source_id, other_id = source.id, other.id
        delete_space(session, source_id)
        session.commit()
        assert session.get(SemDatasourceEntity, source_id) is None
        assert session.query(SemMetricVersionEntity).count() == 0
        assert session.query(SemTableEntity).one().ds_id == other_id
    engine.dispose()
