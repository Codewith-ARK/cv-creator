import importlib.util
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from sqlalchemy import text

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('db_config', ROOT/'payload/backend/app/db_config.py')
db = importlib.util.module_from_spec(spec); spec.loader.exec_module(db)
spec = importlib.util.spec_from_file_location('apply_overlay', ROOT/'apply.py')
overlay = importlib.util.module_from_spec(spec); spec.loader.exec_module(overlay)

class Foundation(unittest.TestCase):
    def test_sqlite_fk_and_no_tables_created(self):
        with tempfile.TemporaryDirectory() as tmp:
            engine = db.build_engine('sqlite:///'+str(Path(tmp)/'test.db'))
            with engine.connect() as conn:
                self.assertEqual(conn.execute(text('PRAGMA foreign_keys')).scalar(),1)
                self.assertEqual(conn.execute(text("SELECT count(*) FROM sqlite_master WHERE type='table'")).scalar(),0)
            engine.dispose()
    def test_reject_wrong_database(self):
        with self.assertRaises(ValueError): db.build_engine('mysql://localhost/x')
    def test_require_neon_tls_before_driver_load(self):
        with self.assertRaisesRegex(ValueError,'TLS'): db.build_engine('postgresql://u:p@ep-test.neon.tech/db')
    def test_legacy_not_production(self):
        engine=db.build_engine('sqlite://')
        with patch.dict(os.environ, {'CAPSULE_AUTH_MODE':'legacy','CAPSULE_ENV':'production'}):
            with self.assertRaises(RuntimeError): db.auth_mode(engine)
        engine.dispose()
    def test_legacy_not_postgres(self):
        from types import SimpleNamespace
        with patch.dict(os.environ, {'CAPSULE_AUTH_MODE':'legacy'}):
            with self.assertRaises(RuntimeError): db.auth_mode(SimpleNamespace(dialect=SimpleNamespace(name='postgresql')))
    def test_overlay_replacement_guards(self):
        self.assertEqual(overlay.replace_once('abc','b','x','fixture'),'axc')
        for text in ('ac','abbc'):
            with self.assertRaises(ValueError): overlay.replace_once(text,'b','x','fixture')

if __name__=='__main__': unittest.main()
