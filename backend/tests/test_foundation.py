import os
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from sqlalchemy import inspect, text
from test_api import app
from app.db_config import build_engine, auth_mode
from fastapi.testclient import TestClient

class FoundationTests(unittest.TestCase):
    def test_sqlite_engine_without_schema(self):
        with tempfile.TemporaryDirectory() as tmp:
            engine=build_engine('sqlite:///'+str(Path(tmp)/'test.db'))
            with engine.connect() as conn:
                self.assertEqual(conn.execute(text('PRAGMA foreign_keys')).scalar_one(),1)
                self.assertEqual(inspect(engine).get_table_names(),[])
            engine.dispose()

    def test_postgres_migration_blocked(self):
        from app import migrate
        with patch.object(migrate,'engine',SimpleNamespace(dialect=SimpleNamespace(name='postgresql'))):
            with self.assertRaisesRegex(RuntimeError,'blocked'): migrate.migrate()

    def test_configuration_guards(self):
        with self.assertRaises(ValueError): build_engine('mysql://localhost/x')
        with self.assertRaisesRegex(ValueError,'TLS'): build_engine('postgresql://u:p@ep-test.neon.tech/db')
        with patch.dict(os.environ,{'CAPSULE_AUTH_MODE':'legacy','CAPSULE_ENV':'production'}):
            with self.assertRaises(RuntimeError): auth_mode(SimpleNamespace(dialect=SimpleNamespace(name='sqlite')))
        with patch.dict(os.environ,{'CAPSULE_AUTH_MODE':'legacy','CAPSULE_ENV':'development'}):
            with self.assertRaises(RuntimeError): auth_mode(SimpleNamespace(dialect=SimpleNamespace(name='postgresql')))

    def test_startup_without_db_access(self):
        with patch('app.models.engine.connect',side_effect=AssertionError('unexpected DB connection')):
            with TestClient(app) as c: self.assertEqual(c.get('/health').json(),{'status':'ok'})
