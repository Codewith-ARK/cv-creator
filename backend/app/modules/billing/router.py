from fastapi import APIRouter, Response, Depends
from ...auth import current_user
from .plans import CATALOG, Catalog, Entitlements, effective_entitlements

router = APIRouter(prefix='/api/v1/billing', tags=['Billing'])

@router.get('/plans', response_model=Catalog)
def plans(response: Response):
    response.headers['Cache-Control'] = 'no-store'
    return CATALOG

@router.get('/me', response_model=Entitlements)
def my_entitlements(response: Response, uid: int = Depends(current_user)):
    response.headers['Cache-Control'] = 'no-store'
    return effective_entitlements()
