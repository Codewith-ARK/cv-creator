import os
import unittest
from unittest.mock import patch
from types import SimpleNamespace
from sqlalchemy import create_engine, select, inspect
from sqlalchemy.orm import sessionmaker
from sqlalchemy.dialects import postgresql, sqlite
from fastapi.testclient import TestClient
from test_api import app
from app.models import Base, User, ItemPayload
from app.auth import provision_external_account
from app.db_config import build_engine

class V09Tests(unittest.TestCase):
    def test_account_provisioning_idempotent_no_email_merge(self):
        # Fresh in-memory schema exercises the account logic; not a live Postgres integration test.
        e = create_engine('sqlite:///:memory:')
        Base.metadata.create_all(e)
        sessions = sessionmaker(e)
        with sessions() as db:
            db.add(User(email='legacy@example.com', password='legacy-hash'))
            db.commit()
        with patch('app.auth.Session', sessions):
            a = provision_external_account('https://issuer.example', 'user_a')
            self.assertEqual(a, provision_external_account('https://issuer.example', 'user_a'))
            b = provision_external_account('https://issuer.example', 'user_b')
            c = provision_external_account('https://other.example', 'user_a')
            self.assertEqual(len({a,b,c}),3)
        with sessions() as db:
            self.assertEqual(len(db.scalars(select(User)).all()),4)
            self.assertIsNone(db.get(User,a).email)
            self.assertIsNone(db.get(User,a).password)
        e.dispose()

    def test_readiness_and_no_schema_writes(self):
        e = create_engine('sqlite:///:memory:')
        # StaticPool would be required for cross-thread SQLite metadata; use a file instead.
        import tempfile
        from pathlib import Path
        with tempfile.TemporaryDirectory() as d:
            other = build_engine('sqlite:///'+str(Path(d)/'empty.db'))
            with patch('app.readiness.engine',other):
                with TestClient(app) as c:
                    r=c.get('/ready'); self.assertEqual(r.status_code,503)
                    self.assertEqual(r.json()['reason'],'schema_pending')
                    self.assertEqual(c.get('/health').status_code,200)
                    self.assertEqual(inspect(other).get_table_names(),[])
            other.dispose()
        e.dispose()
        with TestClient(app) as c:
            self.assertEqual(c.get('/ready').json(),{'status':'ready'})

    def test_jsonb_compatibility(self):
        p=ItemPayload(); pg=postgresql.dialect(); sq=sqlite.dialect()
        self.assertIsInstance(p.load_dialect_impl(pg), postgresql.JSONB)
        raw='{"title":"Example","block_ids":[1,2]}'
        value=p.process_bind_param(raw,pg)
        self.assertEqual(value['block_ids'],[1,2])
        import json
        self.assertEqual(json.loads(p.process_result_value(value,pg)),json.loads(raw))
        self.assertEqual(p.process_bind_param(raw,sq),raw)

    def test_deployed_sqlite_rejected(self):
        with patch.dict(os.environ,{'VERCEL':'1'}):
            with self.assertRaisesRegex(RuntimeError,'PostgreSQL'): build_engine('sqlite:///:memory:')

    def test_database_error_sanitized(self):
        from sqlalchemy.exc import OperationalError
        with patch('app.main.Session',side_effect=OperationalError('private statement',{'secret':'private'},Exception('secret'))):
            with TestClient(app) as c:
                r=c.post('/auth/register',json={'email':'error@example.com','password':'password123'})
                self.assertEqual(r.status_code,503)
                self.assertNotIn('private',r.text)
                self.assertEqual(r.headers['cache-control'],'no-store')
