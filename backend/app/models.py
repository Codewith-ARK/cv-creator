from sqlalchemy import CheckConstraint, String, Text, ForeignKey, UniqueConstraint
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.types import TypeDecorator
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, sessionmaker
import json

from .db_config import build_engine
engine = build_engine()
Session = sessionmaker(engine)
class Base(DeclarativeBase): pass

class ItemPayload(TypeDecorator):
    """Keep the existing service contract (JSON text); store native JSONB on Postgres."""
    impl = Text
    cache_ok = True
    def load_dialect_impl(self, dialect):
        return dialect.type_descriptor(JSONB() if dialect.name == 'postgresql' else Text())
    def process_bind_param(self, value, dialect):
        return json.loads(value) if value is not None and dialect.name == 'postgresql' else value
    def process_result_value(self, value, dialect):
        return json.dumps(value, ensure_ascii=False) if value is not None and dialect.name == 'postgresql' else value

class User(Base):
    __tablename__ = 'users'
    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str | None] = mapped_column(String(254), unique=True, nullable=True)
    password: Mapped[str | None] = mapped_column(Text, nullable=True)
    external_issuer: Mapped[str | None] = mapped_column(String(512), nullable=True)
    external_subject: Mapped[str | None] = mapped_column(String(255), nullable=True)
    __table_args__ = (
        UniqueConstraint('external_issuer', 'external_subject', name='uq_users_external_identity'),
        CheckConstraint("(external_issuer IS NULL AND external_subject IS NULL AND email IS NOT NULL AND password IS NOT NULL) OR (external_issuer IS NOT NULL AND external_subject IS NOT NULL AND password IS NULL)", name='ck_users_identity_mode'),
    )

class Item(Base):
    __tablename__ = 'items'
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey('users.id'), index=True)
    kind: Mapped[str] = mapped_column(String(20))
    payload: Mapped[str] = mapped_column(ItemPayload())
