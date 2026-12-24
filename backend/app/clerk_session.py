"""Clerk session preflight, and verified session identity."""
import os
from functools import lru_cache
from urllib.parse import urlsplit
import jwt
from fastapi import APIRouter, HTTPException, Request, Response
from .db_config import auth_mode
from .models import engine

router = APIRouter(prefix='/auth/clerk', tags=['authentication'])


@lru_cache(maxsize=4)
def jwks_client(issuer: str):
    return jwt.PyJWKClient(issuer + '/.well-known/jwks.json', lifespan=300, timeout=5)


def verify_session(request: Request) -> str:
    if auth_mode(engine) != 'clerk':
        raise HTTPException(404, 'Clerk mode is disabled')
    issuer = os.getenv('CLERK_ISSUER', '').rstrip('/')
    origins = {s.strip() for s in os.getenv('CLERK_AUTHORIZED_PARTIES', '').split(',') if s.strip()}
    parsed = urlsplit(issuer)
    if (parsed.scheme != 'https' or not parsed.hostname or parsed.username or parsed.password
            or parsed.path or parsed.query or parsed.fragment or not origins or '*' in origins):
        raise HTTPException(503, 'Clerk is not configured')
    scheme, _, token = request.headers.get('Authorization', '').partition(' ')
    if scheme.lower() != 'bearer' or not token or len(token) > 16384:
        raise HTTPException(401, 'Sign in required')
    try:
        header = jwt.get_unverified_header(token)
        if header.get('alg') != 'RS256' or not header.get('kid'):
            raise jwt.InvalidTokenError('Invalid header')
        key = jwks_client(issuer).get_signing_key_from_jwt(token).key
        audience = os.getenv('CLERK_AUDIENCE') or None
        claims = jwt.decode(token, key, algorithms=['RS256'], issuer=issuer,
                            audience=audience, leeway=5,
                            options={'require': ['exp', 'iat', 'nbf', 'iss', 'sub', 'sid', 'azp'],
                                     'verify_aud': audience is not None})
        if (claims['azp'] not in origins or not isinstance(claims['sub'], str)
                or len(claims['sub']) > 255
                or not claims['sub'].startswith('user_') or not isinstance(claims['sid'], str)
                or not claims['sid'].startswith('sess_') or claims.get('sts') not in (None, 'active')):
            raise jwt.InvalidTokenError('Invalid session claims')
        return claims['sub']
    except jwt.PyJWKClientConnectionError:
        raise HTTPException(503, 'Authentication verification unavailable') from None
    except (jwt.InvalidTokenError, jwt.PyJWKClientError, TypeError, ValueError):
        raise HTTPException(401, 'Session invalid or expired') from None


@router.get('/session')
def session(request: Request, response: Response):
    response.headers['Cache-Control'] = 'no-store'
    subject = verify_session(request)
    if engine.dialect.name != 'postgresql':
        return {'authenticated': True, 'workspace_ready': False}
    from .auth import provision_clerk_account
    provision_clerk_account(os.environ['CLERK_ISSUER'].rstrip('/'), subject)
    return {'authenticated': True, 'workspace_ready': True}
