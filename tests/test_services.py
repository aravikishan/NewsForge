"""Service layer tests for NewsForge."""

import pytest
from services.editorial import (
    compute_seo_score,
    transition_article,
    get_workflow_info,
    WorkflowError,
    VALID_TRANSITIONS,
)


class TestSEOScoring:
    def test_perfect_title_length(self):
        """Title between 40-55 chars should score 100."""
        result = compute_seo_score(
            title="A" * 45,
            meta_description="X" * 145,
            body="word " * 400,
            slug="good-slug-here",
        )
        assert result["title_score"] == 100.0

    def test_short_title_penalized(self):
        result = compute_seo_score(
            title="Short",
            meta_description="",
            body="",
            slug="short",
        )
        assert result["title_score"] < 50

    def test_empty_meta_description_zero(self):
        result = compute_seo_score(
            title="Some Title Here for Testing",
            meta_description="",
            body="content",
            slug="some-title",
        )
        assert result["meta_description_score"] == 0.0

    def test_optimal_meta_description(self):
        result = compute_seo_score(
            title="Test",
            meta_description="A" * 145,
            body="content",
            slug="test",
        )
        assert result["meta_description_score"] == 100.0

    def test_body_word_count_scoring(self):
        """Long body should score higher."""
        short_result = compute_seo_score(
            title="Test", meta_description="", body="few words", slug="test",
        )
        long_result = compute_seo_score(
            title="Test", meta_description="",
            body="word " * 600, slug="test",
        )
        assert long_result["body_score"] > short_result["body_score"]

    def test_keyword_density_optimal(self):
        """Keyword appearing 1-3% should score well."""
        body_words = ["other"] * 90 + ["python"] * 2
        body = " ".join(body_words)
        result = compute_seo_score(
            title="Python Guide",
            meta_description="Learn Python programming",
            body=body,
            slug="python-guide",
            focus_keyword="python",
        )
        assert result["keyword_density_score"] >= 40

    def test_keyword_not_found(self):
        result = compute_seo_score(
            title="Random Title",
            meta_description="No keyword here",
            body="This body has no focus keyword match at all",
            slug="random-title",
            focus_keyword="zebra",
        )
        assert result["keyword_density_score"] == 0.0

    def test_slug_quality_good(self):
        result = compute_seo_score(
            title="Test",
            meta_description="",
            body="",
            slug="well-formatted-slug",
        )
        assert result["slug_score"] >= 80

    def test_slug_with_uppercase_penalized(self):
        result = compute_seo_score(
            title="Test",
            meta_description="",
            body="",
            slug="Bad-Slug-Here",
        )
        assert result["slug_score"] < 100

    def test_overall_score_bounded(self):
        result = compute_seo_score(
            title="A" * 45,
            meta_description="B" * 145,
            body="word " * 700,
            slug="perfect-seo-slug-here",
        )
        assert 0 <= result["overall_score"] <= 100


class TestWorkflow:
    def test_valid_transitions_defined(self):
        assert "draft" in VALID_TRANSITIONS
        assert "in_review" in VALID_TRANSITIONS["draft"]

    def test_transition_draft_to_review(self, db_session, sample_article):
        assert sample_article.status == "draft"
        result = transition_article(db_session, sample_article, "in_review")
        assert result.status == "in_review"
        assert result.review_started_at is not None

    def test_transition_invalid_raises(self, db_session, sample_article):
        with pytest.raises(WorkflowError):
            transition_article(db_session, sample_article, "published")

    def test_transition_published_sets_timestamp(self, db_session, sample_article):
        transition_article(db_session, sample_article, "in_review")
        transition_article(db_session, sample_article, "published")
        assert sample_article.status == "published"
        assert sample_article.published_at is not None

    def test_workflow_info(self, sample_article):
        info = get_workflow_info(sample_article)
        assert info["current_status"] == "draft"
        assert "in_review" in info["allowed_transitions"]
