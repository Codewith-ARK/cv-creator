import json, os
from typing import Literal
from contextlib import asynccontextmanager
from urllib.parse import urlsplit
from fastapi import FastAPI, Depends, HTTPException, Request
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field, EmailStr
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError, DBAPIError
from .models import Base, engine, Session, User, Item
from .modules.career.router import router as career_router
from .modules.career.models import LegacyLink
from .auth import hash_password, verify, token, current_user, require_legacy
from .db_config import auth_mode
from .clerk_session import router as clerk_router
from .modules.billing.router import router as billing_router
from .readiness import router as readiness_router

@asynccontextmanager
async def lifespan(app):
    mode = auth_mode(engine)  # Only the explicit local-development path may initialize SQLite.
    if mode == "clerk" and "*" in [x.strip() for x in os.getenv("CORS_ORIGINS", "").split(",")]:
        raise RuntimeError("Wildcard CORS is not permitted in Clerk mode")
    if (engine.dialect.name == 'sqlite' and mode == 'legacy'
            and os.getenv('CAPSULE_ENV', 'development') == 'development'
            and os.getenv('VERCEL') != '1' and os.getenv('CAPSULE_LOCAL_INIT') == 'true'):
        from .migrate import migrate
        migrate()
    yield
app = FastAPI(title='Capsule API', version='0.9.0', lifespan=lifespan)
origins = [origin.strip() for origin in os.getenv('CORS_ORIGINS','http://localhost:3000,http://127.0.0.1:3000').split(',') if origin.strip()]
if os.getenv('VERCEL') == '1' or os.getenv('CAPSULE_ENV') == 'production':
    def https_origin(value):
        try:
            parts = urlsplit(value)
            return (parts.scheme == 'https' and bool(parts.hostname) and not parts.username
                    and not parts.password and not parts.path and not parts.query
                    and not parts.fragment and '*' not in value)
        except ValueError:
            return False
    if not origins or not all(https_origin(origin) for origin in origins):
        raise RuntimeError('Configure exact HTTPS CORS_ORIGINS for deployment.')
    parties = {s.strip() for s in os.getenv('CLERK_AUTHORIZED_PARTIES', '').split(',') if s.strip()}
    if not parties or not all(https_origin(party) for party in parties) or not set(origins).issubset(parties):
        raise RuntimeError('Configure CLERK_AUTHORIZED_PARTIES to include the exact frontend origins.')
    if not https_origin(os.getenv('CLERK_ISSUER', '').rstrip('/')):
        raise RuntimeError('Configure the exact HTTPS CLERK_ISSUER.')
    auth_mode(engine)
app.add_middleware(CORSMiddleware, allow_origins=origins, allow_methods=['GET','POST','PUT','PATCH','DELETE'], allow_headers=['Authorization','Content-Type'])
@app.middleware('http')
async def no_private_cache(request: Request, call_next):
    response = await call_next(request)
    response.headers['Cache-Control'] = 'no-store'
    return response

@app.exception_handler(DBAPIError)
async def database_error(request: Request, exc: DBAPIError):
    # Do not expose SQL, credentials, or private CV fields from exceptions.
    return JSONResponse(status_code=503, content={'detail': 'Database unavailable or schema pending. Check /ready.'}, headers={'Cache-Control': 'no-store'})

class Credentials(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8,max_length=128)
class Block(BaseModel):
    title: str = Field(min_length=1,max_length=200)
    category: Literal['Personal','Experience','Education','Skills','Projects','Certifications','Answers','Languages']
    content: str = Field(max_length=15000)
class Collection(BaseModel):
    title: str = Field(min_length=1,max_length=200)
    block_ids: list[int] = Field(max_length=200)
Kind = Literal['blocks','capsules','resumes']
@app.get('/health')
def health(): return {'status':'ok'}
@app.post('/auth/register', status_code=201)
def register(data: Credentials):
    require_legacy()
    with Session() as db:
        u=User(email=data.email.lower(), password=hash_password(data.password)); db.add(u)
        try: db.commit()
        except IntegrityError: raise HTTPException(409,'Email already registered')
        return {'access_token':token(u.id),'token_type':'bearer'}
@app.post('/auth/login')
def login(data: Credentials):
    require_legacy()
    with Session() as db:
        u=db.scalar(select(User).where(User.email==data.email.lower(), User.external_subject.is_(None)))
        if not u or not verify(data.password,u.password): raise HTTPException(401,'Invalid email or password')
        return {'access_token':token(u.id),'token_type':'bearer'}
@app.get('/auth/me')
def me(uid=Depends(current_user)):
    with Session() as db:
        account = db.get(User, uid)
        return {'id': account.id, 'email': account.email, 'auth_mode': auth_mode(engine)}
def serialize(row): return {'id':row.id,**json.loads(row.payload)}
def owned(db,kind,id,uid):
    row=db.scalar(select(Item).where(Item.id==id,Item.kind==kind,Item.user_id==uid))
    if not row: raise HTTPException(404,'Item not found')
    return row
def validate(db,kind,data,uid):
    try: value=(Block if kind=='blocks' else Collection).model_validate(data)
    except ValueError: raise HTTPException(422,'Invalid item data')
    if kind!='blocks':
        if len(set(value.block_ids))!=len(value.block_ids): raise HTTPException(422,'Duplicate blocks')
        for id in value.block_ids: owned(db,'blocks',id,uid)
    return value.model_dump()
app.include_router(career_router)
app.include_router(clerk_router)
app.include_router(billing_router)
app.include_router(readiness_router)
@app.get('/{kind}')
def items(kind:Kind,uid=Depends(current_user)):
    with Session() as db: return [serialize(r) for r in db.scalars(select(Item).where(Item.kind==kind,Item.user_id==uid).order_by(Item.id))]
@app.post('/{kind}',status_code=201)
def create(kind:Kind,data:dict,uid=Depends(current_user)):
    with Session() as db:
        r=Item(kind=kind,user_id=uid,payload=json.dumps(validate(db,kind,data,uid))); db.add(r); db.commit(); return serialize(r)
@app.put('/{kind}/{id}')
def update(kind:Kind,id:int,data:dict,uid=Depends(current_user)):
    with Session() as db:
        r=owned(db,kind,id,uid)
        if kind=='blocks' and db.get(LegacyLink,id): raise HTTPException(409,'Edit this record in Career Vault')
        r.payload=json.dumps(validate(db,kind,data,uid)); db.commit(); return serialize(r)
@app.delete('/{kind}/{id}')
def delete(kind:Kind,id:int,uid=Depends(current_user)):
    with Session() as db:
        r=owned(db,kind,id,uid)
        if kind=='blocks':
            if db.get(LegacyLink,id): raise HTTPException(409,'Archive this record in Career Vault')
            for c in db.scalars(select(Item).where(Item.user_id==uid,Item.kind.in_(['capsules','resumes']))):
                if id in json.loads(c.payload)['block_ids']: raise HTTPException(409,'Remove this block from linked collections first.')
        db.delete(r); db.commit(); return {'ok':True}
