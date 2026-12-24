"""Verify managed Better Auth session JWTs, never raw session cookies."""
import logging
import os
from functools import lru_cache
from urllib.parse import urlsplit
import jwt
from fastapi import APIRouter, HTTPException, Request
from .deployment_config import neon_auth_issues
from .diagnostics import log_event, request_id

router = APIRouter(prefix='/auth/neon', tags=['authentication'])
ALGORITHMS = ['EdDSA']


def identity_namespace():
    # Stable branch-specific namespace, not an email or a client-supplied ID.
    return os.environ['NEON_AUTH_BASE_URL'].rstrip('/')


@lru_cache(maxsize=4)
def jwks_client(url):
    return jwt.PyJWKClient(url, lifespan=300, timeout=5)


def verify_session(request: Request) -> str:
    if os.getenv('CAPSULE_AUTH_MODE', 'legacy') != 'neon':
        raise HTTPException(404, 'Neon authentication is disabled')
    if neon_auth_issues(os.environ):
        raise HTTPException(503, 'Neon authentication configuration incomplete')
    scheme, _, token = request.headers.get('Authorization', '').partition(' ')
    if scheme.lower() != 'bearer' or not token or len(token) > 16384:
        raise HTTPException(401, 'Sign in required')
    base = identity_namespace()
    parsed = urlsplit(base)
    issuer = audience = f'{parsed.scheme}://{parsed.netloc}'
    try:
        header = jwt.get_unverified_header(token)
        if header.get('alg') not in ALGORITHMS or not isinstance(header.get('kid'), str) or not header['kid']:
            raise jwt.InvalidTokenError('Invalid token header')
        if header.get('typ') == 'at+jwt':
            raise jwt.InvalidTokenError('OAuth access token is not a session JWT')
        signing_key = jwks_client(os.environ['NEON_AUTH_JWKS_URL']).get_signing_key_from_jwt(token)
        if signing_key.algorithm_name != header['alg']:
            raise jwt.InvalidTokenError('Signing algorithm mismatch')
        claims = jwt.decode(token, signing_key.key, algorithms=[header['alg']], issuer=issuer,
                            audience=audience, leeway=5,
                            options={'require': ['exp', 'iat', 'iss', 'sub', 'aud', 'role']})
        subject = claims['sub']
        if (claims['role'] != 'authenticated' or claims.get('banned') is True or not isinstance(subject, str)
                or not subject.strip() or len(subject) > 255 or subject != subject.strip()):
            raise jwt.InvalidTokenError('Not an authenticated user')
        return subject
    except jwt.PyJWKClientConnectionError:
        log_event('neon_jwks_unavailable', logging.ERROR, request_id=request_id(request))
        raise HTTPException(503, 'Authentication verification unavailable') from None
    except (jwt.InvalidTokenError, jwt.PyJWKClientError, TypeError, ValueError) as exc:
        log_event('neon_session_rejected', logging.WARNING, request_id=request_id(request), exception=type(exc).__name__)
        raise HTTPException(401, 'Session invalid or expired') from None


@router.get('/session')
def session(request: Request):
    from .auth import current_user
    from fastapi.security import HTTPAuthorizationCredentials
    scheme, _, token = request.headers.get('Authorization', '').partition(' ')
    if scheme.lower() != 'bearer' or not token:
        raise HTTPException(401, 'Sign in required')
    # Uses the same authorization and provisioning path as all private APIs.
    if os.getenv('CAPSULE_AUTH_MODE') != 'neon':
        raise HTTPException(404, 'Neon authentication is disabled')
    current_user(request, HTTPAuthorizationCredentials(scheme='Bearer', credentials=token))
    return {'authenticated': True, 'workspace_ready': True}
