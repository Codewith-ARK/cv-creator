import os, secrets, hashlib, hmac, time
from pathlib import Path
import jwt
from fastapi import Depends, HTTPException, Request
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from fastapi.security import HTTPBearer
from .models import Session, User

def secret():
    if os.getenv('JWT_SECRET'): return os.environ['JWT_SECRET']
    p = Path(os.getenv('SECRET_FILE', '.jwt-secret'))
    try:
        with p.open('x') as f: f.write(secrets.token_hex(32))
        p.chmod(0o600)
    except FileExistsError: pass
    return p.read_text().strip()
from .db_config import auth_mode
from .models import engine

def require_legacy():
    if auth_mode(engine) != 'legacy':
        raise HTTPException(503, 'Legacy sign-in is disabled; use Neon Auth.')

def local_key():
    require_legacy()
    return secret()
def hash_password(password, salt=None):
    salt = salt or secrets.token_hex(16)
    return salt + ':' + hashlib.scrypt(password.encode(), salt=bytes.fromhex(salt), n=16384, r=8, p=1).hex()
def verify(password, stored):
    try:
        return hmac.compare_digest(hash_password(password, stored.split(':')[0]), stored)
    except (ValueError, TypeError, AttributeError):
        return False
def token(user_id):
    return jwt.encode({'sub':str(user_id), 'exp':int(time.time())+86400}, local_key(), algorithm='HS256')
def provision_external_account(issuer: str, subject: str) -> int:
    """Idempotent first sign-in. Never match accounts by email or client-supplied ID."""
    with Session() as db:
        query = select(User.id).where(User.external_issuer == issuer, User.external_subject == subject)
        existing = db.scalar(query)
        if existing is not None:
            return existing
        account = User(external_issuer=issuer, external_subject=subject, email=None, password=None)
        db.add(account)
        try:
            db.flush()
            uid = account.id
            db.commit()
            return uid
        except IntegrityError:
            db.rollback()
            existing = db.scalar(query)
            if existing is not None:
                return existing
            raise


def current_user(request: Request, credentials=Depends(HTTPBearer(auto_error=False))):
    if not credentials:
        raise HTTPException(401, 'Sign in required', headers={'WWW-Authenticate': 'Bearer'})
    if auth_mode(engine) == 'neon':
        from .neon_session import verify_session, identity_namespace
        subject = verify_session(request)
        if engine.dialect.name != 'postgresql':
            raise HTTPException(503, 'Neon Auth workspaces require PostgreSQL; local SQLite uses legacy auth.')
        return provision_external_account(identity_namespace(), subject)
    require_legacy()
    try:
        uid = int(jwt.decode(credentials.credentials, local_key(), algorithms=['HS256'], options={'require':['sub','exp']})['sub'])
        with Session() as db:
            account = db.get(User, uid)
            if account and account.external_subject is None: return uid
    except (jwt.InvalidTokenError, ValueError, KeyError): pass
    raise HTTPException(401, 'Session expired. Sign in again.')
