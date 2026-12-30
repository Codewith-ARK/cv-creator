import os
import subprocess
import sys
import unittest
from unittest.mock import patch
from fastapi.testclient import TestClient
from test_api import app
from app.deployment_config import configuration_issues

class DiagnosticsTests(unittest.TestCase):
    def test_config_missing(self):
        issues = configuration_issues({'VERCEL':'1','CAPSULE_ENV':'production','CAPSULE_AUTH_MODE':'neon'})
        self.assertEqual(set(issues), {'DATABASE_URL','CORS_ORIGINS','NEON_AUTH_BASE_URL','NEON_AUTH_JWKS_URL'})

    def test_config_valid(self):
        env = {'VERCEL':'1','CAPSULE_ENV':'production','CAPSULE_AUTH_MODE':'neon','DATABASE_URL':'postgresql://user:pass@ep-pooler.example.neon.tech/db?sslmode=require','CORS_ORIGINS':'https://app.example.com','NEON_AUTH_BASE_URL':'https://auth.example.com/neondb/auth','NEON_AUTH_JWKS_URL':'https://auth.example.com/neondb/auth/.well-known/jwks.json'}
        self.assertEqual(configuration_issues(env), [])

    def test_configuration_check_without_site_packages(self):
        env = dict(os.environ, CAPSULE_ENV='production', CAPSULE_AUTH_MODE='neon',
                   CAPSULE_LOCAL_INIT='false', DATABASE_URL='postgresql://user:pass@ep-pooler.example.neon.tech/db?sslmode=require',
                   CORS_ORIGINS='https://app.example.com', NEON_AUTH_BASE_URL='https://auth.example.com/neondb/auth',
                   NEON_AUTH_JWKS_URL='https://auth.example.com/neondb/auth/.well-known/jwks.json')
        result = subprocess.run([sys.executable, '-S', '-m', 'app.check_deployment'], env=env, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertNotIn('user:pass', result.stdout + result.stderr)
        env['DATABASE_URL'] = 'postgresql://user:PRIVATE_SECRET@ep-pooler.example.neon.tech/db?sslmode=disable'
        result = subprocess.run([sys.executable, '-S', '-m', 'app.check_deployment'], env=env, capture_output=True, text=True)
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertIn('DATABASE_URL', result.stdout)
        self.assertNotIn('PRIVATE_SECRET', result.stdout + result.stderr)

    def test_fallback_does_not_connect(self):
        env = dict(os.environ, VERCEL='1', CAPSULE_ENV='production', CAPSULE_AUTH_MODE='neon', DATABASE_URL='')
        code = 'from index import app; from fastapi.testclient import TestClient; r=TestClient(app).get("/health"); assert r.status_code==503; assert r.json()["code"]=="CONFIGURATION_INVALID"; assert r.headers["x-request-id"]'
        result = subprocess.run([sys.executable,'-c',code],env=env,capture_output=True,text=True)
        self.assertEqual(result.returncode,0,result.stderr)
        self.assertIn('configuration_invalid',result.stderr)

    def test_request_id_and_redacted_error(self):
        with self.assertLogs('capsule',level='ERROR') as captured:
            with patch('app.main.Session',side_effect=RuntimeError('PRIVATE_SECRET_123')):
                with TestClient(app) as c:
                    r=c.post('/auth/register',json={'email':'test@example.com','password':'password123'})
        self.assertEqual(r.status_code,500)
        self.assertEqual(r.json()['request_id'],r.headers['x-request-id'])
        self.assertNotIn('PRIVATE_SECRET_123',r.text+''.join(captured.output))
        self.assertIn('unhandled_exception',''.join(captured.output))
