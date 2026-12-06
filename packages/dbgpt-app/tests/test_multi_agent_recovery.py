"""Regressions from the multi-agent application run on 2026-12-06."""

import unittest
from contextlib import contextmanager
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

from sqlalchemy.exc import DBAPIError

from dbgpt.agent.core.plan.plan_action import PlanAction
from dbgpt_ext.datasource.rdbms.conn_postgresql import PostgreSQLConnector
from dbgpt_serve.agent.db.gpts_plans_db import GptsPlansDao


class PlanStorageTests(unittest.IsolatedAsyncioTestCase):
    async def test_long_unicode_task_keeps_full_execution_content(self):
        for size in (254, 255, 256, 1200):
            content = "ữ" * size
            memory = MagicMock()
            item = SimpleNamespace(serial_number=1, agent="DataScientist",
                                   content=content, rely="")
            action = PlanAction()
            with patch.object(PlanAction, "_input_convert", return_value=[item]):
                result = await action.run(
                    "[]", context=SimpleNamespace(conv_id="test", max_retry_round=3),
                    plans_memory=memory,
                )
            self.assertTrue(result.is_exe_success)
            plan = memory.batch_save.call_args.args[0][0]
            self.assertEqual(plan.sub_task_content, content)
            self.assertEqual(len(plan.sub_task_title), min(size, 255))

    def test_failed_batch_rolls_back_and_closes(self):
        session = MagicMock()
        session.bulk_insert_mappings.side_effect = RuntimeError("storage failed")
        dao = GptsPlansDao.__new__(GptsPlansDao)
        with patch.object(dao, "get_raw_session", return_value=session):
            with self.assertRaises(RuntimeError):
                dao.batch_save([])
        session.rollback.assert_called_once()
        session.close.assert_called_once()
        session.commit.assert_not_called()


class PostgreSQLSchemaRecoveryTests(unittest.TestCase):
    def test_legacy_factory_enables_ping_and_respects_explicit_override(self):
        for settings, expected in ((None, True), ({"pool_pre_ping": False}, False)):
            with patch.object(PostgreSQLConnector, "from_uri") as create:
                PostgreSQLConnector.from_uri_db(
                    "localhost", 5432, "user", "password", "db", engine_args=settings
                )
            self.assertEqual(create.call_args.args[1]["pool_pre_ping"], expected)

    def test_schema_read_retries_only_a_confirmed_disconnect_once(self):
        for invalidated, failures, expected_attempts in (
            (True, 1, 2), (True, 2, 2), (False, 1, 1),
        ):
            with self.subTest(invalidated=invalidated, failures=failures):
                connector = PostgreSQLConnector.__new__(PostgreSQLConnector)
                connector._is_closed = True
                attempts = []
                closed = []

                @contextmanager
                def scope(commit=True):
                    self.assertFalse(commit)
                    attempts.append(1)
                    session = MagicMock()
                    if len(attempts) <= failures:
                        session.execute.side_effect = DBAPIError(
                            None, None, RuntimeError("disconnect"),
                            connection_invalidated=invalidated,
                        )
                    else:
                        session.execute.return_value.fetchall.return_value = [
                            ("sessions", "dataset_id, session_id")
                        ]
                    try:
                        yield session
                    finally:
                        closed.append(1)

                with patch.object(connector, "session_scope", side_effect=scope):
                    if invalidated and failures == 1:
                        self.assertEqual(connector.table_simple_info(), [
                            ("sessions", "dataset_id, session_id")
                        ])
                    else:
                        with self.assertRaises(DBAPIError):
                            connector.table_simple_info()
                self.assertEqual(len(attempts), expected_attempts)
                self.assertEqual(len(closed), expected_attempts)


if __name__ == "__main__":
    unittest.main()
