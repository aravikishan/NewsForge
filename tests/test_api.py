"""API endpoint tests for NewsForge."""

import pytest


class TestHealthEndpoint:
    def test_health_check(self, app_client):
        resp = app_client.get("/health")
        assert resp.status_code == 200
        data = resp.json()
        assert data["status"] == "healthy"
        assert data["service"] == "newsforge"

    def test_api_info(self, app_client):
        resp = app_client.get("/api/info")
        assert resp.status_code == 200
        data = resp.json()
        assert data["name"] == "NewsForge"
        assert "SEO scoring" in str(data["features"])


class TestArticleAPI:
    def test_create_article(self, app_client):
        payload = {
            "title": "Test Article for NewsForge CMS",
            "body": "This is the body of the test article. " * 20,
            "excerpt": "A short summary of the test article.",
            "meta_description": "Test article meta description for search engines and social sharing.",
        }
        resp = app_client.post("/api/articles", json=payload)
        assert resp.status_code == 201
        data = resp.json()
        assert data["title"] == "Test Article for NewsForge CMS"
        assert data["status"] == "draft"
        assert data["slug"] is not None
        assert data["seo_score"] >= 0

    def test_list_articles(self, app_client):
        app_client.post("/api/articles", json={
            "title": "List Test Article Number One",
            "body": "Body content here",
        })
        resp = app_client.get("/api/articles")
        assert resp.status_code == 200
        data = resp.json()
        assert "articles" in data
        assert data["total"] >= 1

    def test_get_article_not_found(self, app_client):
        resp = app_client.get("/api/articles/99999")
        assert resp.status_code == 404

    def test_update_article(self, app_client):
        create_resp = app_client.post("/api/articles", json={
            "title": "Original Title Article Here",
            "body": "Original body content for updating",
        })
        article_id = create_resp.json()["id"]
        resp = app_client.put(f"/api/articles/{article_id}", json={
            "title": "Updated Title for the Article",
        })
        assert resp.status_code == 200
        assert resp.json()["title"] == "Updated Title for the Article"

    def test_delete_article(self, app_client):
        create_resp = app_client.post("/api/articles", json={
            "title": "Article to Delete from CMS",
        })
        article_id = create_resp.json()["id"]
        resp = app_client.delete(f"/api/articles/{article_id}")
        assert resp.status_code == 200
        assert resp.json()["deleted"] is True


class TestWorkflowAPI:
    def test_transition_draft_to_review(self, app_client):
        create_resp = app_client.post("/api/articles", json={
            "title": "Workflow Test Draft to Review",
        })
        article_id = create_resp.json()["id"]
        resp = app_client.post(
            f"/api/articles/{article_id}/transition?target_status=in_review",
        )
        assert resp.status_code == 200
        assert resp.json()["status"] == "in_review"

    def test_transition_invalid(self, app_client):
        create_resp = app_client.post("/api/articles", json={
            "title": "Invalid Transition Test Article",
        })
        article_id = create_resp.json()["id"]
        resp = app_client.post(
            f"/api/articles/{article_id}/transition?target_status=published",
        )
        assert resp.status_code == 400

    def test_full_workflow_cycle(self, app_client):
        create_resp = app_client.post("/api/articles", json={
            "title": "Full Workflow Cycle Test Article",
        })
        aid = create_resp.json()["id"]
        # draft -> in_review
        resp = app_client.post(f"/api/articles/{aid}/transition?target_status=in_review")
        assert resp.json()["status"] == "in_review"
        # in_review -> published
        resp = app_client.post(f"/api/articles/{aid}/transition?target_status=published")
        assert resp.json()["status"] == "published"
        # published -> archived
        resp = app_client.post(f"/api/articles/{aid}/transition?target_status=archived")
        assert resp.json()["status"] == "archived"
        # archived -> draft
        resp = app_client.post(f"/api/articles/{aid}/transition?target_status=draft")
        assert resp.json()["status"] == "draft"


class TestCategoryAPI:
    def test_create_category(self, app_client):
        resp = app_client.post("/api/categories", json={
            "name": "Politics",
            "description": "Political news and analysis",
        })
        assert resp.status_code == 201
        assert resp.json()["name"] == "Politics"
        assert resp.json()["slug"] == "politics"

    def test_list_categories(self, app_client):
        app_client.post("/api/categories", json={"name": "Sports"})
        resp = app_client.get("/api/categories")
        assert resp.status_code == 200
        assert isinstance(resp.json(), list)


class TestAuthorAPI:
    def test_create_author(self, app_client):
        resp = app_client.post("/api/authors", json={
            "name": "Rajesh Kumar",
            "email": "rajesh@newsforge.test",
            "bio": "Senior reporter covering technology",
            "role": "reporter",
        })
        assert resp.status_code == 201
        assert resp.json()["name"] == "Rajesh Kumar"

    def test_duplicate_author_email(self, app_client):
        app_client.post("/api/authors", json={
            "name": "Author One",
            "email": "dupe@newsforge.test",
        })
        resp = app_client.post("/api/authors", json={
            "name": "Author Two",
            "email": "dupe@newsforge.test",
        })
        assert resp.status_code == 409


class TestDashboard:
    def test_dashboard_returns_stats(self, app_client):
        resp = app_client.get("/api/dashboard")
        assert resp.status_code == 200
        data = resp.json()
        assert "total_articles" in data
        assert "articles_by_status" in data
        assert "recent_articles" in data
        assert "top_authors" in data
        assert "category_distribution" in data
