"""Full-text search, trending articles, and related content for NewsForge.

Uses SQLite FTS5 for full-text search.  Trending is based on view_count
within a configurable time window.  Related articles are found via shared
tags and categories.
"""

from __future__ import annotations

from datetime import datetime, timezone, timedelta
from typing import Optional

from sqlalchemy import text, func, desc
from sqlalchemy.orm import Session

import config
from models.schemas import Article, Tag, Category, article_tags


def fulltext_search(
    db: Session,
    query: str,
    status: Optional[str] = None,
    category_id: Optional[int] = None,
    limit: int = 20,
    offset: int = 0,
) -> dict:
    """Search articles using SQLite FTS5.

    Returns {"results": [...], "total": int, "query": str}.
    """
    if not query or not query.strip():
        return {"results": [], "total": 0, "query": ""}

    sanitized = query.strip()
    # Escape FTS5 special characters
    sanitized = sanitized.replace('"', '""')

    try:
        # Use FTS5 MATCH
        fts_sql = text(
            "SELECT rowid, rank FROM articles_fts "
            "WHERE articles_fts MATCH :query "
            "ORDER BY rank "
            "LIMIT :limit OFFSET :offset"
        )
        with db.get_bind().connect() as conn:
            rows = conn.execute(
                fts_sql,
                {"query": f'"{sanitized}"', "limit": limit, "offset": offset},
            ).fetchall()

        article_ids = [row[0] for row in rows]

        if not article_ids:
            return {"results": [], "total": 0, "query": query}

        # Fetch full article objects
        articles_query = db.query(Article).filter(Article.id.in_(article_ids))
        if status:
            articles_query = articles_query.filter(Article.status == status)
        if category_id:
            articles_query = articles_query.filter(Article.category_id == category_id)

        articles = articles_query.all()

        results = []
        for article in articles:
            results.append(_article_to_search_result(article))

        return {"results": results, "total": len(results), "query": query}

    except Exception:
        # Fallback to LIKE search if FTS is not available
        return _fallback_search(db, sanitized, status, category_id, limit, offset)


def _fallback_search(
    db: Session,
    query: str,
    status: Optional[str],
    category_id: Optional[int],
    limit: int,
    offset: int,
) -> dict:
    """Fallback search using SQL LIKE when FTS5 is not available."""
    pattern = f"%{query}%"
    q = db.query(Article).filter(
        (Article.title.ilike(pattern))
        | (Article.body.ilike(pattern))
        | (Article.excerpt.ilike(pattern))
    )
    if status:
        q = q.filter(Article.status == status)
    if category_id:
        q = q.filter(Article.category_id == category_id)

    total = q.count()
    articles = q.order_by(desc(Article.created_at)).offset(offset).limit(limit).all()

    results = [_article_to_search_result(a) for a in articles]
    return {"results": results, "total": total, "query": query}


def _article_to_search_result(article: Article) -> dict:
    """Convert an Article ORM object to a search result dict."""
    return {
        "id": article.id,
        "title": article.title,
        "slug": article.slug,
        "excerpt": article.excerpt or (article.body[:200] + "..." if article.body and len(article.body) > 200 else article.body or ""),
        "status": article.status,
        "view_count": article.view_count,
        "category_id": article.category_id,
        "author_id": article.author_id,
        "created_at": article.created_at.isoformat() if article.created_at else None,
        "published_at": article.published_at.isoformat() if article.published_at else None,
        "seo_score": article.seo_score,
    }


def get_trending_articles(
    db: Session,
    limit: int = 10,
    days: int = 7,
) -> list[dict]:
    """Return trending articles based on view count.

    Only considers published articles updated within the last *days* days.
    """
    cutoff = datetime.now(timezone.utc) - timedelta(days=days)
    articles = (
        db.query(Article)
        .filter(Article.status == "published")
        .filter(Article.updated_at >= cutoff)
        .order_by(desc(Article.view_count))
        .limit(limit)
        .all()
    )
    return [_article_to_search_result(a) for a in articles]


def get_related_articles(
    db: Session,
    article_id: int,
    limit: int = 5,
) -> list[dict]:
    """Find articles related to the given article by shared tags and category.

    Scoring: +2 for each shared tag, +1 for same category.
    """
    article = db.query(Article).get(article_id)
    if not article:
        return []

    article_tag_ids = [t.id for t in article.tags]

    # Find candidate articles (same category or shared tags, excluding self)
    candidates = (
        db.query(Article)
        .filter(Article.id != article_id)
        .filter(Article.status == "published")
        .all()
    )

    scored = []
    for candidate in candidates:
        score = 0
        # Shared tags
        candidate_tag_ids = [t.id for t in candidate.tags]
        shared_tags = set(article_tag_ids) & set(candidate_tag_ids)
        score += len(shared_tags) * 2

        # Same category
        if candidate.category_id and candidate.category_id == article.category_id:
            score += 1

        if score > 0:
            scored.append((score, candidate))

    # Sort by score descending, then by view_count
    scored.sort(key=lambda x: (x[0], x[1].view_count), reverse=True)
    top = scored[:limit]

    return [_article_to_search_result(c) for _, c in top]


def index_article_fts(db: Session, article: Article) -> None:
    """Insert or update an article in the FTS5 index."""
    try:
        with db.get_bind().connect() as conn:
            # Delete existing entry
            conn.execute(
                text("DELETE FROM articles_fts WHERE rowid = :id"),
                {"id": article.id},
            )
            # Insert updated entry
            conn.execute(
                text(
                    "INSERT INTO articles_fts(rowid, title, body, excerpt, meta_description) "
                    "VALUES (:id, :title, :body, :excerpt, :meta)"
                ),
                {
                    "id": article.id,
                    "title": article.title or "",
                    "body": article.body or "",
                    "excerpt": article.excerpt or "",
                    "meta": article.meta_description or "",
                },
            )
            conn.commit()
    except Exception:
        # FTS index update is best-effort; search falls back to LIKE
        pass


def get_dashboard_stats(db: Session) -> dict:
    """Compute dashboard statistics."""
    total = db.query(func.count(Article.id)).scalar() or 0
    total_views = db.query(func.coalesce(func.sum(Article.view_count), 0)).scalar()

    # Articles by status
    status_counts = {}
    for status in config.WORKFLOW_STATUSES:
        count = (
            db.query(func.count(Article.id))
            .filter(Article.status == status)
            .scalar()
            or 0
        )
        status_counts[status] = count

    # Recent articles (last 10)
    recent = (
        db.query(Article)
        .order_by(desc(Article.updated_at))
        .limit(10)
        .all()
    )
    recent_list = [_article_to_search_result(a) for a in recent]

    # Top authors by article count
    from models.schemas import Author
    authors = db.query(Author).filter(Author.is_active.is_(True)).all()
    top_authors = []
    for author in authors:
        article_count = (
            db.query(func.count(Article.id))
            .filter(Article.author_id == author.id)
            .scalar()
            or 0
        )
        if article_count > 0:
            top_authors.append({
                "id": author.id,
                "name": author.name,
                "email": author.email,
                "role": author.role,
                "article_count": article_count,
            })
    top_authors.sort(key=lambda x: x["article_count"], reverse=True)
    top_authors = top_authors[:10]

    # Category distribution
    categories = db.query(Category).filter(Category.is_active.is_(True)).all()
    cat_dist = []
    for cat in categories:
        count = (
            db.query(func.count(Article.id))
            .filter(Article.category_id == cat.id)
            .scalar()
            or 0
        )
        cat_dist.append({
            "id": cat.id,
            "name": cat.name,
            "slug": cat.slug,
            "article_count": count,
        })
    cat_dist.sort(key=lambda x: x["article_count"], reverse=True)

    from models.schemas import Author as AuthorModel
    total_authors = db.query(func.count(AuthorModel.id)).scalar() or 0
    total_categories = db.query(func.count(Category.id)).scalar() or 0
    total_tags = db.query(func.count(Tag.id)).scalar() or 0

    return {
        "total_articles": total,
        "articles_by_status": status_counts,
        "recent_articles": recent_list,
        "top_authors": top_authors,
        "category_distribution": cat_dist,
        "total_views": total_views,
        "total_authors": total_authors,
        "total_categories": total_categories,
        "total_tags": total_tags,
    }
