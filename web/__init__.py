"""
App-Builder Web Module.

Contains the FastAPI backend for the browser-based project builder:
- api: REST endpoints and WebSocket for real-time progress
- models: Pydantic models for API requests/responses
"""

from web.api import app
from web.models import BuildProgress, BuildRequest, BuildResult, BuildStatus

__all__ = [
    "app",
    "BuildRequest",
    "BuildResult",
    "BuildProgress",
    "BuildStatus",
]
