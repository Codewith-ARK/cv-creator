"""Runtime connection only. No DDL or migration on import."""
import os
from sqlalchemy import create_engine, event
from sqlalchemy.engine import make_url
from sqlalchemy.pool import NullPool


def build_engine(raw_url=None):
    configured = raw_url or os.getenv('DATABASE_URL')
    deployed = os.getenv('VERCEL') == '1' or os.getenv('CAPSULE_ENV') == 'production'
    if deployed and not configured:
        raise RuntimeError('DATABASE_URL is required in deployed environments.')
    url = make_url(configured or 'sqlite:///./capsule.db')
    if deployed and url.get_backend_name() == 'sqlite':
        raise RuntimeError('Deployed environments require PostgreSQL.')
    if url.get_backend_name() == 'sqlite':
        engine = create_engine(url, connect_args={'check_same_thread': False})
        @event.listens_for(engine, 'connect')
        def enable_fk(connection, _):
            cursor = connection.cursor()
            try:
                cursor.execute('PRAGMA foreign_keys=ON')
            finally:
                cursor.close()
        return engine
    if url.get_backend_name() not in ('postgres', 'postgresql'):
        raise ValueError('Only SQLite and PostgreSQL are supported.')
    url = url.set(drivername='postgresql+psycopg')
    host = (url.host or '').lower()
    if host.endswith('.neon.tech'):
        if url.query.get('sslmode') not in ('require', 'verify-ca', 'verify-full'):
            raise ValueError('Neon requires TLS: add sslmode=require to DATABASE_URL.')
    # Neon pooler handles server connections; bound client connections per process.
    options = {'poolclass': NullPool} if os.getenv('VERCEL') == '1' else {'pool_pre_ping': True, 'pool_size': 3, 'max_overflow': 2, 'pool_timeout': 15, 'pool_recycle': 300}
    return create_engine(url, **options, connect_args={'connect_timeout': 10, 'prepare_threshold': None})


def auth_mode(engine):
    mode = os.getenv('CAPSULE_AUTH_MODE', 'legacy')
    if mode not in ('legacy', 'neon'):
        raise ValueError('CAPSULE_AUTH_MODE must be legacy or neon.')
    if mode == 'legacy' and engine.dialect.name != 'sqlite':
        raise RuntimeError('Legacy authentication is local SQLite only. Use Neon Auth mode for PostgreSQL.')
    if mode == 'legacy' and (os.getenv('CAPSULE_ENV', 'development') != 'development' or os.getenv('VERCEL') == '1'):
        raise RuntimeError('Legacy authentication is development only.')
    return mode
