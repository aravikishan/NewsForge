"""Pytest fixtures for NewsForge tests."""

import os
import sys
import json
import pytest

# Ensure the project root is on sys.path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

# Override config before importing anything else
os.environ["DATABASE_URL"] = "sqlite:///test_newsforge.db"

import config
config.TESTING = True
config.SQLALCHEMY_DATABASE_URI = "sqlite:///test_newsforge.db"

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from models.database import Base
from models.schemas import (
    Article, Category, Author, Tag, MediaAsset, Comment,
    article_tags, _generate_slug,
)


@pytest.fixture(scope="function")
def db_session():
    """Create a fresh in-memory database session for each test."""
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
    )
    Base.metadata.create_all(bind=engine)
    Session = sessionmaker(bind=engine)
    session = Session()
    yield session
    session.close()


@pytest.fixture
def sample_category(db_session):
    """Create and return a sample category."""
    cat = Category(
        name="Technology",
        slug="technology",
        description="Tech news and updates",
    )
    db_session.add(cat)
    db_session.commit()
    return cat


@pytest.fixture
def sample_author(db_session):
    """Create and return a sample author."""
    author = Author(
        name="Jane Editor",
        email="jane@newsforge.test",
        bio="Senior Editor at NewsForge",
        role="editor",
    )
    db_session.add(author)
    db_session.commit()
    return author


@pytest.fixture
def sample_tags(db_session):
    """Create and return sample tags."""
    tags = []
    for name in ["Python", "FastAPI", "SQLite", "Web Development"]:
        tag = Tag(name=name, slug=_generate_slug(name))
        db_session.add(tag)
        tags.append(tag)
    db_session.commit()
    return tags


@pytest.fixture
def sample_article(db_session, sample_category, sample_author, sample_tags):
    """Create and return a sample article with category, author, and tags."""
    article = Article(
        title="Introduction to Modern Web Development with Python",
        slug="introduction-to-modern-web-development-with-python",
        body=(
            "Python has become one of the most popular programming languages "
            "for web development. With frameworks like FastAPI and Flask, "
            "developers can build high-performance web applications quickly. "
            "This article explores the key concepts and best practices for "
            "modern web development using Python. We will cover routing, "
            "database integration, testing strategies, deployment options, "
            "and performance optimization techniques that every developer "
            "should know. Python continues to evolve with new features and "
            "improvements that make it an excellent choice for both beginners "
            "and experienced developers alike."
        ),
        excerpt="A comprehensive guide to building web apps with Python.",
        meta_description=(
            "Learn how to build modern web applications with Python using "
            "FastAPI and Flask. Complete guide with best practices."
        ),
        status="draft",
        view_count=42,
        category_id=sample_category.id,
        author_id=sample_author.id,
    )
    article.tags = sample_tags[:2]
    db_session.add(article)
    db_session.commit()
    return article


@pytest.fixture
def published_article(db_session, sample_category, sample_author):
    """Create a published article."""
    from datetime import datetime, timezone
    article = Article(
        title="Breaking News: Major Tech Conference Announced",
        slug="breaking-news-major-tech-conference-announced",
        body="A major technology conference has been announced " * 30,
        excerpt="Big news from the tech world.",
        meta_description="Major technology conference announced for next year.",
        status="published",
        view_count=150,
        category_id=sample_category.id,
        author_id=sample_author.id,
        published_at=datetime.now(timezone.utc),
    )
    db_session.add(article)
    db_session.commit()
    return article


@pytest.fixture
def app_client():
    """Create a TestClient for the FastAPI app."""
    from fastapi.testclient import TestClient
    from models import database
    from sqlalchemy import create_engine as ce
    from sqlalchemy.orm import sessionmaker as sm

    test_engine = ce(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
    )
    Base.metadata.create_all(bind=test_engine)
    TestSession = sm(bind=test_engine)

    def override_get_db():
        session = TestSession()
        try:
            yield session
        finally:
            session.close()

    from app import app
    app.dependency_overrides[database.get_db] = override_get_db

    client = TestClient(app)
    yield client

    app.dependency_overrides.clear()
