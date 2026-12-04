from types import SimpleNamespace
from unittest import IsolatedAsyncioTestCase
from unittest.mock import AsyncMock, MagicMock, patch

from sqlalchemy import text

from dbgpt.model.cluster.storage import ModelProviderConfigItem, ModelProviderConfigStorage
from dbgpt.model.proxy.llms.chatgpt import OpenAICompatibleDeployModelParameters
from dbgpt.storage.metadata import DatabaseManager
from dbgpt.storage.metadata.db_storage import SQLAlchemyStorage
from dbgpt.util.serialization.json_serialization import JsonSerializer
from dbgpt_serve.model.api.endpoints import (
    connect_provider,
    create_custom_provider,
    disable_provider_model,
    enable_provider_model,
    model_providers,
)
from dbgpt_serve.model.api.schemas import (
    ProviderConfigRequest,
    ProviderCustomRequest,
    ProviderModelRequest,
)
from dbgpt_serve.model.models.model_adapter import ModelProviderConfigAdapter
from dbgpt_serve.model.models.models import (
    ModelProviderConfigEntity,
    ensure_provider_catalog_schema,
)


class CustomProviderModelsTest(IsolatedAsyncioTestCase):
    async def test_legacy_model_stays_listed_after_disable_and_reload(self):
        db = DatabaseManager()
        db.init_db("sqlite:///:memory:")
        self.addCleanup(db.engine.dispose)
        ModelProviderConfigEntity.__table__.create(db.engine)
        with db.engine.begin() as conn:
            conn.execute(text(
                "ALTER TABLE dbgpt_serve_model_provider_config DROP COLUMN catalog_models"
            ))
            conn.execute(text(
                "INSERT INTO dbgpt_serve_model_provider_config "
                "(provider, label, api_key, api_base, enabled_models) "
                "VALUES ('custom/fixture', 'Fixture', 'test-key', "
                "'https://models.example/v1', '[\"existing\"]')"
            ))
        ensure_provider_catalog_schema(db.engine)
        ensure_provider_catalog_schema(db.engine)

        def new_storage():
            return ModelProviderConfigStorage(SQLAlchemyStorage(
                db, ModelProviderConfigEntity, ModelProviderConfigAdapter(), JsonSerializer()
            ))

        manager = SimpleNamespace(
            model_shutdown=AsyncMock(),
            model_startup=AsyncMock(),
            supported_models=AsyncMock(return_value=[]),
        )
        request = ProviderModelRequest(provider="custom/fixture", model="existing")
        self.assertTrue((await disable_provider_model(request, new_storage(), manager)).success)
        restored = new_storage()
        self.assertEqual(restored.get(request.provider).enabled_models, [])
        listing = await model_providers("llm", manager, restored)
        self.assertEqual(
            [(m["model"], m["enabled"]) for m in listing.data[0]["models"]],
            [("existing", False)],
        )
        self.assertTrue((await enable_provider_model(request, restored, manager)).success)
        self.assertEqual(new_storage().get(request.provider).enabled_models, ["existing"])
        manager.model_shutdown.assert_awaited_once()
        manager.model_startup.assert_awaited_once()

    async def test_reconnect_uses_saved_custom_inventory_and_endpoint(self):
        storage = MagicMock()
        storage.get.return_value = ModelProviderConfigItem(
            provider="custom/funnelmetry-qwen",
            api_key="old-key",
            api_base="https://models.example/v1",
            enabled_models=["old", "new"],
        )
        manager = MagicMock()
        manager.model_startup = AsyncMock()
        probe = AsyncMock(return_value=(True, ""))
        with patch("dbgpt.model.utils.provider_test.test_provider_connection", probe):
            result = await connect_provider(
                ProviderConfigRequest(
                    provider="custom/funnelmetry-qwen", api_key="new-key"
                ),
                storage,
                manager,
            )
        self.assertTrue(result.success)
        probe.assert_awaited_once_with("proxy/openai", "new-key", "https://models.example/v1")
        self.assertEqual(
            [call.args[0].model for call in manager.model_startup.await_args_list],
            ["old", "new"],
        )
        self.assertEqual(storage.save_or_update.call_args.args[0].enabled_models, ["old", "new"])

    async def run_submission(self, submitted, saved, running, broken=()):
        request = ProviderCustomRequest(
            label="Funnelmetry Qwen",
            api_base="https://models.example/v1",
            api_key="test-key",
            models=submitted,
        )
        storage = MagicMock()
        storage.get.return_value = ModelProviderConfigItem(
            provider="custom/funnelmetry-qwen",
            api_key=request.api_key,
            api_base=request.api_base,
            enabled_models=saved,
        )
        storage.list_all.return_value = [storage.get.return_value]
        manager = MagicMock()

        async def startup(worker):
            if worker.model in broken:
                raise ValueError("Worker startup failed")
            if worker.model in running:
                raise ValueError("worker instances is exist")

        async def instances(worker_type, name, healthy_only):
            params = OpenAICompatibleDeployModelParameters(
                name=name,
                provider="proxy/openai",
                api_key=request.api_key,
                api_base=request.api_base,
            )
            return [SimpleNamespace(stopped=False, model_params=params)]

        manager.model_startup = AsyncMock(side_effect=startup)
        manager.get_model_instances = AsyncMock(side_effect=instances)
        manager.model_shutdown = AsyncMock()
        with patch(
            "dbgpt.model.utils.provider_test.test_provider_connection",
            AsyncMock(return_value=(True, "")),
        ):
            result = await create_custom_provider(request, storage, manager)
        manager.model_shutdown.assert_not_awaited()
        return result, storage.save_or_update.call_args.args[0].enabled_models

    async def test_single_model_append_keeps_previous_model(self):
        result, saved = await self.run_submission(["new"], ["old"], {"old"})
        self.assertTrue(result.success)
        self.assertEqual(saved, ["old", "new"])

    async def test_bulk_append_restores_already_running_models_and_deduplicates(self):
        result, saved = await self.run_submission(
            ["one", "two", "two", "three"], [], {"one", "two"}
        )
        self.assertTrue(result.success)
        self.assertEqual(saved, ["one", "two", "three"])

    async def test_partial_failure_preserves_existing_models_and_reports_failure(self):
        result, saved = await self.run_submission(
            ["new", "broken"], ["old"], {"old"}, {"broken"}
        )
        self.assertFalse(result.success)
        self.assertEqual(saved, ["old", "new"])
