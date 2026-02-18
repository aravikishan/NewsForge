"""View routes for NewsForge -- serves the SPA frontend."""

from __future__ import annotations

import os

from fastapi import APIRouter, Request
from fastapi.responses import FileResponse

router = APIRouter(tags=["views"])


@router.get("/")
def serve_index():
    """Serve the SPA index.html."""
    index_path = os.path.join(
        os.path.dirname(os.path.dirname(__file__)),
        "frontend", "index.html",
    )
    return FileResponse(index_path, media_type="text/html")
