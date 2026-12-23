"""Provider session verification only; no account provisioning until schema approval."""
import os
from fastapi import APIRouter, HTTPException, Request, Response
from .db_config import auth_mode
from .models import engine

router = APIRouter(prefix='/auth/clerk', tags=['authentication'])


def verify_session(request: Request):
    if auth_mode(engine) != 'clerk':
        raise HTTPException(404, 'Clerk mode is disabled')
    secret = os.getenv('CLERK_SECRET_KEY')
    issuer = os.getenv('CLERK_ISSUER', '').rstrip('/')
    origins = [s.strip() for s in os.getenv('CLERK_AUTHORIZED_PARTIES', '').split(',') if s.strip()]
    if not secret or not issuer.startswith('https://') or not origins:
        raise HTTPException(503, 'Clerk is not configured')
    if not request.headers.get('Authorization', '').startswith('Bearer '):
        raise HTTPException(401, 'Sign in required')
    try:
        from clerk_backend_api import authenticate_request, AuthenticateRequestOptions
        state = authenticate_request(request, AuthenticateRequestOptions(
            secret_key=secret, authorized_parties=origins, accepts_token=['session_token']))
        if not state.is_signed_in or not state.payload:
            raise HTTPException(401, 'Session invalid or expired')
        claims = state.payload
        if (claims.get('iss') != issuer or claims.get('azp') not in origins
                or not claims.get('sub') or not claims.get('sid')
                or claims.get('sts') not in (None, 'active')):
            raise HTTPException(401, 'Session invalid or expired')
        return claims['sub']
    except HTTPException:
        raise
    except Exception:
        # Do not expose tokens, SDK diagnostics or secrets to the client.
        raise HTTPException(503, 'Authentication verification unavailable') from None


@router.get('/session')
def session(request: Request, response: Response):
    response.headers['Cache-Control'] = 'no-store'
    verify_session(request)
    return {'authenticated': True, 'workspace_ready': False}
