"""Editorial workflow and SEO scoring engine for NewsForge.

Provides:
- Publish workflow state transitions (draft -> in_review -> published -> archived)
- SEO scoring with real checks on title length, meta description,
  keyword density, slug quality, and body length
"""

from __future__ import annotations

import math
import re
from datetime import datetime, timezone
from typing import Optional

from sqlalchemy.orm import Session

import config
from models.schemas import Article, _generate_slug


# -- Workflow Transitions ---------------------------------------------------

VALID_TRANSITIONS = {
    "draft": ["in_review"],
    "in_review": ["published", "draft"],
    "published": ["archived"],
    "archived": ["draft"],
}


class WorkflowError(Exception):
    """Raised when an invalid workflow transition is attempted."""
    pass


def transition_article(
    db: Session,
    article: Article,
    target_status: str,
) -> Article:
    """Move an article to a new workflow status.

    Raises WorkflowError if the transition is not allowed.
    """
    current = article.status
    allowed = VALID_TRANSITIONS.get(current, [])

    if target_status not in allowed:
        raise WorkflowError(
            f"Cannot transition from '{current}' to '{target_status}'. "
            f"Allowed transitions: {allowed}"
        )

    now = datetime.now(timezone.utc)
    article.status = target_status
    article.updated_at = now

    if target_status == "in_review":
        article.review_started_at = now
    elif target_status == "published":
        article.published_at = now
    elif target_status == "archived":
        article.archived_at = now
    elif target_status == "draft":
        # Reset workflow timestamps when reverting to draft
        article.review_started_at = None

    db.commit()
    db.refresh(article)
    return article


def get_workflow_info(article: Article) -> dict:
    """Return workflow metadata for an article."""
    current = article.status
    allowed = VALID_TRANSITIONS.get(current, [])
    return {
        "current_status": current,
        "current_label": config.WORKFLOW_LABELS.get(current, current),
        "allowed_transitions": allowed,
        "transition_labels": {
            s: config.WORKFLOW_LABELS.get(s, s) for s in allowed
        },
        "published_at": (
            article.published_at.isoformat() if article.published_at else None
        ),
        "review_started_at": (
            article.review_started_at.isoformat() if article.review_started_at else None
        ),
        "archived_at": (
            article.archived_at.isoformat() if article.archived_at else None
        ),
    }


# -- SEO Scoring Engine -----------------------------------------------------

def compute_seo_score(
    title: str,
    meta_description: str,
    body: str,
    slug: str,
    focus_keyword: Optional[str] = None,
) -> dict:
    """Compute a comprehensive SEO score for an article.

    Returns a dict with overall_score (0-100), individual component
    scores, and human-readable details/recommendations.
    """
    details = {}
    scores = {}

    # 1. Title score (0-100)
    title_len = len(title)
    if title_len == 0:
        scores["title"] = 0.0
        details["title"] = "Title is missing."
    elif title_len < config.SEO_TITLE_MIN_LENGTH:
        scores["title"] = 30.0
        details["title"] = (
            f"Title is too short ({title_len} chars). "
            f"Aim for {config.SEO_TITLE_OPTIMAL_MIN}-{config.SEO_TITLE_OPTIMAL_MAX} characters."
        )
    elif title_len > config.SEO_TITLE_MAX_LENGTH:
        scores["title"] = 50.0
        details["title"] = (
            f"Title is too long ({title_len} chars). "
            f"Keep under {config.SEO_TITLE_MAX_LENGTH} characters."
        )
    elif config.SEO_TITLE_OPTIMAL_MIN <= title_len <= config.SEO_TITLE_OPTIMAL_MAX:
        scores["title"] = 100.0
        details["title"] = f"Title length is optimal ({title_len} chars)."
    else:
        scores["title"] = 75.0
        details["title"] = (
            f"Title length is acceptable ({title_len} chars). "
            f"Optimal: {config.SEO_TITLE_OPTIMAL_MIN}-{config.SEO_TITLE_OPTIMAL_MAX} chars."
        )

    # 2. Meta description score (0-100)
    meta_len = len(meta_description)
    if meta_len == 0:
        scores["meta_description"] = 0.0
        details["meta_description"] = "Meta description is missing."
    elif meta_len < config.SEO_META_DESC_MIN_LENGTH:
        scores["meta_description"] = 30.0
        details["meta_description"] = (
            f"Meta description is too short ({meta_len} chars). "
            f"Aim for {config.SEO_META_DESC_OPTIMAL_MIN}-{config.SEO_META_DESC_OPTIMAL_MAX} characters."
        )
    elif meta_len > config.SEO_META_DESC_MAX_LENGTH:
        scores["meta_description"] = 50.0
        details["meta_description"] = (
            f"Meta description is too long ({meta_len} chars). "
            f"Keep under {config.SEO_META_DESC_MAX_LENGTH} characters."
        )
    elif config.SEO_META_DESC_OPTIMAL_MIN <= meta_len <= config.SEO_META_DESC_OPTIMAL_MAX:
        scores["meta_description"] = 100.0
        details["meta_description"] = f"Meta description length is optimal ({meta_len} chars)."
    else:
        scores["meta_description"] = 75.0
        details["meta_description"] = (
            f"Meta description length is acceptable ({meta_len} chars)."
        )

    # 3. Body score (0-100) - based on word count
    words = body.split()
    word_count = len(words)
    if word_count == 0:
        scores["body"] = 0.0
        details["body"] = "Article body is empty."
    elif word_count < 100:
        scores["body"] = 20.0
        details["body"] = (
            f"Body is very short ({word_count} words). "
            f"Aim for at least {config.SEO_BODY_MIN_WORDS} words."
        )
    elif word_count < config.SEO_BODY_MIN_WORDS:
        ratio = word_count / config.SEO_BODY_MIN_WORDS
        scores["body"] = min(70.0, 30.0 + ratio * 40.0)
        details["body"] = (
            f"Body has {word_count} words. "
            f"Aim for at least {config.SEO_BODY_MIN_WORDS} words for better SEO."
        )
    elif word_count < 600:
        scores["body"] = 80.0
        details["body"] = f"Body has {word_count} words. Good length."
    else:
        scores["body"] = 100.0
        details["body"] = f"Body has {word_count} words. Excellent length for SEO."

    # 4. Slug score (0-100)
    slug_len = len(slug)
    if slug_len == 0:
        scores["slug"] = 0.0
        details["slug"] = "Slug is missing."
    else:
        # Check slug quality
        slug_issues = []
        slug_score = 100.0

        if slug_len > config.SEO_SLUG_MAX_LENGTH:
            slug_score -= 30.0
            slug_issues.append(f"too long ({slug_len} chars)")

        if re.search(r"[A-Z]", slug):
            slug_score -= 20.0
            slug_issues.append("contains uppercase characters")

        if re.search(r"[^a-z0-9-]", slug):
            slug_score -= 20.0
            slug_issues.append("contains special characters")

        if "--" in slug:
            slug_score -= 10.0
            slug_issues.append("contains consecutive hyphens")

        word_parts = [p for p in slug.split("-") if p]
        if len(word_parts) < 2:
            slug_score -= 15.0
            slug_issues.append("too few words")
        elif len(word_parts) > 8:
            slug_score -= 10.0
            slug_issues.append("too many words")

        scores["slug"] = max(0.0, slug_score)
        if slug_issues:
            details["slug"] = "Slug issues: " + ", ".join(slug_issues) + "."
        else:
            details["slug"] = "Slug is well-formatted."

    # 5. Keyword density score (0-100)
    if focus_keyword and word_count > 0:
        keyword_lower = focus_keyword.lower()
        body_lower = body.lower()
        keyword_occurrences = body_lower.count(keyword_lower)
        density = keyword_occurrences / word_count

        if density == 0:
            scores["keyword_density"] = 0.0
            details["keyword_density"] = (
                f"Focus keyword \'{focus_keyword}\' not found in body."
            )
        elif density < config.SEO_KEYWORD_DENSITY_MIN:
            scores["keyword_density"] = 40.0
            details["keyword_density"] = (
                f"Keyword density is low ({density:.2%}). "
                f"Aim for {config.SEO_KEYWORD_DENSITY_MIN:.0%}-{config.SEO_KEYWORD_DENSITY_MAX:.0%}."
            )
        elif density > config.SEO_KEYWORD_DENSITY_MAX:
            scores["keyword_density"] = 40.0
            details["keyword_density"] = (
                f"Keyword density is too high ({density:.2%}). "
                f"This may appear as keyword stuffing."
            )
        else:
            scores["keyword_density"] = 100.0
            details["keyword_density"] = (
                f"Keyword density is optimal ({density:.2%})."
            )

        # Check if keyword appears in title
        if keyword_lower in title.lower():
            scores["keyword_density"] = min(100.0, scores["keyword_density"] + 15.0)
            details["keyword_in_title"] = "Focus keyword found in title."
        else:
            details["keyword_in_title"] = "Focus keyword not found in title."

        # Check if keyword appears in meta description
        if keyword_lower in meta_description.lower():
            details["keyword_in_meta"] = "Focus keyword found in meta description."
        else:
            details["keyword_in_meta"] = "Focus keyword not found in meta description."
    else:
        scores["keyword_density"] = 50.0
        details["keyword_density"] = "No focus keyword set. Consider adding one."

    # Compute overall score (weighted average)
    weights = {
        "title": 0.25,
        "meta_description": 0.20,
        "body": 0.25,
        "slug": 0.15,
        "keyword_density": 0.15,
    }
    overall = sum(scores[k] * weights[k] for k in weights if k in scores)
    overall = round(min(100.0, max(0.0, overall)), 1)

    return {
        "overall_score": overall,
        "title_score": round(scores.get("title", 0), 1),
        "meta_description_score": round(scores.get("meta_description", 0), 1),
        "body_score": round(scores.get("body", 0), 1),
        "slug_score": round(scores.get("slug", 0), 1),
        "keyword_density_score": round(scores.get("keyword_density", 0), 1),
        "details": details,
    }


def update_article_seo_score(db: Session, article: Article) -> dict:
    """Recompute and persist the SEO score for an article."""
    # Extract a focus keyword from the title (first significant word > 3 chars)
    title_words = [w for w in article.title.split() if len(w) > 3]
    focus_keyword = title_words[0] if title_words else None

    result = compute_seo_score(
        title=article.title,
        meta_description=article.meta_description or "",
        body=article.body or "",
        slug=article.slug or "",
        focus_keyword=focus_keyword,
    )
    article.seo_score = result["overall_score"]
    db.commit()
    return result
