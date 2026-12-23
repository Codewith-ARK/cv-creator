from alembic import op
import sqlalchemy as sa
revision='0001_legacy'
down_revision=None

def upgrade():
    # Adopt existing v0.4 tables without modifying their data.
    existing=sa.inspect(op.get_bind()).get_table_names()
    if 'users' not in existing:
        op.create_table('users',sa.Column('id',sa.Integer(),primary_key=True),sa.Column('email',sa.String(254),nullable=False,unique=True),sa.Column('password',sa.Text(),nullable=False))
    if 'items' not in existing:
        op.create_table('items',sa.Column('id',sa.Integer(),primary_key=True),sa.Column('user_id',sa.Integer(),sa.ForeignKey('users.id'),nullable=False),sa.Column('kind',sa.String(20),nullable=False),sa.Column('payload',sa.Text(),nullable=False))
        op.create_index('ix_items_user_id','items',['user_id'])

def downgrade():
    raise RuntimeError('Legacy baseline cannot be downgraded safely; restore backup instead')
