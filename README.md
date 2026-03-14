# NewsForge

[![CI](https://github.com/newsforge/newsforge/actions/workflows/ci.yml/badge.svg)](https://github.com/newsforge/newsforge/actions/workflows/ci.yml)
[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue.svg)](https://www.python.org/downloads/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.109-009688.svg)](https://fastapi.tiangolo.com/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Code style: black](https://img.shields.io/badge/code%20style-black-000000.svg)](https://github.com/psf/black)

> Digital Publishing CMS Platform with editorial workflow, SEO scoring, and full-text search.

---

## Overview

NewsForge is a content management system designed for digital newsrooms and publishing
organizations. It provides a complete editorial workflow, real-time SEO scoring,
full-text search powered by SQLite FTS5, and a modern single-page application frontend
with a clean newspaper-inspired design.

Built with the same architectural patterns used in high-traffic digital publishing
platforms, NewsForge demonstrates CMS design principles including content lifecycle
management, search optimization, and editorial collaboration workflows.

## Features

- **Article Management** -- Full CRUD with rich content fields (title, slug, body, excerpt,
  featured image, meta description)
- **Editorial Workflow** -- Draft -> In Review -> Published -> Archived with timestamps
  and transition validation
- **SEO Scoring Engine** -- Real-time analysis of title length, meta description quality,
  keyword density, slug formatting, and body length
- **Full-Text Search** -- SQLite FTS5-powered search across article title, body, excerpt,
  and meta description
- **Trending Articles** -- View-count-based trending with configurable time windows
- **Related Content** -- Article recommendations based on shared tags and categories
- **Category Management** -- Hierarchical category tree with parent/child relationships
- **Tag System** -- Flexible tagging with article-tag many-to-many relationships
- **Author Profiles** -- Author management with role assignment and article counts
- **Media Assets** -- Media asset registry with metadata tracking
- **Comments** -- Article commenting with moderation support
- **Dashboard** -- Editorial analytics with article counts by status, top authors,
  category distribution, and recent activity

## Tech Stack

| Layer        | Technology                                |
|-------------|-------------------------------------------|
| Backend     | Python 3.10+, FastAPI 0.109               |
| Database    | SQLite with FTS5 full-text search          |
| ORM         | SQLAlchemy 2.0                             |
| Frontend    | Vanilla JavaScript SPA, CSS3              |
| Validation  | Pydantic v2                                |
| Testing     | pytest, httpx                              |
| Server      | uvicorn                                    |

## Quick Start

### Prerequisites

- Python 3.10 or higher
- pip (Python package manager)

### Installation

```bash
# Clone the repository
git clone https://github.com/newsforge/newsforge.git
cd newsforge

# Create virtual environment
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Start the application
uvicorn app:app --host 0.0.0.0 --port 8014 --reload
```

The application will be available at `http://localhost:8014`.

### Using Docker

```bash
# Build and run with Docker Compose
docker-compose up --build

# Or with Docker directly
docker build -t newsforge .
docker run -p 8014:8014 newsforge
```

### Using the start script

```bash
chmod +x start.sh
./start.sh
```

## Project Structure

```
newsforge/
|-- app.py                        # FastAPI application entry point
|-- config.py                     # Application configuration
|-- requirements.txt              # Python dependencies
|-- Dockerfile                    # Container definition
|-- docker-compose.yml            # Container orchestration
|-- start.sh                      # Convenience start script
|-- LICENSE                       # MIT License
|-- .gitignore                    # Git ignore rules
|-- .github/
|   `-- workflows/
|       `-- ci.yml                # GitHub Actions CI pipeline
|-- models/
|   |-- __init__.py
|   |-- database.py               # SQLite + FTS5 database setup
|   `-- schemas.py                # ORM models & Pydantic schemas
|-- routes/
|   |-- __init__.py
|   |-- api.py                    # REST API endpoints
|   `-- views.py                  # SPA frontend serving
|-- services/
|   |-- __init__.py
|   |-- editorial.py              # Workflow engine & SEO scoring
|   `-- search.py                 # FTS search, trending, related
|-- frontend/
|   |-- index.html                # SPA entry point
|   `-- static/
|       |-- css/
|       |   `-- app.css           # Editorial theme stylesheet
|       `-- js/
|           `-- app.js            # SPA application logic
|-- tests/
|   |-- conftest.py               # Pytest fixtures
|   |-- test_api.py               # API endpoint tests
|   |-- test_models.py            # Database model tests
|   `-- test_services.py          # Service layer tests
`-- seed_data/
    `-- data.json                 # Sample articles, categories, authors
```

## API Reference

### System

| Method | Endpoint       | Description               |
|--------|---------------|---------------------------|
| GET    | `/health`      | Health check              |
| GET    | `/api/info`    | Application metadata      |

### Articles

| Method | Endpoint                              | Description                    |
|--------|--------------------------------------|--------------------------------|
| GET    | `/api/articles`                       | List articles (filterable)     |
| POST   | `/api/articles`                       | Create article (draft)         |
| GET    | `/api/articles/{id}`                  | Get article (increments views) |
| PUT    | `/api/articles/{id}`                  | Update article                 |
| DELETE | `/api/articles/{id}`                  | Delete article                 |
| POST   | `/api/articles/{id}/transition`       | Change workflow status         |
| GET    | `/api/articles/{id}/workflow`         | Get workflow info              |
| GET    | `/api/articles/{id}/seo`              | Get SEO analysis               |
| GET    | `/api/articles/{id}/related`          | Get related articles           |
| GET    | `/api/articles/{id}/comments`         | List comments                  |
| POST   | `/api/articles/{id}/comments`         | Add comment                    |

### Search & Discovery

| Method | Endpoint        | Description                      |
|--------|----------------|----------------------------------|
| GET    | `/api/search`   | Full-text search                 |
| GET    | `/api/trending` | Trending articles by views       |
| POST   | `/api/seo/preview` | Preview SEO score (no save)   |

### Categories, Authors, Tags

| Method | Endpoint                    | Description              |
|--------|-----------------------------|--------------------------|
| GET    | `/api/categories`           | List categories          |
| POST   | `/api/categories`           | Create category          |
| PUT    | `/api/categories/{id}`      | Update category          |
| DELETE | `/api/categories/{id}`      | Soft-delete category     |
| GET    | `/api/authors`              | List authors             |
| POST   | `/api/authors`              | Create author            |
| GET    | `/api/authors/{id}`         | Get author profile       |
| GET    | `/api/tags`                 | List tags                |
| POST   | `/api/tags`                 | Create tag               |
| DELETE | `/api/tags/{id}`            | Delete tag               |

### Dashboard

| Method | Endpoint          | Description                |
|--------|-------------------|----------------------------|
| GET    | `/api/dashboard`  | Dashboard statistics       |

## Editorial Workflow

Articles follow a defined lifecycle:

```
Draft  -->  In Review  -->  Published  -->  Archived
  ^                            |                |
  |                            |                |
  +------- (revert) ----------+                |
  +------- (revert) ---------------------------+
```

**Allowed transitions:**
- `draft` -> `in_review`
- `in_review` -> `published` or `draft` (revert)
- `published` -> `archived`
- `archived` -> `draft` (revert)

Each transition records a timestamp for editorial tracking.

## SEO Scoring

The SEO scoring engine evaluates articles on five dimensions:

| Component       | Weight | Criteria                                          |
|----------------|--------|---------------------------------------------------|
| Title          | 25%    | Length 40-55 chars optimal                         |
| Meta Desc      | 20%    | Length 140-155 chars optimal                       |
| Body           | 25%    | 300+ words minimum, 600+ excellent                |
| Slug           | 15%    | Lowercase, hyphenated, 2-8 words                  |
| Keyword Density| 15%    | 1-3% density, keyword in title/meta               |

Scores range from 0-100 with real-time preview in the editor.

## Full-Text Search

NewsForge uses SQLite FTS5 for efficient full-text search across:
- Article titles
- Article body content
- Excerpts
- Meta descriptions

The search automatically falls back to SQL LIKE queries if FTS5 is unavailable.

## Testing

```bash
# Run all tests
pytest tests/ -v

# Run with coverage
pytest tests/ --cov=. --cov-report=term-missing

# Run specific test file
pytest tests/test_api.py -v
pytest tests/test_services.py -v
```

## Configuration

Key settings in `config.py` (overridable via environment variables):

| Variable            | Default  | Description                |
|--------------------|----------|----------------------------|
| `NEWSFORGE_PORT`   | 8014   | Server port                |
| `NEWSFORGE_DEBUG`  | false    | Debug mode                 |
| `DATABASE_URL`     | sqlite   | Database connection string |

## Development

```bash
# Start in development mode with auto-reload
uvicorn app:app --host 0.0.0.0 --port 8014 --reload

# Access API documentation
# Swagger UI: http://localhost:8014/docs
# ReDoc:      http://localhost:8014/redoc
```

## Architecture Notes

- **No external API dependencies** -- All features work offline with local data
- **SQLite FTS5** -- Built-in full-text search without external search engines
- **WAL mode** -- Write-Ahead Logging enabled for better concurrent read performance
- **SPA architecture** -- Hash-based routing with vanilla JavaScript, no build step
- **Editorial design** -- Serif headings with clean newspaper-inspired typography

## License

This project is licensed under the MIT License. See [LICENSE](LICENSE) for details.

---

*Built with FastAPI and SQLite. Designed for digital newsrooms.*
