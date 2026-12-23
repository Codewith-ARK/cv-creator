#!/usr/bin/env python3
"""Apply the foundation overlay to a clean checkout; no network, SQL, or commits."""
import argparse
import json
from pathlib import Path
import shutil
import subprocess
import sys

BASE = '4de9e26d078d7a9f982fa7c2a7b101202e8b46b0'
HERE = Path(__file__).resolve().parent


def replace_once(text, old, new, path):
    if text.count(old) != 1:
        raise ValueError(f'Expected exactly one matching source fragment in {path}; no changes applied.')
    return text.replace(old, new, 1)


def prepare(root):
    changes = {}
    def edit(path, old, new):
        text = changes.get(path, (root / path).read_text(encoding='utf-8'))
        changes[path] = replace_once(text, old, new, path)
    def obj(path, transform):
        data = json.loads((root/path).read_text(encoding='utf-8'))
        transform(data)
        changes[path] = json.dumps(data, indent=2) + '\n'
    path = 'backend/app/models.py'
    edit(path, "engine = create_engine(os.getenv('DATABASE_URL', 'sqlite:///./capsule.db'), connect_args={'check_same_thread': False})", 'from .db_config import build_engine\nengine = build_engine()')
    edit(path, "from sqlalchemy import event\n@event.listens_for(engine,'connect')\ndef sqlite_foreign_keys(connection, _):\n    cursor=connection.cursor(); cursor.execute('PRAGMA foreign_keys=ON'); cursor.close()", '')
    path = 'backend/app/auth.py'
    edit(path, 'KEY = secret()', 'from .db_config import auth_mode\nfrom .models import engine\n\ndef require_legacy():\n    if auth_mode(engine) != \'legacy\':\n        raise HTTPException(503, \'Workspace account migration pending\')\n\ndef local_key():\n    require_legacy()\n    return secret()')
    edit(path, 'KEY, algorithm=', 'local_key(), algorithm=')
    edit(path, 'KEY, algorithms=', 'local_key(), algorithms=')
    edit(path, 'def current_user(credentials=Depends(HTTPBearer())):\n    try:', 'def current_user(credentials=Depends(HTTPBearer())):\n    require_legacy()\n    try:')
    path = 'backend/app/main.py'
    edit(path, 'from .auth import hash_password, verify, token, current_user', 'from .auth import hash_password, verify, token, current_user, require_legacy\nfrom .db_config import auth_mode\nfrom .clerk_session import router as clerk_router')
    edit(path, '    migrate()\n    yield', '    auth_mode(engine)  # Validate configuration only; no migrations or DDL.\n    yield')
    edit(path, "allow_origin_regex=r'chrome-extension://[a-p]{32}', ", '')
    edit(path, "os.getenv('CORS_ORIGINS','http://localhost:3000,http://127.0.0.1:3000').split(',')", "[origin.strip() for origin in os.getenv('CORS_ORIGINS','http://localhost:3000,http://127.0.0.1:3000').split(',') if origin.strip()]")
    edit(path, 'def register(data: Credentials):\n', 'def register(data: Credentials):\n    require_legacy()\n')
    edit(path, 'def login(data: Credentials):\n', 'def login(data: Credentials):\n    require_legacy()\n')
    edit(path, 'app.include_router(career_router)', 'app.include_router(career_router)\napp.include_router(clerk_router)')
    edit(path, "version='0.5.0'", "version='0.6.0'")
    path = 'backend/app/migrate.py'
    edit(path, 'def migrate():\n', "def migrate():\n    if engine.dialect.name != 'sqlite':\n        raise RuntimeError('PostgreSQL schema migration is blocked pending approval.')\n")
    changes[path] += "\n\nif __name__ == '__main__':\n    migrate()\n"
    edit('backend/migrations/env.py', 'with engine.connect() as connection:', "if engine.dialect.name != 'sqlite':\n    raise RuntimeError('PostgreSQL migrations are not approved in this release.')\nwith engine.connect() as connection:")
    path = 'backend/requirements.txt'
    changes[path] = (root/path).read_text(encoding='utf-8').rstrip() + '\npsycopg[binary]>=3.2,<4\nclerk-backend-api==6.0.1\n'
    # The old test fixture relied on implicit startup migration. Keep its intent explicit.
    edit('backend/tests/test_api.py', 'from app.main import app\n', 'from app.main import app\nfrom app.migrate import migrate\nmigrate()  # isolated temporary SQLite database only\n')
    edit('frontend/src/app/page.tsx', 'process.env.NEXT_PUBLIC_API_URL', 'import.meta.env.VITE_API_URL')
    # Remove misleading extension installation instructions until migrated? Preserve legacy behavior; add note in docs.
    def package(data):
        data['dependencies'].pop('next', None)
        data['dependencies']['@clerk/react'] = '^6.0.0'
        data['devDependencies'].update({'vite':'^6.3.0', '@vitejs/plugin-react':'^4.4.0'})
        data['scripts'].update({'dev':'vite','build':'tsc --noEmit && vite build','start':'vite preview','preview':'vite preview','typecheck':'tsc --noEmit'})
        data['scripts']['ui:install'] = data['scripts']['ui:install'].replace(' --overwrite','')
    obj('frontend/package.json',package)
    def tsconfig(data):
        c=data['compilerOptions']; c.pop('plugins',None); c['jsx']='react-jsx'; c['target']='ES2020'; c['types']=['vite/client','node']; c['baseUrl']='.'
        data['include']=['src','vite.config.ts']; data['exclude']=['node_modules','src/app/layout.tsx','dist']
    obj('frontend/tsconfig.json',tsconfig)
    obj('frontend/components.json',lambda d:d.update({'rsc':False}))
    changes['.gitignore'] = (root/'.gitignore').read_text(encoding='utf-8').rstrip()+'\n.env.*\n!.env.example\ndist/\n*.db-*\n*.db.*-backup\n'
    changes['README.md'] = '# Capsule Hub v0.6 — SaaS foundation candidate\n\nCurrent setup and migration policy: see [docs/FOUNDATION_SETUP.md](docs/FOUNDATION_SETUP.md). The v0.5 notes below are historical and must not be used to run automatic migrations or configure production.\n\n' + (root/'README.md').read_text(encoding='utf-8')
    changes['AGENTS.md'] = (root/'AGENTS.md').read_text(encoding='utf-8').rstrip() + '\n\n## SaaS foundation v0.6\nPreserve the visual baseline and progressive disclosure. Use React/Vite, FastAPI, SQLAlchemy, Neon and Clerk. Never migrate Postgres at startup; do not execute PostgreSQL DDL until the exact schema is approved. Legacy SQLite auth is local development only. No new services or paid dependencies without approval. See docs/ for current scope.\n'
    for p in (HERE/'payload').rglob('*'):
        if p.is_file():
            path=p.relative_to(HERE/'payload').as_posix()
            if path in changes: raise ValueError(f'Duplicate overlay: {path}')
            changes[path]=p.read_text(encoding='utf-8')
    for p in (HERE/'docs').glob('*.md'):
        changes['docs/'+p.name]=p.read_text(encoding='utf-8')
    return changes


def git(root, *args):
    return subprocess.check_output(['git','-C',str(root),*args],text=True).strip()


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('checkout',type=Path)
    p.add_argument('--apply',action='store_true',help='Write files (default is dry-run)')
    args=p.parse_args(); root=args.checkout.resolve()
    if git(root,'rev-parse','HEAD') != BASE:
        sys.exit('Wrong baseline commit. Use a clean checkout of '+BASE+'; no files changed.')
    if git(root,'status','--porcelain'):
        sys.exit('Checkout has local changes. Commit or back them up first; no files changed.')
    try: changes=prepare(root)
    except (OSError,ValueError) as exc: sys.exit(str(exc))
    # Check untracked ignored paths too, so a local env file is never overwritten.
    tracked=set(git(root,'ls-files').splitlines())
    for rel in changes:
        if (root/rel).exists() and rel not in tracked:
            sys.exit('Existing untracked path would be overwritten: '+rel)
    print('\n'.join(sorted(changes)))
    if not args.apply:
        print(f'Dry run: {len(changes)} files prepared. No changes written.')
        return
    for rel, content in changes.items():
        dest=root/rel; dest.parent.mkdir(parents=True,exist_ok=True)
        dest.write_text(content,encoding='utf-8')
    # Old Next layout is unused by Vite. Preserve it for baseline comparison, excluded from typecheck.
    print(f'Applied {len(changes)} files. Review git diff. No commits or DB migrations performed.')


if __name__=='__main__': main()
