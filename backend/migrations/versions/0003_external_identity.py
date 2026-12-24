"""Local SQLite compatibility columns. Existing local credentials are untouched."""
from alembic import op
import sqlalchemy as sa
revision = '0003_external_identity'
down_revision = '0002_career'

def upgrade():
    op.add_column('users', sa.Column('external_issuer', sa.String(512), nullable=True))
    op.add_column('users', sa.Column('external_subject', sa.String(255), nullable=True))
    op.create_index('uq_users_external_identity', 'users', ['external_issuer', 'external_subject'], unique=True)

def downgrade():
    raise RuntimeError('Restore your local database backup instead of downgrading.')
