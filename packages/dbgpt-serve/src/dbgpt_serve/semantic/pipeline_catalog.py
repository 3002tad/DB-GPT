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

# Display descriptions only. The release and its bindings remain unchanged.
DEMO_VIEW_DESCRIPTIONS = {
    "sessions": "Phiên truy cập demo, một dòng mỗi phiên trong từng bộ dữ liệu. Có thời gian bắt đầu, thiết bị và nguồn UTM thô.",
    "browser_events": "Sự kiện trình duyệt demo, một dòng mỗi sự kiện trong từng bộ dữ liệu. Dùng để phân tích xem sản phẩm, tìm kiếm và bắt đầu checkout.",
    "behavior_events_all": "Sự kiện trình duyệt demo và sự kiện quan sát, có nhãn nguồn riêng. Số dòng quan sát chưa chứng minh dữ liệu liên tục hoặc ID phiên khớp nhau.",
    "catalog_products": "Danh mục sản phẩm dùng trong bộ demo. Tên sản phẩm lấy từ ảnh chụp danh mục, không phản ánh tên ở từng thời điểm lịch sử.",
    "catalog_categories": "Danh mục ngành hàng trong từng bộ dữ liệu demo.",
    "category_history": "Lịch sử phân loại sản phẩm trong dữ liệu demo. Dùng khoảng hiệu lực để xác định ngành hàng tại thời điểm xảy ra sự kiện.",
    "cart_links": "Liên kết phiên với giỏ trong bộ demo. Một dòng là một bản ghi liên kết; cần khử trùng khi đếm phiên hoặc giỏ.",
    "cart_changes": "Thay đổi theo dòng giỏ demo. ADD gồm cả thêm dòng mới và tăng số lượng dòng có sẵn.",
    "orders": "Bản ghi đơn hàng demo và trạng thái reference ON/OFF. ON thể hiện đơn đang được ghi nhận, chưa chứng minh khách đã thanh toán.",
    "order_lines": "Dòng hàng trong đơn demo, gồm số lượng, giá trị theo đơn vị tiền nhỏ nhất và quy tắc giá ghi nhận trên dòng.",
    "payments": "Thao tác thanh toán và hoàn tiền trong bộ demo, theo mã tiền tệ. Đây là dữ liệu mô phỏng.",
    "fulfillments": "Các lần chuyển trạng thái xử lý và giao hàng trong bộ demo. Một đơn có thể có nhiều lần chuyển trạng thái.",
    "customer_evidence": "Bằng chứng liên kết khách với đơn trong từng bộ demo. Khóa khách không được dùng để nối xuyên bộ dữ liệu.",
    "stock_positions": "Vị trí tồn kho demo theo thời gian, địa điểm và kênh. Tồn vật lý trừ lượng giữ chỗ chưa xác định số lượng bán được.",
    "dataset_coverage": "Kết quả kiểm tra phạm vi thời gian và số dòng của bộ demo lịch sử.",
    "gap_dataset_coverage": "Kết quả kiểm tra phạm vi thời gian và số dòng của bộ demo bù khoảng trống.",
    "gap_overlap_status": "Số sự kiện trình duyệt quan sát rơi vào cửa sổ demo bù theo UTC. Số này chưa chứng minh nguồn quan sát phủ kín khoảng thời gian.",
}

REFERENCE_VIEW_DESCRIPTIONS = {
    "catalog_quality": "Trạng thái chất lượng, kỳ bao phủ và thời hạn xác minh của danh mục Medusa reference.",
    "current_categories": "Các ngành hàng Medusa reference hiện hành trong snapshot CDC được cấp quyền đọc.",
    "current_product_summary": "Số sản phẩm hiện hành theo nguồn, kèm trạng thái chất lượng và thời hạn hiệu lực. Truy vấn bị chặn khi chất lượng chưa đạt.",
    "current_variants": "Biến thể hiện hành theo sản phẩm, gồm SKU và cấu hình tồn kho hoặc cho phép đặt trước.",
    "current_product_categories": "Quan hệ hiện hành giữa sản phẩm và ngành hàng của Medusa reference.",
    "reference_offer_metadata": "Định nghĩa đã công bố cho giá và tồn kho hiện hành của Medusa reference, kèm phiên bản và binding CDC đang hoạt động.",
    "current_products": "Sản phẩm hiện hành của Medusa reference từ snapshot CDC. Dùng để xem catalog hiện tại.",
}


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
    for table in session.query(SemTableEntity).filter_by(ds_id=ds_id, status="active"):
        description = REFERENCE_VIEW_DESCRIPTIONS.get(table.table_name)
        if description:
            table.table_comment = description
            table.table_type = "view"
    for asset in release["assets"]:
        name = asset["view"]
        short_name = name.split(".", 1)[1]
        grain = f"Đơn vị dữ liệu: {', '.join(asset['grain'])}."
        description = DEMO_VIEW_DESCRIPTIONS.get(short_name, grain)
        table = _upsert(session, SemTableEntity, {"ds_id": ds_id, "table_name": name},
                        table_type="view", status="active", is_whitelisted=True,
                        table_comment=description, last_sync_at=now)
        session.flush()
        tables[short_name] = (table, asset)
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
                entry_comment=f"{description} {grain}" if description != grain else grain,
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
                entry_comment=REFERENCE_VIEW_DESCRIPTIONS["reference_offer_metadata"],
                entry_definition=_json(offer),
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
