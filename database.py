"""
database.py

Sets up the SQLAlchemy engine, session factory, and declarative base used
across the application. SQLite is used for simplicity, but because this
relies purely on SQLAlchemy's abstractions, swapping DATABASE_URL to
Postgres/MySQL in config.py would work with no other code changes.
"""

from collections.abc import Generator

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from config import settings

# `check_same_thread` is only required for SQLite (it's not needed/valid
# for other database backends), so we conditionally apply it.
connect_args = (
    {"check_same_thread": False} if settings.DATABASE_URL.startswith("sqlite") else {}
)

engine = create_engine(
    settings.DATABASE_URL,
    connect_args=connect_args,
    echo=settings.DEBUG,
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


class Base(DeclarativeBase):
    """Base class for all ORM models."""

    pass


def get_db() -> Generator[Session, None, None]:
    """
    FastAPI dependency that yields a database session per-request and
    guarantees it is closed afterwards, even if an exception is raised.

    Usage:
        @router.get("/items")
        def read_items(db: Session = Depends(get_db)):
            ...
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db() -> None:
    """
    Create all database tables based on models registered against `Base`.

    Called once at application startup (see main.py). For production use
    with schema evolution, this should eventually be replaced by Alembic
    migrations, but is sufficient for this project's scope.
    """
    import models  # noqa: F401  (ensures models are registered on Base.metadata)

    Base.metadata.create_all(bind=engine)
