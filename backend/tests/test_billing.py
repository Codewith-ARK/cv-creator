import time
import unittest
from types import SimpleNamespace
from unittest.mock import patch
import jwt
from cryptography.hazmat.primitives.asymmetric import ed25519
from fastapi.testclient import TestClient
from sqlalchemy import event, inspect
from test_api import app
from app.models import engine
from app.modules.billing.plans import Feature


class BillingTests(unittest.TestCase):
    def test_catalog_and_free_entitlements(self):
        with TestClient(app) as c:
            tables = set(inspect(engine).get_table_names())
            r = c.get('/api/v1/billing/plans')
            self.assertEqual(r.status_code, 200)
            catalog = r.json()
            self.assertFalse(catalog['restrictions_enabled'])
            self.assertEqual(catalog['plans'][0]['prices'][0]['amount_minor'], 0)
            self.assertEqual(catalog['plans'][1]['status'], 'planned')
            self.assertEqual(catalog['plans'][1]['prices'], [])
            self.assertTrue(all(not p['checkout_enabled'] for p in catalog['plans']))
            self.assertEqual(c.get('/api/v1/billing/me').status_code, 401)
            self.assertEqual(c.get('/api/v1/billing/me', headers={'Authorization': 'Bearer invalid'}).status_code, 401)
            r = c.post('/auth/register', json={'email': 'billing@example.com', 'password': 'password123'})
            self.assertEqual(r.status_code, 201)
            headers = {'Authorization': 'Bearer ' + r.json()['access_token']}
            # Caller cannot select their own plan, even with forged query parameters.
            r = c.get('/api/v1/billing/me?plan_id=pro', headers=headers)
            self.assertEqual(r.status_code, 200)
            self.assertEqual(r.json()['plan_id'], 'free')
            self.assertEqual(set(r.json()['permitted_if_implemented']), {f.value for f in Feature})
            self.assertEqual(r.headers['cache-control'], 'no-store')
            self.assertEqual(c.post('/api/v1/billing/me', headers=headers, json={'plan_id': 'pro'}).status_code, 405)
            self.assertEqual(tables, set(inspect(engine).get_table_names()))

    def test_neon_signature_and_claims(self):
        key = ed25519.Ed25519PrivateKey.generate()
        other = ed25519.Ed25519PrivateKey.generate()
        issuer = 'https://auth.example.neon.tech'
        base = issuer + '/neondb/auth'
        now = int(time.time())
        claims = {'iss': issuer, 'aud': issuer, 'sub': '8c5db8d9-53da-4c5d-8301-53f4084f440a',
                  'iat': now, 'exp': now+60, 'role': 'authenticated', 'banned': False}
        def signed(overrides=None, signing_key=key, header=None):
            return jwt.encode({**claims, **(overrides or {})}, signing_key, algorithm='EdDSA', headers={'kid':'test-key', **(header or {})})
        def headers(token): return {'Authorization': 'Bearer '+token}
        env = {'CAPSULE_AUTH_MODE':'neon', 'NEON_AUTH_BASE_URL':base, 'NEON_AUTH_JWKS_URL':base+'/.well-known/jwks.json'}
        with patch.dict('os.environ', env), patch('app.neon_session.jwks_client') as jwks:
            jwks.return_value.get_signing_key_from_jwt.return_value = SimpleNamespace(key=key.public_key(), algorithm_name='EdDSA')
            with TestClient(app) as c:
                # Valid signature but local SQLite is intentionally not a Neon workspace.
                self.assertEqual(c.get('/auth/neon/session', headers=headers(signed())).status_code,503)
                self.assertEqual(c.get('/api/v1/billing/me', headers=headers(signed())).status_code,503)
                with patch('app.auth.engine', SimpleNamespace(dialect=SimpleNamespace(name='postgresql'))), patch('app.auth.provision_external_account', return_value=123) as provision:
                    self.assertEqual(c.get('/auth/neon/session',headers=headers(signed())).json(), {'authenticated': True, 'workspace_ready': True})
                    self.assertEqual(c.get('/api/v1/billing/me',headers=headers(signed())).json()['plan_id'],'free')
                    provision.assert_called_with(base,claims['sub'])
                for token in (signed({'exp':now-60}), signed({'nbf':now+60}), signed({'aud':'https://wrong.example'}), signed({'iss':base}), signed({'role':'anonymous'}), signed({'role':None}), signed({'banned':True}), signed({'sub':''}), signed(signing_key=other), signed(header={'typ':'at+jwt'}), 'bad'):
                    self.assertEqual(c.get('/auth/neon/session',headers=headers(token)).status_code,401)
                self.assertEqual(c.post('/auth/register',json={'email':'no@example.com','password':'password123'}).status_code,503)
                jwks.return_value.get_signing_key_from_jwt.side_effect = jwt.PyJWKClientConnectionError('simulated outage')
                self.assertEqual(c.get('/auth/neon/session',headers=headers(signed())).status_code,503)

    def test_batch_list_queries(self):
        with TestClient(app) as c:
            r=c.post('/auth/register',json={'email':'batch@example.com','password':'password123'})
            headers={'Authorization':'Bearer '+r.json()['access_token']}
            for i in range(15):
                r=c.post('/api/v1/career/experiences',json={'job_title':f'Role {i}','company_name':'Example','start_date':'2024-01','is_current':True},headers=headers)
                self.assertEqual(r.status_code,201,r.text)
            statements=[]
            def count(conn,cursor,statement,params,ctx,many):
                if statement.lstrip().upper().startswith('SELECT'): statements.append(statement)
            event.listen(engine,'before_cursor_execute',count)
            try:
                r=c.get('/api/v1/career/experiences',headers=headers)
                self.assertEqual(r.status_code,200,r.text)
                self.assertEqual(len(r.json()),15)
                self.assertEqual(len(statements),4,statements)
            finally: event.remove(engine,'before_cursor_execute',count)
