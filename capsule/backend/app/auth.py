import os, secrets, hashlib, hmac, time
from pathlib import Path
import jwt
from fastapi import Depends, HTTPException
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
KEY = secret()
def hash_password(password, salt=None):
    salt = salt or secrets.token_hex(16)
    return salt + ':' + hashlib.scrypt(password.encode(), salt=bytes.fromhex(salt), n=16384, r=8, p=1).hex()
def verify(password, stored):
    return hmac.compare_digest(hash_password(password, stored.split(':')[0]), stored)
def token(user_id):
    return jwt.encode({'sub':str(user_id), 'exp':int(time.time())+86400}, KEY, algorithm='HS256')
def current_user(credentials=Depends(HTTPBearer())):
    try:
        uid = int(jwt.decode(credentials.credentials, KEY, algorithms=['HS256'])['sub'])
        with Session() as db:
            if db.get(User, uid): return uid
    except (jwt.InvalidTokenError, ValueError, KeyError): pass
    raise HTTPException(401, 'Session expired. Sign in again.')
