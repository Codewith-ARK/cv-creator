import time
import unittest
from types import SimpleNamespace
from unittest.mock import patch
import jwt
from cryptography.hazmat.primitives.asymmetric import rsa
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

    def test_clerk_signature_and_claims(self):
        key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
        other = rsa.generate_private_key(public_exponent=65537, key_size=2048)
        issuer = 'https://example.clerk.accounts.dev'
        now = int(time.time())
        claims = {'iss': issuer, 'azp': 'http://localhost:3000', 'sub': 'user_test',
                  'sid': 'sess_test', 'iat': now, 'nbf': now-1, 'exp': now+60, 'sts': 'active'}
        def signed(overrides=None, signing_key=key):
            return jwt.encode({**claims, **(overrides or {})}, signing_key, algorithm='RS256', headers={'kid':'test-key'})
        def headers(token): return {'Authorization': 'Bearer '+token}
        env = {'CAPSULE_AUTH_MODE':'clerk', 'CLERK_ISSUER':issuer, 'CLERK_AUTHORIZED_PARTIES':'http://localhost:3000', 'CLERK_AUDIENCE':''}
        with patch.dict('os.environ', env), patch('app.clerk_session.jwks_client') as jwks:
            jwks.return_value.get_signing_key_from_jwt.return_value = SimpleNamespace(key=key.public_key())
            with TestClient(app) as c:
                self.assertEqual(c.get('/auth/clerk/session', headers=headers(signed())).json(), {'authenticated': True, 'workspace_ready': False})
                self.assertEqual(c.get('/api/v1/billing/me', headers=headers(signed())).json()['plan_id'], 'free')
                for token in (signed({'exp':now-60}), signed({'nbf':now+60}), signed({'azp':'https://wrong.example'}), signed({'iss':'https://wrong.example'}), signed({'sts':'pending'}), signed({'sid':''}), signed({'sub':'bad'}), signed(signing_key=other), 'bad'):
                    self.assertEqual(c.get('/auth/clerk/session',headers=headers(token)).status_code,401)
                self.assertEqual(c.get('/blocks',headers=headers(signed())).status_code,503)
                self.assertEqual(c.post('/auth/register',json={'email':'no@example.com','password':'password123'}).status_code,503)
                jwks.return_value.get_signing_key_from_jwt.side_effect = jwt.PyJWKClientConnectionError('simulated outage')
                self.assertEqual(c.get('/auth/clerk/session',headers=headers(signed())).status_code,503)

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
