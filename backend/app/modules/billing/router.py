from fastapi import APIRouter, Request, Response, HTTPException, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from ...auth import current_user
from ...clerk_session import verify_session
from ...db_config import auth_mode
from ...models import engine
from .plans import CATALOG, Catalog, Entitlements, effective_entitlements

router = APIRouter(prefix='/api/v1/billing', tags=['Billing'])
bearer = HTTPBearer(auto_error=False)


@router.get('/plans', response_model=Catalog)
def plans(response: Response):
    response.headers['Cache-Control'] = 'no-store'
    return CATALOG


@router.get('/me', response_model=Entitlements)
def my_entitlements(request: Request, response: Response,
                    credentials: HTTPAuthorizationCredentials | None = Depends(bearer)):
    response.headers['Cache-Control'] = 'no-store'
    if not credentials:
        raise HTTPException(401, 'Sign in required', headers={'WWW-Authenticate': 'Bearer'})
    if auth_mode(engine) == 'clerk':
        if engine.dialect.name == 'postgresql':
            current_user(request, credentials)
        else:
            verify_session(request)
    else:
        current_user(request, credentials)
    return effective_entitlements()
