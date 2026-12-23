from sqlalchemy import create_engine, String, Text, ForeignKey, UniqueConstraint
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, sessionmaker
import os

engine = create_engine(os.getenv('DATABASE_URL', 'sqlite:///./capsule.db'), connect_args={'check_same_thread': False})
Session = sessionmaker(engine)
class Base(DeclarativeBase): pass
class User(Base):
    __tablename__ = 'users'
    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(String(254), unique=True)
    password: Mapped[str] = mapped_column(Text)
class Item(Base):
    __tablename__ = 'items'
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey('users.id'), index=True)
    kind: Mapped[str] = mapped_column(String(20))
    payload: Mapped[str] = mapped_column(Text)

from sqlalchemy import event
@event.listens_for(engine,'connect')
def sqlite_foreign_keys(connection, _):
    cursor=connection.cursor(); cursor.execute('PRAGMA foreign_keys=ON'); cursor.close()
