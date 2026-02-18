"""REST API routes for NewsForge CMS.

Provides CRUD for articles, categories, authors, tags, comments, and
media assets.  Includes editorial workflow transitions, search, trending
articles, related content, and dashboard statistics.
"""

from __future__ import annotations

from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import desc, func
from sqlalchemy.orm import Session

import config
from models.database import get_db
from models.schemas import (
    Article, Category, Author, Tag, MediaAsset, Comment,
    article_tags,
    ArticleCreate, ArticleUpdate, ArticleResponse,
    CategoryCreate, CategoryResponse,
    AuthorCreate, AuthorResponse,
    TagCreate, TagResponse,
    CommentCreate, CommentResponse,
    MediaAssetCreate, MediaAssetResponse,
    SEOScoreResponse, DashboardResponse,
    _generate_slug,
)
from services.editorial import (
    transition_article, get_workflow_info,
    compute_seo_score, update_article_seo_score,
    WorkflowError,
)
from services.search import (
    fulltext_search, get_trending_articles,
    get_related_articles, index_article_fts,
    get_dashboard_stats,
)

router = APIRouter(prefix="/api", tags=["api"])


# -- Helper -----------------------------------------------------------------

def _article_response(article: Article, db: Session) -> dict:
    """Build a response dict for an article."""
    seo = compute_seo_score(
        title=article.title,
        meta_description=article.meta_description or "",
        body=article.body or "",
        slug=article.slug or "",
    )
    return {
        "id": article.id,
        "title": article.title,
        "slug": article.slug,
        "body": article.body,
        "excerpt": article.excerpt,
        "featured_image_url": article.featured_image_url,
        "meta_description": article.meta_description,
        "status": article.status,
        "seo_score": article.seo_score,
        "view_count": article.view_count,
        "category_id": article.category_id,
        "author_id": article.author_id,
        "created_at": article.created_at.isoformat() if article.created_at else None,
        "updated_at": article.updated_at.isoformat() if article.updated_at else None,
        "published_at": article.published_at.isoformat() if article.published_at else None,
        "category_name": article.category.name if article.category else None,
        "author_name": article.author.name if article.author else None,
        "tag_names": [t.name for t in article.tags],
        "seo_details": seo,
    }


# -- Articles ---------------------------------------------------------------

@router.get("/articles")
def list_articles(
    status: str | None = None,
    category_id: int | None = None,
    author_id: int | None = None,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    sort: str = "newest",
    db: Session = Depends(get_db),
):
    """List articles with optional filters and pagination."""
    q = db.query(Article)
    if status:
        q = q.filter(Article.status == status)
    if category_id:
        q = q.filter(Article.category_id == category_id)
    if author_id:
        q = q.filter(Article.author_id == author_id)

    total = q.count()

    if sort == "oldest":
        q = q.order_by(Article.created_at)
    elif sort == "views":
        q = q.order_by(desc(Article.view_count))
    elif sort == "seo":
        q = q.order_by(desc(Article.seo_score))
    else:
        q = q.order_by(desc(Article.created_at))

    offset = (page - 1) * page_size
    articles = q.offset(offset).limit(page_size).all()

    return {
        "articles": [_article_response(a, db) for a in articles],
        "total": total,
        "page": page,
        "page_size": page_size,
        "total_pages": max(1, (total + page_size - 1) // page_size),
    }


@router.post("/articles", status_code=201)
def create_article(
    payload: ArticleCreate,
    db: Session = Depends(get_db),
):
    """Create a new article in draft status."""
    slug = _generate_slug(payload.title)
    # Ensure unique slug
    existing = db.query(Article).filter(Article.slug == slug).first()
    counter = 1
    base_slug = slug
    while existing:
        slug = f"{base_slug}-{counter}"
        existing = db.query(Article).filter(Article.slug == slug).first()
        counter += 1

    article = Article(
        title=payload.title,
        slug=slug,
        body=payload.body,
        excerpt=payload.excerpt,
        featured_image_url=payload.featured_image_url,
        meta_description=payload.meta_description,
        status="draft",
        category_id=payload.category_id,
        author_id=payload.author_id,
    )

    # Attach tags
    if payload.tag_ids:
        tags = db.query(Tag).filter(Tag.id.in_(payload.tag_ids)).all()
        article.tags = tags

    db.add(article)
    db.commit()
    db.refresh(article)

    # Compute SEO score
    update_article_seo_score(db, article)

    # Index in FTS
    index_article_fts(db, article)

    return _article_response(article, db)


@router.get("/articles/{article_id}")
def get_article(article_id: int, db: Session = Depends(get_db)):
    """Get a single article by ID. Increments view count."""
    article = db.query(Article).get(article_id)
    if not article:
        raise HTTPException(status_code=404, detail="Article not found")

    article.view_count += 1
    db.commit()

    return _article_response(article, db)


@router.put("/articles/{article_id}")
def update_article(
    article_id: int,
    payload: ArticleUpdate,
    db: Session = Depends(get_db),
):
    """Update an existing article."""
    article = db.query(Article).get(article_id)
    if not article:
        raise HTTPException(status_code=404, detail="Article not found")

    if payload.title is not None:
        article.title = payload.title
        article.slug = _generate_slug(payload.title)
    if payload.body is not None:
        article.body = payload.body
    if payload.excerpt is not None:
        article.excerpt = payload.excerpt
    if payload.featured_image_url is not None:
        article.featured_image_url = payload.featured_image_url
    if payload.meta_description is not None:
        article.meta_description = payload.meta_description
    if payload.category_id is not None:
        article.category_id = payload.category_id
    if payload.author_id is not None:
        article.author_id = payload.author_id
    if payload.tag_ids is not None:
        tags = db.query(Tag).filter(Tag.id.in_(payload.tag_ids)).all()
        article.tags = tags

    article.updated_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(article)

    update_article_seo_score(db, article)
    index_article_fts(db, article)

    return _article_response(article, db)


@router.delete("/articles/{article_id}")
def delete_article(article_id: int, db: Session = Depends(get_db)):
    """Delete an article."""
    article = db.query(Article).get(article_id)
    if not article:
        raise HTTPException(status_code=404, detail="Article not found")
    db.delete(article)
    db.commit()
    return {"deleted": True, "id": article_id}


# -- Workflow ---------------------------------------------------------------

@router.post("/articles/{article_id}/transition")
def transition_article_status(
    article_id: int,
    target_status: str = Query(...),
    db: Session = Depends(get_db),
):
    """Transition an article to a new workflow status."""
    article = db.query(Article).get(article_id)
    if not article:
        raise HTTPException(status_code=404, detail="Article not found")

    try:
        article = transition_article(db, article, target_status)
    except WorkflowError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    return {
        "id": article.id,
        "status": article.status,
        "workflow": get_workflow_info(article),
    }


@router.get("/articles/{article_id}/workflow")
def get_article_workflow(article_id: int, db: Session = Depends(get_db)):
    """Get workflow information for an article."""
    article = db.query(Article).get(article_id)
    if not article:
        raise HTTPException(status_code=404, detail="Article not found")
    return get_workflow_info(article)


# -- SEO -------------------------------------------------------------------

@router.get("/articles/{article_id}/seo")
def get_article_seo(article_id: int, db: Session = Depends(get_db)):
    """Get SEO analysis for an article."""
    article = db.query(Article).get(article_id)
    if not article:
        raise HTTPException(status_code=404, detail="Article not found")

    return update_article_seo_score(db, article)


@router.post("/seo/preview")
def preview_seo_score(
    title: str = "",
    meta_description: str = "",
    body: str = "",
    slug: str = "",
    focus_keyword: str | None = None,
):
    """Preview SEO score without saving."""
    return compute_seo_score(
        title=title,
        meta_description=meta_description,
        body=body,
        slug=slug,
        focus_keyword=focus_keyword,
    )


# -- Search -----------------------------------------------------------------

@router.get("/search")
def search_articles(
    q: str = Query("", description="Search query"),
    status: str | None = None,
    category_id: int | None = None,
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
):
    """Full-text search across articles."""
    return fulltext_search(db, q, status, category_id, limit, offset)


@router.get("/trending")
def trending_articles(
    limit: int = Query(10, ge=1, le=50),
    days: int = Query(7, ge=1, le=90),
    db: Session = Depends(get_db),
):
    """Get trending articles by view count."""
    return get_trending_articles(db, limit, days)


@router.get("/articles/{article_id}/related")
def related_articles(
    article_id: int,
    limit: int = Query(5, ge=1, le=20),
    db: Session = Depends(get_db),
):
    """Get articles related to the given article."""
    return get_related_articles(db, article_id, limit)


# -- Categories -------------------------------------------------------------

@router.get("/categories")
def list_categories(db: Session = Depends(get_db)):
    """List all categories."""
    categories = (
        db.query(Category)
        .filter(Category.is_active.is_(True))
        .order_by(Category.sort_order, Category.name)
        .all()
    )
    results = []
    for cat in categories:
        article_count = (
            db.query(func.count(Article.id))
            .filter(Article.category_id == cat.id)
            .scalar()
            or 0
        )
        results.append({
            "id": cat.id,
            "name": cat.name,
            "slug": cat.slug,
            "description": cat.description,
            "parent_id": cat.parent_id,
            "sort_order": cat.sort_order,
            "is_active": cat.is_active,
            "article_count": article_count,
        })
    return results


@router.post("/categories", status_code=201)
def create_category(payload: CategoryCreate, db: Session = Depends(get_db)):
    """Create a new category."""
    slug = _generate_slug(payload.name)
    existing = db.query(Category).filter(Category.slug == slug).first()
    if existing:
        raise HTTPException(status_code=409, detail="Category with this name already exists")

    cat = Category(
        name=payload.name,
        slug=slug,
        description=payload.description,
        parent_id=payload.parent_id,
        sort_order=payload.sort_order,
    )
    db.add(cat)
    db.commit()
    db.refresh(cat)
    return {
        "id": cat.id,
        "name": cat.name,
        "slug": cat.slug,
        "description": cat.description,
        "parent_id": cat.parent_id,
        "sort_order": cat.sort_order,
        "is_active": cat.is_active,
        "article_count": 0,
    }


@router.put("/categories/{category_id}")
def update_category(
    category_id: int,
    payload: CategoryCreate,
    db: Session = Depends(get_db),
):
    """Update a category."""
    cat = db.query(Category).get(category_id)
    if not cat:
        raise HTTPException(status_code=404, detail="Category not found")
    cat.name = payload.name
    cat.slug = _generate_slug(payload.name)
    cat.description = payload.description
    cat.parent_id = payload.parent_id
    cat.sort_order = payload.sort_order
    db.commit()
    db.refresh(cat)
    article_count = (
        db.query(func.count(Article.id))
        .filter(Article.category_id == cat.id)
        .scalar()
        or 0
    )
    return {
        "id": cat.id,
        "name": cat.name,
        "slug": cat.slug,
        "description": cat.description,
        "parent_id": cat.parent_id,
        "sort_order": cat.sort_order,
        "is_active": cat.is_active,
        "article_count": article_count,
    }


@router.delete("/categories/{category_id}")
def delete_category(category_id: int, db: Session = Depends(get_db)):
    """Soft-delete a category (set inactive)."""
    cat = db.query(Category).get(category_id)
    if not cat:
        raise HTTPException(status_code=404, detail="Category not found")
    cat.is_active = False
    db.commit()
    return {"deleted": True, "id": category_id}


# -- Authors ----------------------------------------------------------------

@router.get("/authors")
def list_authors(db: Session = Depends(get_db)):
    """List all active authors."""
    authors = (
        db.query(Author)
        .filter(Author.is_active.is_(True))
        .order_by(Author.name)
        .all()
    )
    results = []
    for author in authors:
        article_count = (
            db.query(func.count(Article.id))
            .filter(Article.author_id == author.id)
            .scalar()
            or 0
        )
        results.append({
            "id": author.id,
            "name": author.name,
            "email": author.email,
            "bio": author.bio,
            "avatar_url": author.avatar_url,
            "role": author.role,
            "is_active": author.is_active,
            "article_count": article_count,
        })
    return results


@router.post("/authors", status_code=201)
def create_author(payload: AuthorCreate, db: Session = Depends(get_db)):
    """Create a new author profile."""
    existing = db.query(Author).filter(Author.email == payload.email).first()
    if existing:
        raise HTTPException(status_code=409, detail="Author with this email already exists")

    author = Author(
        name=payload.name,
        email=payload.email,
        bio=payload.bio,
        avatar_url=payload.avatar_url,
        role=payload.role,
    )
    db.add(author)
    db.commit()
    db.refresh(author)
    return {
        "id": author.id,
        "name": author.name,
        "email": author.email,
        "bio": author.bio,
        "avatar_url": author.avatar_url,
        "role": author.role,
        "is_active": author.is_active,
        "article_count": 0,
    }


@router.get("/authors/{author_id}")
def get_author(author_id: int, db: Session = Depends(get_db)):
    """Get an author profile with article count."""
    author = db.query(Author).get(author_id)
    if not author:
        raise HTTPException(status_code=404, detail="Author not found")
    article_count = (
        db.query(func.count(Article.id))
        .filter(Article.author_id == author.id)
        .scalar()
        or 0
    )
    return {
        "id": author.id,
        "name": author.name,
        "email": author.email,
        "bio": author.bio,
        "avatar_url": author.avatar_url,
        "role": author.role,
        "is_active": author.is_active,
        "article_count": article_count,
    }


# -- Tags -------------------------------------------------------------------

@router.get("/tags")
def list_tags(db: Session = Depends(get_db)):
    """List all tags with article counts."""
    tags = db.query(Tag).order_by(Tag.name).all()
    results = []
    for tag in tags:
        article_count = (
            db.query(func.count(article_tags.c.article_id))
            .filter(article_tags.c.tag_id == tag.id)
            .scalar()
            or 0
        )
        results.append({
            "id": tag.id,
            "name": tag.name,
            "slug": tag.slug,
            "article_count": article_count,
        })
    return results


@router.post("/tags", status_code=201)
def create_tag(payload: TagCreate, db: Session = Depends(get_db)):
    """Create a new tag."""
    slug = _generate_slug(payload.name)
    existing = db.query(Tag).filter(Tag.slug == slug).first()
    if existing:
        raise HTTPException(status_code=409, detail="Tag already exists")
    tag = Tag(name=payload.name, slug=slug)
    db.add(tag)
    db.commit()
    db.refresh(tag)
    return {"id": tag.id, "name": tag.name, "slug": tag.slug}


@router.delete("/tags/{tag_id}")
def delete_tag(tag_id: int, db: Session = Depends(get_db)):
    """Delete a tag."""
    tag = db.query(Tag).get(tag_id)
    if not tag:
        raise HTTPException(status_code=404, detail="Tag not found")
    db.delete(tag)
    db.commit()
    return {"deleted": True, "id": tag_id}


# -- Comments ---------------------------------------------------------------

@router.get("/articles/{article_id}/comments")
def list_comments(article_id: int, db: Session = Depends(get_db)):
    """List comments for an article."""
    article = db.query(Article).get(article_id)
    if not article:
        raise HTTPException(status_code=404, detail="Article not found")
    comments = (
        db.query(Comment)
        .filter(Comment.article_id == article_id)
        .order_by(desc(Comment.created_at))
        .all()
    )
    return [
        {
            "id": c.id,
            "article_id": c.article_id,
            "author_name": c.author_name,
            "body": c.body,
            "is_approved": c.is_approved,
            "created_at": c.created_at.isoformat() if c.created_at else None,
        }
        for c in comments
    ]


@router.post("/articles/{article_id}/comments", status_code=201)
def create_comment(
    article_id: int,
    payload: CommentCreate,
    db: Session = Depends(get_db),
):
    """Add a comment to an article."""
    article = db.query(Article).get(article_id)
    if not article:
        raise HTTPException(status_code=404, detail="Article not found")
    comment = Comment(
        article_id=article_id,
        author_name=payload.author_name,
        author_email=payload.author_email,
        body=payload.body,
    )
    db.add(comment)
    db.commit()
    db.refresh(comment)
    return {
        "id": comment.id,
        "article_id": comment.article_id,
        "author_name": comment.author_name,
        "body": comment.body,
        "is_approved": comment.is_approved,
        "created_at": comment.created_at.isoformat() if comment.created_at else None,
    }


# -- Media Assets -----------------------------------------------------------

@router.get("/media")
def list_media(db: Session = Depends(get_db)):
    """List all media assets."""
    assets = db.query(MediaAsset).order_by(desc(MediaAsset.created_at)).all()
    return [
        {
            "id": a.id,
            "filename": a.filename,
            "url": a.url,
            "mime_type": a.mime_type,
            "alt_text": a.alt_text,
            "article_id": a.article_id,
        }
        for a in assets
    ]


@router.post("/media", status_code=201)
def create_media_asset(payload: MediaAssetCreate, db: Session = Depends(get_db)):
    """Register a media asset."""
    asset = MediaAsset(
        filename=payload.filename,
        url=payload.url,
        mime_type=payload.mime_type,
        alt_text=payload.alt_text,
        file_size=payload.file_size,
        width=payload.width,
        height=payload.height,
        article_id=payload.article_id,
    )
    db.add(asset)
    db.commit()
    db.refresh(asset)
    return {
        "id": asset.id,
        "filename": asset.filename,
        "url": asset.url,
        "mime_type": asset.mime_type,
        "alt_text": asset.alt_text,
        "article_id": asset.article_id,
    }


# -- Dashboard --------------------------------------------------------------

@router.get("/dashboard")
def dashboard(db: Session = Depends(get_db)):
    """Get dashboard statistics."""
    return get_dashboard_stats(db)
