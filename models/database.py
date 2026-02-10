"""SQLite database setup using SQLAlchemy with FTS5 support."""

import os

from sqlalchemy import create_engine, event, text
from sqlalchemy.orm import DeclarativeBase, sessionmaker

import config


class Base(DeclarativeBase):
    """Declarative base for all ORM models."""
    pass


def _build_url() -> str:
    """Return the database URL, creating the instance directory if needed."""
    url = config.SQLALCHEMY_DATABASE_URI
    if url.startswith("sqlite:///"):
        db_path = url.replace("sqlite:///", "")
        directory = os.path.dirname(db_path)
        if directory:
            os.makedirs(directory, exist_ok=True)
    return url


engine = create_engine(
    _build_url(),
    connect_args={"check_same_thread": False},
    echo=config.DEBUG,
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def _enable_wal(dbapi_conn, connection_record):
    """Enable WAL mode for better concurrent read performance."""
    cursor = dbapi_conn.cursor()
    cursor.execute("PRAGMA journal_mode=WAL")
    cursor.close()


event.listen(engine, "connect", _enable_wal)


def init_db() -> None:
    """Create all tables that do not yet exist, including FTS virtual tables."""
    from models.schemas import (  # noqa: F401
        Article, Category, Author, Tag, MediaAsset, Comment,
        article_tags,
    )
    Base.metadata.create_all(bind=engine)
    _create_fts_tables()


def _create_fts_tables() -> None:
    """Create FTS5 virtual tables for full-text search if they don't exist."""
    with engine.connect() as conn:
        conn.execute(text(
            "CREATE VIRTUAL TABLE IF NOT EXISTS articles_fts USING fts5("
            "title, body, excerpt, meta_description, "
            "content=articles, content_rowid=id"
            ")"
        ))
        conn.commit()


def rebuild_fts_index() -> None:
    """Rebuild the FTS index from the articles table."""
    with engine.connect() as conn:
        conn.execute(text("DELETE FROM articles_fts"))
        conn.execute(text(
            "INSERT INTO articles_fts(rowid, title, body, excerpt, meta_description) "
            "SELECT id, title, body, excerpt, meta_description FROM articles"
        ))
        conn.commit()


def get_db():
    """FastAPI dependency that yields a database session."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
