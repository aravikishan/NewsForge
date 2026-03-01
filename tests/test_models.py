"""Database model tests for NewsForge."""

import pytest
from models.schemas import (
    Article, Category, Author, Tag, MediaAsset, Comment,
    _generate_slug,
)


class TestSlugGeneration:
    def test_simple_slug(self):
        assert _generate_slug("Hello World") == "hello-world"

    def test_special_characters(self):
        slug = _generate_slug("Breaking: India's GDP Grows 8.5%!")
        assert " " not in slug
        assert slug.islower() or "-" in slug

    def test_long_title_truncated(self):
        title = "This is a very long article title that should be truncated " * 3
        slug = _generate_slug(title)
        assert len(slug) <= 75

    def test_empty_title(self):
        assert _generate_slug("") == ""


class TestArticleModel:
    def test_create_article(self, db_session, sample_category, sample_author):
        article = Article(
            title="Test Article",
            slug="test-article",
            body="Body content",
            status="draft",
            category_id=sample_category.id,
            author_id=sample_author.id,
        )
        db_session.add(article)
        db_session.commit()

        fetched = db_session.query(Article).filter_by(slug="test-article").first()
        assert fetched is not None
        assert fetched.title == "Test Article"
        assert fetched.status == "draft"
        assert fetched.category.name == "Technology"
        assert fetched.author.name == "Jane Editor"

    def test_article_tags(self, sample_article, sample_tags):
        assert len(sample_article.tags) == 2
        tag_names = [t.name for t in sample_article.tags]
        assert "Python" in tag_names

    def test_article_default_view_count(self, db_session):
        article = Article(
            title="Views Test",
            slug="views-test",
        )
        db_session.add(article)
        db_session.commit()
        assert article.view_count == 0


class TestCategoryModel:
    def test_create_category(self, db_session):
        cat = Category(name="Science", slug="science")
        db_session.add(cat)
        db_session.commit()
        assert cat.id is not None

    def test_subcategory(self, db_session, sample_category):
        child = Category(
            name="AI & Machine Learning",
            slug="ai-machine-learning",
            parent_id=sample_category.id,
        )
        db_session.add(child)
        db_session.commit()
        assert child.parent_id == sample_category.id
        assert child.parent.name == "Technology"


class TestAuthorModel:
    def test_create_author(self, db_session):
        author = Author(
            name="Priya Sharma",
            email="priya@newsforge.test",
            role="editor",
        )
        db_session.add(author)
        db_session.commit()
        assert author.id is not None
        assert author.role == "editor"


class TestMediaAssetModel:
    def test_create_media_asset(self, db_session, sample_article):
        asset = MediaAsset(
            filename="hero-image.jpg",
            url="https://images.example.com/hero.jpg",
            mime_type="image/jpeg",
            alt_text="Hero image for article",
            article_id=sample_article.id,
        )
        db_session.add(asset)
        db_session.commit()
        assert asset.id is not None
        assert asset.article.title == sample_article.title
