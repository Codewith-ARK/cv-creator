from pathlib import Path
from contextlib import closing
import sqlite3
import os
from alembic.config import Config
from alembic import command
from sqlalchemy import inspect
from .models import engine

def migrate():
    if engine.dialect.name != 'sqlite':
        raise RuntimeError('PostgreSQL schema migration is blocked pending approval.')
    if os.getenv('VERCEL') == '1' or os.getenv('CAPSULE_ENV', 'development') != 'development':
        raise RuntimeError('Local SQLite migrations are development only.')
    path=Path(engine.url.database or '')
    if path.is_file() and 'alembic_version' not in inspect(engine).get_table_names():
        backup=path.with_name(path.name+'.v04-backup')
        if not backup.exists():
            with closing(sqlite3.connect(path)) as source, closing(sqlite3.connect(backup)) as target:
                source.backup(target)
    config=Config(str(Path(__file__).resolve().parents[1]/'alembic.ini'))
    command.upgrade(config,'head')


if __name__ == '__main__':
    migrate()
