from collections.abc import Generator
from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker
from sqlalchemy.pool import NullPool

from app.config import get_settings

settings = get_settings()

engine_kwargs: dict = {
    "future": True,
    "pool_pre_ping": not settings.use_external_pooler,
}
if settings.use_external_pooler:
    engine_kwargs["poolclass"] = NullPool
else:
    engine_kwargs.update({"pool_size": 5, "max_overflow": 5})

engine = create_engine(settings.sqlalchemy_database_url, **engine_kwargs)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False)


class Base(DeclarativeBase):
    pass


def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
