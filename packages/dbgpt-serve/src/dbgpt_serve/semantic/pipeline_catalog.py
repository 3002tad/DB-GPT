"""Import the governed Funnelmetry demo release into structured metadata."""

import json
from datetime import datetime

from .models import (
    SemColumnEntity, SemDatasourceEntity, SemEntryEntity, SemExampleEntity,
    SemMetricEntity, SemMetricVersionEntity, SemPublishLogEntity,
    SemRelationEntity, SemRuleEntity, SemTableEntity,
)

CONNECTION = "funnelmetry_handoff"
PROVENANCE = "funnelmetry_catalog"


def _json(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True)


def _decoded(value):
    return json.loads(value) if isinstance(value, str) else value


def _upsert(session, model, identity, **values):
    row = session.query(model).filter_by(**identity).one_or_none()
    if row is None:
        row = model(**identity)
        session.add(row)
    for key, value in values.items():
        setattr(row, key, value)
    return row


def read_release(connector):
    # Fixed read-only statements. The request does not supply a connection or SQL.
    frame = connector.run_to_df(
        "SELECT r.release_id, r.definition, r.sha256, e.examples "
        "FROM funnelmetry_demo.semantic_release AS r "
        "JOIN funnelmetry_demo.semantic_examples AS e USING (release_id) "
        "WHERE r.status = 'ACTIVE_DEMO'"
    )
    if len(frame) != 1:
        raise ValueError("Expected exactly one active demo catalog release")
    release_id, raw, digest, raw_examples = next(frame.itertuples(index=False, name=None))
    release, examples = _decoded(raw), _decoded(raw_examples)
    if release["release_id"] != release_id or len(examples) != release["golden_questions"]:
        raise ValueError("Catalog and SQL examples are out of sync")
    columns = connector.run_to_df(
        "SELECT table_name, column_name, data_type FROM information_schema.columns "
        "WHERE table_schema = 'funnelmetry_demo'"
    )
    physical = {}
    for table, column, kind in columns.itertuples(index=False, name=None):
        physical.setdefault(f"funnelmetry_demo.{table}", {})[column] = kind
    for asset in release["assets"]:
        if set(asset["fields"]) - physical.get(asset["view"], {}).keys():
            raise ValueError(f"Catalog binding unavailable: {asset['view']}")
    offer = connector.run_to_df(
        "SELECT asset_id, asset_version, contract_id, definition, source_id, "
        "binding_state, catalog_epoch_id::text, stage2_epoch_id::text "
        "FROM funnelmetry_ai.reference_offer_metadata WHERE binding_state = 'ACTIVE'"
    )
    if len(offer) != 1:
        raise ValueError("Expected exactly one active reference offer binding")
    return release, digest, examples, physical, offer.to_dict(orient="records")[0]


def import_release(session, ds_id, release, digest, examples, physical, offer=None):
    space = session.query(SemDatasourceEntity).filter_by(id=ds_id).with_for_update().one()
    if space.conn_id != CONNECTION:
        raise ValueError("The release belongs to the Funnelmetry datasource")
    now = datetime.utcnow()
    source = {"release_id": release["release_id"], "sha256": digest}
    tables = {}
    for asset in release["assets"]:
        name = asset["view"]
        table = _upsert(session, SemTableEntity, {"ds_id": ds_id, "table_name": name},
                        table_type="view", status="active", is_whitelisted=True,
                        table_comment=asset["id"], last_sync_at=now)
        session.flush()
        tables[name.split(".", 1)[1]] = (table, asset)
        for field in asset["fields"]:
            enum = asset.get("enums", {}).get(field)
            _upsert(session, SemColumnEntity,
                    {"ds_id": ds_id, "table_id": table.id, "column_name": field},
                    column_type=physical[name][field], is_enum=enum is not None,
                    enum_values=_json(enum) if enum is not None else None,
                    status="active", last_sync_at=now)
        _upsert(session, SemEntryEntity,
                {"ds_id": ds_id, "entry_type": "table", "target_id": table.id,
                 "entry_name": asset["id"], "provenance": PROVENANCE},
                entry_comment=f"Grain: {', '.join(asset['grain'])}",
                entry_definition=_json({**source, **asset, "scope": release.get("scope"),
                                        "datasets": release.get("datasets"),
                                        "observed_from": release.get("observed_from"),
                                        "quality": release["quality"],
                                        "analysis_guidance": release.get("analysis_guidance")}),
                status="published",
                publish_version=1, last_publish_at=now)

    for measure in release["measures"]:
        _, asset = tables[measure["asset"]]
        definition = _json({**source, **measure, "binding": asset,
                            "quality": release["quality"], "time_zone": release["time_zone"],
                            "unsupported_claims": release["unsupported_claims"]})
        metric = _upsert(session, SemMetricEntity,
                         {"ds_id": ds_id, "metric_name": measure["id"], "provenance": PROVENANCE},
                         metric_comment=measure["unit"], formula=measure["expression"],
                         metric_definition=definition, status="published")
        session.flush()
        previous = session.query(SemMetricVersionEntity).filter_by(
            metric_id=metric.id, version=metric.publish_version
        ).one_or_none()
        if previous is None or previous.metric_definition != definition:
            version = (metric.publish_version or 0) + 1
            session.add(SemMetricVersionEntity(
                metric_id=metric.id, version=version, metric_definition=definition,
                formula=measure["expression"], published_at=now, published_by=PROVENANCE,
                change_note=release["release_id"],
            ))
            metric.publish_version = metric.version = version
            metric.last_publish_at = now

    for relation in release["relationships"]:
        left = tables[relation["from"]][0]
        right = tables[relation["to"]][0]
        _upsert(session, SemRelationEntity,
                {"ds_id": ds_id, "left_table_id": left.id, "right_table_id": right.id,
                 "provenance": PROVENANCE},
                relation_type=relation["cardinality"],
                join_condition=_json({**source, **relation}), status="active")

    for example in examples:
        _upsert(session, SemExampleEntity,
                {"ds_id": ds_id, "example_name": f"{release['release_id']} / {example['id']}",
                 "source": PROVENANCE},
                question=example["question"], sql_text=example["sql"], status="published",
                publish_version=1, last_publish_at=now)
    if offer is not None:
        table = session.query(SemTableEntity).filter_by(
            ds_id=ds_id, table_name="reference_offer_metadata", status="active"
        ).one_or_none()
        if table is None:
            raise ValueError("Sync the reference offer datasource metadata first")
        _upsert(session, SemEntryEntity,
                {"ds_id": ds_id, "entry_type": "table", "target_id": table.id,
                 "entry_name": f"{offer['asset_id']}@{offer['asset_version']}",
                 "provenance": PROVENANCE},
                entry_comment=offer["contract_id"], entry_definition=_json(offer),
                status="published", publish_version=1, last_publish_at=now)
    session.flush()
    space.table_count = session.query(SemTableEntity).filter_by(ds_id=ds_id, status="active").count()
    space.last_sync_at = now
    return {**source, "assets": len(tables), "measures": len(release["measures"]),
            "relations": len(release["relationships"]), "examples": len(examples)}


def delete_space(session, ds_id):
    metric_ids = session.query(SemMetricEntity.id).filter_by(ds_id=ds_id)
    session.query(SemMetricVersionEntity).filter(
        SemMetricVersionEntity.metric_id.in_(metric_ids)
    ).delete(synchronize_session=False)
    for model in (SemPublishLogEntity, SemRuleEntity, SemExampleEntity, SemRelationEntity,
                  SemMetricEntity, SemEntryEntity, SemColumnEntity, SemTableEntity):
        session.query(model).filter_by(ds_id=ds_id).delete(synchronize_session=False)
    session.query(SemDatasourceEntity).filter_by(id=ds_id).delete(synchronize_session=False)
