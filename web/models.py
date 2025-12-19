"""
Pydantic models for the Web API.
"""

from datetime import datetime
from enum import Enum

from pydantic import BaseModel, Field


class BuildStatus(str, Enum):
    """Status of a build job."""

    PENDING = "pending"
    PLANNING = "planning"
    ARCHITECTING = "architecting"
    CODING = "coding"
    COMPLETED = "completed"
    FAILED = "failed"


class BuildRequest(BaseModel):
    """Request to start a new project build."""

    prompt: str = Field(..., min_length=5, description="Project description")
    template: str | None = Field(None, description="Template name to use")
    customization: str | None = Field(None, description="Additional customization")


class FileInfo(BaseModel):
    """Information about a generated file."""

    path: str
    purpose: str
    content: str | None = None
    size_bytes: int | None = None


class BuildProgress(BaseModel):
    """Progress update for a build job."""

    job_id: str
    status: BuildStatus
    message: str
    progress_percent: int = Field(ge=0, le=100)
    current_file: str | None = None
    files_completed: int = 0
    files_total: int = 0
    timestamp: datetime = Field(default_factory=datetime.now)


class BuildResult(BaseModel):
    """Final result of a build job."""

    job_id: str
    status: BuildStatus
    project_name: str | None = None
    description: str | None = None
    techstack: str | None = None
    files: list[FileInfo] = []
    error: str | None = None
    duration_seconds: float = 0.0


class TemplateInfo(BaseModel):
    """Information about a project template."""

    name: str
    display_name: str
    description: str
    techstack: str
    features: list[str] = []
