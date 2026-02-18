"""NewsForge -- Digital Publishing CMS Platform.

FastAPI application entry point. Run with:
    uvicorn app:app --host 0.0.0.0 --port 8014
"""

from __future__ import annotations

import json
import logging
import os

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

import config
from models.database import init_db, rebuild_fts_index, SessionLocal
from routes.api import router as api_router
from routes.views import router as views_router

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)


def seed_database() -> int:
    """Load seed data into the database if it is empty."""
    from models.schemas import (
        Article, Category, Author, Tag, _generate_slug,
    )
    from services.editorial import update_article_seo_score

    db = SessionLocal()
    try:
        if db.query(Article).first() is not None:
            return 0

        seed_path = os.path.join(os.path.dirname(__file__), "seed_data", "data.json")
        if not os.path.exists(seed_path):
            return 0

        with open(seed_path, "r", encoding="utf-8") as fh:
            data = json.load(fh)

        # Create authors
        author_map = {}
        for author_data in data.get("authors", []):
            author = Author(
                name=author_data["name"],
                email=author_data["email"],
                bio=author_data.get("bio", ""),
                role=author_data.get("role", "contributor"),
            )
            db.add(author)
            db.flush()
            author_map[author_data["name"]] = author.id

        # Create categories
        cat_map = {}
        for cat_data in data.get("categories", []):
            cat = Category(
                name=cat_data["name"],
                slug=_generate_slug(cat_data["name"]),
                description=cat_data.get("description", ""),
            )
            db.add(cat)
            db.flush()
            cat_map[cat_data["name"]] = cat.id

        # Create tags
        tag_map = {}
        for tag_data in data.get("tags", []):
            tag_name = tag_data if isinstance(tag_data, str) else tag_data["name"]
            tag = Tag(
                name=tag_name,
                slug=_generate_slug(tag_name),
            )
            db.add(tag)
            db.flush()
            tag_map[tag_name] = tag.id

        # Create articles
        count = 0
        for article_data in data.get("articles", []):
            slug = _generate_slug(article_data["title"])
            existing = db.query(Article).filter(Article.slug == slug).first()
            if existing:
                slug = f"{slug}-{count}"

            article = Article(
                title=article_data["title"],
                slug=slug,
                body=article_data.get("body", ""),
                excerpt=article_data.get("excerpt", ""),
                meta_description=article_data.get("meta_description", ""),
                featured_image_url=article_data.get("featured_image_url", ""),
                status=article_data.get("status", "published"),
                view_count=article_data.get("view_count", 0),
                category_id=cat_map.get(article_data.get("category")),
                author_id=author_map.get(article_data.get("author")),
            )

            # Attach tags
            tag_names = article_data.get("tags", [])
            tags = db.query(Tag).filter(Tag.name.in_(tag_names)).all()
            article.tags = tags

            db.add(article)
            db.flush()
            update_article_seo_score(db, article)
            count += 1

        db.commit()
        return count

    except Exception as exc:
        db.rollback()
        logger.warning("Could not seed database: %s", exc)
        return 0
    finally:
        db.close()


# ── Application factory ──────────────────────────────────────────────────

app = FastAPI(
    title="NewsForge",
    description=(
        "Digital Publishing CMS Platform with editorial workflow, "
        "SEO scoring, and full-text search."
    ),
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
)

# ── Static files ─────────────────────────────────────────────────────────

frontend_dir = os.path.join(os.path.dirname(__file__), "frontend")
static_dir = os.path.join(frontend_dir, "static")
os.makedirs(static_dir, exist_ok=True)
app.mount("/static", StaticFiles(directory=static_dir), name="static")

# ── Routers ──────────────────────────────────────────────────────────────

app.include_router(api_router)
app.include_router(views_router)


# ── Startup ──────────────────────────────────────────────────────────────


@app.on_event("startup")
def on_startup() -> None:
    """Initialize the database and seed sample data on first run."""
    init_db()
    seeded = seed_database()
    if seeded:
        logger.info("Seeded database with %d sample articles", seeded)
        rebuild_fts_index()
        logger.info("Rebuilt FTS search index")


# ── Health check ─────────────────────────────────────────────────────────


@app.get("/health", tags=["system"])
def health_check():
    """Health check endpoint."""
    return {"status": "healthy", "service": "newsforge", "version": "1.0.0"}


@app.get("/api/info", tags=["system"])
def api_info():
    """Return application metadata."""
    return {
        "name": "NewsForge",
        "version": "1.0.0",
        "description": "Digital Publishing CMS Platform",
        "port": config.PORT,
        "features": [
            "Article management with editorial workflow",
            "SEO scoring and optimization",
            "Full-text search (SQLite FTS5)",
            "Trending and related articles",
            "Category and tag management",
            "Author profiles",
            "Dashboard analytics",
        ],
    }
