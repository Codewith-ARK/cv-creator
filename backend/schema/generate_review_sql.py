"""Render PostgreSQL DDL offline. Never contacts or changes a database."""
import os
import sys
from pathlib import Path
from sqlalchemy import create_mock_engine

# The model import must not require any production connection configuration.
os.environ['DATABASE_URL'] = 'sqlite:///:memory:'
os.environ['CAPSULE_ENV'] = 'development'
os.environ.pop('VERCEL', None)
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app.models import Base
from app.modules.career import models as _career_models

statements = []
def collect(sql, *args, **kwargs):
    statements.append(str(sql.compile(dialect=mock.dialect)).strip() + ';')
mock = create_mock_engine('postgresql://', collect)
Base.metadata.create_all(mock, checkfirst=False)
print('-- REVIEW ONLY. Empty dedicated PostgreSQL database; not an upgrade script.\n-- Apply manually once ONLY after schema approval. No application runs this file.\nBEGIN;\n' + '\n\n'.join(statements) + '\nCOMMIT;')
