import os
import time
import unittest
from unittest.mock import patch
import jwt
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat
from fastapi import HTTPException
from starlette.requests import Request
from test_api import app
from app.deployment_config import neon_auth_issues
from app.neon_session import verify_session, jwks_client

ORIGIN = 'https://ep-test.neonauth.example.neon.tech'
BASE = ORIGIN + '/neondb/auth'
ENV = {'CAPSULE_AUTH_MODE': 'neon', 'NEON_AUTH_BASE_URL': BASE,
       'NEON_AUTH_JWKS_URL': BASE + '/.well-known/jwks.json'}

class NeonContractTests(unittest.TestCase):
    def test_branch_jwks_and_url_validation(self):
        self.assertEqual(neon_auth_issues(ENV), [])
        self.assertEqual(neon_auth_issues({**ENV, 'NEON_AUTH_JWKS_URL': 'https://other.example/neondb/auth/.well-known/jwks.json'}), ['NEON_AUTH_JWKS_URL'])
        self.assertIn('NEON_AUTH_BASE_URL', neon_auth_issues({**ENV, 'NEON_AUTH_BASE_URL': ORIGIN}))

    def test_real_pyjwt_jwk_parsing_with_mock_transport(self):
        key = Ed25519PrivateKey.generate()
        x = jwt.utils.base64url_encode(key.public_key().public_bytes(Encoding.Raw, PublicFormat.Raw)).decode()
        keys = {'keys': [{'kid': 'neon-test', 'kty': 'OKP', 'crv': 'Ed25519', 'x': x, 'alg': 'EdDSA'}]}
        now = int(time.time())
        claims = {'sub': 'neon-subject', 'iss': ORIGIN, 'aud': ORIGIN, 'iat': now,
                  'exp': now + 900, 'role': 'authenticated', 'banned': False}
        def request(token):
            return Request({'type':'http', 'headers':[(b'authorization', ('Bearer '+token).encode())]})
        def sign(claims, kid='neon-test'):
            return jwt.encode(claims, key, algorithm='EdDSA', headers={'kid':kid})
        jwks_client.cache_clear()
        try:
            with patch.dict(os.environ, ENV), patch.object(jwt.PyJWKClient, 'fetch_data', return_value=keys):
                self.assertEqual(verify_session(request(sign(claims))), 'neon-subject')
                for invalid in (sign({**claims,'iss':BASE}), sign({**claims,'aud':BASE}), sign(claims,'unknown'), jwt.encode(claims,'test-secret-32-characters-long-123',algorithm='HS256',headers={'kid':'neon-test'})):
                    with self.assertRaises(HTTPException) as caught:
                        verify_session(request(invalid))
                    self.assertEqual(caught.exception.status_code,401)
        finally:
            jwks_client.cache_clear()
