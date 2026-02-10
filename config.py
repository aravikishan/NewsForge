"""Application configuration for NewsForge."""

import os

# Server
HOST = "0.0.0.0"
PORT = int(os.environ.get("NEWSFORGE_PORT", 8014))
DEBUG = os.environ.get("NEWSFORGE_DEBUG", "false").lower() == "true"

# Database
BASE_DIR = os.path.abspath(os.path.dirname(__file__))
DATABASE_PATH = os.path.join(BASE_DIR, "instance", "newsforge.db")
SQLALCHEMY_DATABASE_URI = os.environ.get(
    "DATABASE_URL", f"sqlite:///{DATABASE_PATH}"
)

# Application
APP_NAME = "NewsForge"
APP_VERSION = "1.0.0"
APP_DESCRIPTION = "Digital Publishing CMS Platform"

# Editorial workflow statuses (ordered)
WORKFLOW_STATUSES = ["draft", "in_review", "published", "archived"]
WORKFLOW_LABELS = {
    "draft": "Draft",
    "in_review": "In Review",
    "published": "Published",
    "archived": "Archived",
}

# SEO scoring configuration
SEO_TITLE_MIN_LENGTH = 30
SEO_TITLE_MAX_LENGTH = 60
SEO_TITLE_OPTIMAL_MIN = 40
SEO_TITLE_OPTIMAL_MAX = 55
SEO_META_DESC_MIN_LENGTH = 120
SEO_META_DESC_MAX_LENGTH = 160
SEO_META_DESC_OPTIMAL_MIN = 140
SEO_META_DESC_OPTIMAL_MAX = 155
SEO_BODY_MIN_WORDS = 300
SEO_KEYWORD_DENSITY_MIN = 0.01
SEO_KEYWORD_DENSITY_MAX = 0.03
SEO_SLUG_MAX_LENGTH = 75

# Pagination
DEFAULT_PAGE_SIZE = 20
MAX_PAGE_SIZE = 100

# Trending articles
TRENDING_WINDOW_DAYS = 7
TRENDING_LIMIT = 10

# Related articles
RELATED_LIMIT = 5

# Testing
TESTING = False
