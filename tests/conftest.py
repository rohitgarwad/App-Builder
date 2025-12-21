"""
Pytest configuration and shared fixtures for App-Builder tests.
"""

import shutil
import tempfile
from collections.abc import Generator
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from agent.states import File, ImplementationTask, Plan, TaskPlan

# ============================================================
# Directory Fixtures
# ============================================================


@pytest.fixture
def temp_project_dir() -> Generator[Path, None, None]:
    """
    Create a temporary project directory for testing.

    Yields:
        Path to the temporary project directory.
    """
    temp_dir = tempfile.mkdtemp(prefix="test_project_")
    temp_path = Path(temp_dir)

    yield temp_path

    # Cleanup
    shutil.rmtree(temp_dir, ignore_errors=True)


@pytest.fixture
def mock_project_dir(temp_project_dir: Path, monkeypatch) -> Path:
    """
    Mock the project directory to use a temporary directory.

    Args:
        temp_project_dir: Temporary directory fixture.
        monkeypatch: Pytest monkeypatch fixture.

    Returns:
        Path to the mocked project directory.
    """
    # Use the new _current_project_dir module variable
    monkeypatch.setattr("agent.tools._current_project_dir", str(temp_project_dir))
    return temp_project_dir


# ============================================================
# Sample Data Fixtures
# ============================================================


@pytest.fixture
def sample_files() -> list[File]:
    """Sample file list for testing."""
    return [
        File(path="src/main.py", purpose="Main application entry point"),
        File(path="src/utils.py", purpose="Utility functions"),
        File(path="src/models.py", purpose="Data models"),
        File(path="tests/test_main.py", purpose="Main module tests"),
        File(path="README.md", purpose="Project documentation"),
        File(path="requirements.txt", purpose="Python dependencies"),
    ]


@pytest.fixture
def sample_plan(sample_files: list[File]) -> Plan:
    """Sample Plan object for testing."""
    return Plan(
        name="Test Project",
        description="A test project for unit testing",
        techstack="Python, FastAPI, SQLite",
        features=[
            "User authentication",
            "Data persistence",
            "REST API",
        ],
        files=sample_files,
    )


@pytest.fixture
def sample_tasks() -> list[ImplementationTask]:
    """Sample implementation tasks for testing."""
    return [
        ImplementationTask(
            filepath="src/models.py",
            task_description="Create data models for User and Item",
            depends_on_files=[],
        ),
        ImplementationTask(
            filepath="src/utils.py",
            task_description="Create utility functions for data processing",
            depends_on_files=[],
        ),
        ImplementationTask(
            filepath="src/main.py",
            task_description="Create main FastAPI application",
            depends_on_files=["src/models.py", "src/utils.py"],
        ),
        ImplementationTask(
            filepath="tests/test_main.py",
            task_description="Write tests for main module",
            depends_on_files=["src/main.py"],
        ),
        ImplementationTask(
            filepath="README.md",
            task_description="Write project documentation",
            depends_on_files=[],
        ),
        ImplementationTask(
            filepath="requirements.txt",
            task_description="List project dependencies",
            depends_on_files=[],
        ),
    ]


@pytest.fixture
def sample_task_plan(sample_tasks: list[ImplementationTask]) -> TaskPlan:
    """Sample TaskPlan object for testing."""
    return TaskPlan(implementation_steps=sample_tasks)


@pytest.fixture
def cyclic_tasks() -> list[ImplementationTask]:
    """Tasks with a dependency cycle for testing cycle detection."""
    return [
        ImplementationTask(
            filepath="a.py",
            task_description="File A",
            depends_on_files=["b.py"],
        ),
        ImplementationTask(
            filepath="b.py",
            task_description="File B",
            depends_on_files=["c.py"],
        ),
        ImplementationTask(
            filepath="c.py",
            task_description="File C",
            depends_on_files=["a.py"],  # Creates cycle: a -> b -> c -> a
        ),
    ]


@pytest.fixture
def cyclic_task_plan(cyclic_tasks: list[ImplementationTask]) -> TaskPlan:
    """TaskPlan with cyclic dependencies for testing."""
    return TaskPlan(implementation_steps=cyclic_tasks)


# ============================================================
# Mock Fixtures
# ============================================================


@pytest.fixture
def mock_llm() -> MagicMock:
    """Mock LLM for testing without API calls."""
    mock = MagicMock()
    mock.invoke.return_value = MagicMock(content="Mock LLM response")
    mock.with_structured_output.return_value = mock
    return mock


@pytest.fixture
def mock_settings(temp_project_dir: Path):
    """Mock settings for testing."""
    with patch("agent.config.settings") as mock:
        mock.project_dir = str(temp_project_dir)
        mock.project_dir_absolute = str(temp_project_dir)
        mock.max_file_size_bytes = 500 * 1024
        mock.debug = False
        mock.cache_enabled = False
        yield mock


# ============================================================
# Helper Functions
# ============================================================


def create_test_file(directory: Path, filename: str, content: str = "") -> Path:
    """
    Create a test file in the given directory.

    Args:
        directory: Directory to create file in.
        filename: Name of the file (can include subdirectories).
        content: Optional file content.

    Returns:
        Path to the created file.
    """
    file_path = directory / filename
    file_path.parent.mkdir(parents=True, exist_ok=True)
    file_path.write_text(content, encoding="utf-8")
    return file_path
