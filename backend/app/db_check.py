"""Explicit, read-only connection smoke test. Does not read application tables."""
from sqlalchemy import text
from .db_config import build_engine


def main():
    engine = build_engine()
    try:
        with engine.connect() as connection:
            assert connection.execute(text('SELECT 1')).scalar_one() == 1
        print(f'{engine.dialect.name}: connection OK (SELECT 1 only)')
    except Exception:
        raise SystemExit('Database connection failed. Check URL, TLS, credentials and network.') from None
    finally:
        engine.dispose()


if __name__ == '__main__':
    main()
