"""Runtime connection only. No DDL or migration on import."""
import os
from sqlalchemy import create_engine, event
from sqlalchemy.engine import make_url


def build_engine(raw_url=None):
    url = make_url(raw_url or os.getenv('DATABASE_URL', 'sqlite:///./capsule.db'))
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
    return create_engine(url, pool_pre_ping=True, pool_size=3, max_overflow=2,
                         pool_timeout=15, pool_recycle=300,
                         connect_args={'connect_timeout': 10, 'prepare_threshold': None})


def auth_mode(engine):
    mode = os.getenv('CAPSULE_AUTH_MODE', 'legacy')
    if mode not in ('legacy', 'clerk'):
        raise ValueError('CAPSULE_AUTH_MODE must be legacy or clerk.')
    if mode == 'legacy' and engine.dialect.name != 'sqlite':
        raise RuntimeError('Legacy authentication is local SQLite only. Use Clerk mode for PostgreSQL.')
    if mode == 'legacy' and os.getenv('CAPSULE_ENV', 'development') != 'development':
        raise RuntimeError('Legacy authentication is development only.')
    return mode
