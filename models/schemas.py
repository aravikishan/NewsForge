"""SQLAlchemy ORM models and Pydantic schemas for NewsForge CMS.

Models: Article, Category, Author, Tag, MediaAsset, Comment
"""

from __future__ import annotations

import re
import uuid
from datetime import datetime, timezone
from typing import Optional

from pydantic import BaseModel, Field
from sqlalchemy import (
    Column, String, Integer, Float, Text, DateTime, ForeignKey,
    Boolean, Table,
)
from sqlalchemy.orm import relationship

from models.database import Base


# -- Helpers ----------------------------------------------------------------

def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _new_id() -> str:
    return uuid.uuid4().hex[:12]


def _generate_slug(title: str) -> str:
    """Generate a URL-friendly slug from a title."""
    slug = title.lower().strip()
    slug = re.sub(r"[^a-z0-9\s-]", "", slug)
    slug = re.sub(r"[\s_]+", "-", slug)
    slug = re.sub(r"-+", "-", slug)
    return slug.strip("-")[:75]


# -- Association Tables -----------------------------------------------------

article_tags = Table(
    "article_tags",
    Base.metadata,
    Column("article_id", Integer, ForeignKey("articles.id"), primary_key=True),
    Column("tag_id", Integer, ForeignKey("tags.id"), primary_key=True),
)


# -- SQLAlchemy ORM Models --------------------------------------------------


class Category(Base):
    __tablename__ = "categories"

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(100), unique=True, nullable=False)
    slug = Column(String(100), unique=True, nullable=False)
    description = Column(Text, default="")
    parent_id = Column(Integer, ForeignKey("categories.id"), nullable=True)
    sort_order = Column(Integer, default=0)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=_utcnow)

    parent = relationship("Category", remote_side=[id], backref="children")
    articles = relationship("Article", back_populates="category")

    def __repr__(self) -> str:
        return f"<Category {self.name}>"


class Author(Base):
    __tablename__ = "authors"

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(200), nullable=False)
    email = Column(String(200), unique=True, nullable=False)
    bio = Column(Text, default="")
    avatar_url = Column(String(500), default="")
    role = Column(String(50), default="contributor")
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=_utcnow)

    articles = relationship("Article", back_populates="author")

    def __repr__(self) -> str:
        return f"<Author {self.name}>"


class Tag(Base):
    __tablename__ = "tags"

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(50), unique=True, nullable=False)
    slug = Column(String(50), unique=True, nullable=False)
    created_at = Column(DateTime, default=_utcnow)

    articles = relationship("Article", secondary=article_tags, back_populates="tags")

    def __repr__(self) -> str:
        return f"<Tag {self.name}>"


class Article(Base):
    __tablename__ = "articles"

    id = Column(Integer, primary_key=True, autoincrement=True)
    title = Column(String(300), nullable=False)
    slug = Column(String(100), unique=True, nullable=False)
    body = Column(Text, default="")
    excerpt = Column(Text, default="")
    featured_image_url = Column(String(500), default="")
    meta_description = Column(String(300), default="")
    status = Column(String(20), default="draft")  # draft, in_review, published, archived
    seo_score = Column(Float, default=0.0)
    view_count = Column(Integer, default=0)
    category_id = Column(Integer, ForeignKey("categories.id"), nullable=True)
    author_id = Column(Integer, ForeignKey("authors.id"), nullable=True)
    created_at = Column(DateTime, default=_utcnow)
    updated_at = Column(DateTime, default=_utcnow, onupdate=_utcnow)
    published_at = Column(DateTime, nullable=True)
    archived_at = Column(DateTime, nullable=True)
    review_started_at = Column(DateTime, nullable=True)

    category = relationship("Category", back_populates="articles")
    author = relationship("Author", back_populates="articles")
    tags = relationship("Tag", secondary=article_tags, back_populates="articles")
    comments = relationship("Comment", back_populates="article", cascade="all, delete-orphan")
    media_assets = relationship("MediaAsset", back_populates="article", cascade="all, delete-orphan")

    def __repr__(self) -> str:
        return f"<Article {self.slug} [{self.status}]>"


class MediaAsset(Base):
    __tablename__ = "media_assets"

    id = Column(Integer, primary_key=True, autoincrement=True)
    filename = Column(String(300), nullable=False)
    url = Column(String(500), nullable=False)
    mime_type = Column(String(100), default="image/jpeg")
    alt_text = Column(String(300), default="")
    file_size = Column(Integer, default=0)
    width = Column(Integer, default=0)
    height = Column(Integer, default=0)
    article_id = Column(Integer, ForeignKey("articles.id"), nullable=True)
    created_at = Column(DateTime, default=_utcnow)

    article = relationship("Article", back_populates="media_assets")

    def __repr__(self) -> str:
        return f"<MediaAsset {self.filename}>"


class Comment(Base):
    __tablename__ = "comments"

    id = Column(Integer, primary_key=True, autoincrement=True)
    article_id = Column(Integer, ForeignKey("articles.id"), nullable=False)
    author_name = Column(String(200), nullable=False)
    author_email = Column(String(200), default="")
    body = Column(Text, nullable=False)
    is_approved = Column(Boolean, default=False)
    created_at = Column(DateTime, default=_utcnow)

    article = relationship("Article", back_populates="comments")

    def __repr__(self) -> str:
        return f"<Comment by {self.author_name}>"


# -- Pydantic Schemas -------------------------------------------------------


class CategoryCreate(BaseModel):
    name: str
    description: str = ""
    parent_id: Optional[int] = None
    sort_order: int = 0

class CategoryResponse(BaseModel):
    id: int
    name: str
    slug: str
    description: str
    parent_id: Optional[int]
    sort_order: int
    is_active: bool
    article_count: int = 0

    model_config = {"from_attributes": True}


class AuthorCreate(BaseModel):
    name: str
    email: str
    bio: str = ""
    avatar_url: str = ""
    role: str = "contributor"

class AuthorResponse(BaseModel):
    id: int
    name: str
    email: str
    bio: str
    avatar_url: str
    role: str
    is_active: bool
    article_count: int = 0

    model_config = {"from_attributes": True}


class TagCreate(BaseModel):
    name: str

class TagResponse(BaseModel):
    id: int
    name: str
    slug: str

    model_config = {"from_attributes": True}


class ArticleCreate(BaseModel):
    title: str
    body: str = ""
    excerpt: str = ""
    featured_image_url: str = ""
    meta_description: str = ""
    category_id: Optional[int] = None
    author_id: Optional[int] = None
    tag_ids: list[int] = Field(default_factory=list)

class ArticleUpdate(BaseModel):
    title: Optional[str] = None
    body: Optional[str] = None
    excerpt: Optional[str] = None
    featured_image_url: Optional[str] = None
    meta_description: Optional[str] = None
    category_id: Optional[int] = None
    author_id: Optional[int] = None
    tag_ids: Optional[list[int]] = None

class ArticleResponse(BaseModel):
    id: int
    title: str
    slug: str
    body: str
    excerpt: str
    featured_image_url: str
    meta_description: str
    status: str
    seo_score: float
    view_count: int
    category_id: Optional[int]
    author_id: Optional[int]
    created_at: Optional[str] = None
    updated_at: Optional[str] = None
    published_at: Optional[str] = None
    category_name: Optional[str] = None
    author_name: Optional[str] = None
    tag_names: list[str] = Field(default_factory=list)
    seo_details: dict = Field(default_factory=dict)

    model_config = {"from_attributes": True}


class CommentCreate(BaseModel):
    author_name: str
    author_email: str = ""
    body: str

class CommentResponse(BaseModel):
    id: int
    article_id: int
    author_name: str
    body: str
    is_approved: bool
    created_at: Optional[str] = None

    model_config = {"from_attributes": True}


class MediaAssetCreate(BaseModel):
    filename: str
    url: str
    mime_type: str = "image/jpeg"
    alt_text: str = ""
    file_size: int = 0
    width: int = 0
    height: int = 0
    article_id: Optional[int] = None

class MediaAssetResponse(BaseModel):
    id: int
    filename: str
    url: str
    mime_type: str
    alt_text: str
    article_id: Optional[int]

    model_config = {"from_attributes": True}


class SEOScoreResponse(BaseModel):
    overall_score: float
    title_score: float
    meta_description_score: float
    body_score: float
    slug_score: float
    keyword_density_score: float
    details: dict = Field(default_factory=dict)


class DashboardResponse(BaseModel):
    total_articles: int
    articles_by_status: dict
    recent_articles: list
    top_authors: list
    category_distribution: list
    total_views: int
    total_authors: int
    total_categories: int
    total_tags: int
