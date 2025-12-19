"""
Tests for agent/tools.py - File I/O operations.

Tests cover:
- Security (path traversal, symlink attacks)
- File size limits
- Read/write operations
- Error handling
"""

from pathlib import Path

# Import after mocking to ensure we test the right module
from tests.conftest import create_test_file


class TestSanitizeFilename:
    """Tests for filename sanitization."""

    def test_valid_simple_filename(self):
        """Test that simple filenames pass validation."""
        from agent.tools import sanitize_filename

        is_valid, result = sanitize_filename("app.py")
        assert is_valid is True
        assert result == "app.py"

    def test_valid_nested_path(self):
        """Test that nested paths pass validation."""
        from agent.tools import sanitize_filename

        is_valid, result = sanitize_filename("src/utils/helpers.py")
        assert is_valid is True
        assert result == "src/utils/helpers.py"

    def test_rejects_path_traversal(self):
        """Test that path traversal attacks are blocked."""
        from agent.tools import sanitize_filename

        dangerous_paths = [
            "../secret.txt",
            "../../etc/passwd",
            "src/../../../secret.txt",
            "./../outside.py",
        ]

        for path in dangerous_paths:
            is_valid, result = sanitize_filename(path)
            assert is_valid is False, f"Should reject: {path}"

    def test_rejects_absolute_paths_unix(self):
        """Test that absolute Unix paths are rejected."""
        from agent.tools import sanitize_filename

        is_valid, _ = sanitize_filename("/etc/passwd")
        assert is_valid is False

    def test_rejects_absolute_paths_windows(self):
        """Test that absolute Windows paths are rejected."""
        from agent.tools import sanitize_filename

        is_valid, _ = sanitize_filename("C:\\Windows\\System32\\config")
        assert is_valid is False

    def test_rejects_null_bytes(self):
        """Test that null bytes are rejected."""
        from agent.tools import sanitize_filename

        is_valid, _ = sanitize_filename("file\x00.txt")
        assert is_valid is False

    def test_rejects_empty_filename(self):
        """Test that empty filenames are rejected."""
        from agent.tools import sanitize_filename

        is_valid, _ = sanitize_filename("")
        assert is_valid is False

        is_valid, _ = sanitize_filename("   ")
        assert is_valid is False

    def test_normalizes_backslashes(self):
        """Test that backslashes are normalized to forward slashes."""
        from agent.tools import sanitize_filename

        is_valid, result = sanitize_filename("src\\utils\\helpers.py")
        assert is_valid is True
        assert result == "src/utils/helpers.py"

    def test_removes_leading_dot_slash(self):
        """Test that leading ./ is removed."""
        from agent.tools import sanitize_filename

        is_valid, result = sanitize_filename("./src/app.py")
        assert is_valid is True
        assert result == "src/app.py"


class TestVerifyDirectory:
    """Tests for directory verification."""

    def test_valid_path_inside_project(self, mock_project_dir: Path):
        """Test that paths inside project directory are allowed."""
        from agent.tools import verify_directory

        valid_path = mock_project_dir / "src" / "app.py"
        assert verify_directory(str(valid_path)) is True

    def test_rejects_path_outside_project(self, mock_project_dir: Path):
        """Test that paths outside project directory are rejected."""
        from agent.tools import verify_directory

        outside_path = mock_project_dir.parent / "secret.txt"
        assert verify_directory(str(outside_path)) is False


class TestCheckFileSize:
    """Tests for file size checking."""

    def test_accepts_small_content(self):
        """Test that small content passes size check."""
        from agent.tools import check_file_size

        small_content = "Hello, World!"
        is_valid, error = check_file_size(small_content)
        assert is_valid is True
        assert error == ""

    def test_rejects_oversized_content(self):
        """Test that oversized content is rejected."""
        from agent.tools import check_file_size

        # Create content larger than limit
        large_content = "x" * (600 * 1024)  # 600 KB
        is_valid, error = check_file_size(large_content, max_size=500 * 1024)
        assert is_valid is False
        assert "exceeds limit" in error

    def test_custom_size_limit(self):
        """Test that custom size limit is respected."""
        from agent.tools import check_file_size

        content = "x" * 100
        is_valid, _ = check_file_size(content, max_size=50)
        assert is_valid is False


class TestWriteFile:
    """Tests for write_file tool."""

    def test_write_simple_file(self, mock_project_dir: Path):
        """Test writing a simple file."""
        from agent.tools import write_file

        result = write_file.invoke({"filename": "test.txt", "content": "Hello, World!"})

        assert "File written" in result
        assert (mock_project_dir / "test.txt").exists()
        assert (mock_project_dir / "test.txt").read_text() == "Hello, World!"

    def test_write_nested_file(self, mock_project_dir: Path):
        """Test writing a file in nested directories."""
        from agent.tools import write_file

        result = write_file.invoke(
            {"filename": "src/utils/helper.py", "content": "# Helper module"}
        )

        assert "File written" in result
        assert (mock_project_dir / "src" / "utils" / "helper.py").exists()

    def test_write_rejects_path_traversal(self, mock_project_dir: Path):
        """Test that path traversal is blocked during write."""
        from agent.tools import write_file

        result = write_file.invoke({"filename": "../outside.txt", "content": "malicious content"})

        assert "Error" in result
        assert not (mock_project_dir.parent / "outside.txt").exists()

    def test_write_rejects_oversized_content(self, mock_project_dir: Path):
        """Test that oversized content is rejected during write."""
        from agent.tools import write_file

        large_content = "x" * (600 * 1024)  # 600 KB
        result = write_file.invoke({"filename": "large.txt", "content": large_content})

        assert "Error" in result
        assert "exceeds limit" in result


class TestReadFile:
    """Tests for read_file tool."""

    def test_read_existing_file(self, mock_project_dir: Path):
        """Test reading an existing file."""
        from agent.tools import read_file

        # Create test file
        create_test_file(mock_project_dir, "readme.txt", "Hello from test!")

        result = read_file.invoke({"filename": "readme.txt"})
        assert result == "Hello from test!"

    def test_read_nonexistent_file(self, mock_project_dir: Path):
        """Test reading a file that doesn't exist."""
        from agent.tools import read_file

        result = read_file.invoke({"filename": "nonexistent.txt"})
        assert "Error" in result
        assert "does not exist" in result

    def test_read_rejects_path_traversal(self, mock_project_dir: Path):
        """Test that path traversal is blocked during read."""
        from agent.tools import read_file

        result = read_file.invoke({"filename": "../../../etc/passwd"})
        assert "Error" in result

    def test_read_directory_fails(self, mock_project_dir: Path):
        """Test that reading a directory returns an error."""
        from agent.tools import read_file

        # Create a directory
        (mock_project_dir / "src").mkdir()

        result = read_file.invoke({"filename": "src"})
        assert "Error" in result
        assert "directory" in result.lower()


class TestListFiles:
    """Tests for list_files tool."""

    def test_list_empty_directory(self, mock_project_dir: Path):
        """Test listing files in an empty directory."""
        from agent.tools import list_files

        result = list_files.invoke({})
        assert result == "No files found."

    def test_list_multiple_files(self, mock_project_dir: Path):
        """Test listing multiple files."""
        from agent.tools import list_files

        # Create test files
        create_test_file(mock_project_dir, "app.py", "# App")
        create_test_file(mock_project_dir, "utils.py", "# Utils")
        create_test_file(mock_project_dir, "src/main.py", "# Main")

        result = list_files.invoke({})

        assert "app.py" in result
        assert "utils.py" in result
        assert "src/main.py" in result or "src\\main.py" in result


class TestGetCurrentDirectory:
    """Tests for get_current_directory tool."""

    def test_returns_project_dir(self, mock_project_dir: Path):
        """Test that the correct project directory is returned."""
        from agent.tools import get_current_directory

        result = get_current_directory.invoke({})
        assert str(mock_project_dir) == result
