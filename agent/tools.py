"""
File I/O tools for the coder agent.

Security features:
- Symlink attack prevention using realpath
- Path traversal attack prevention
- File size limits
- Filename sanitization
"""

import json
import logging
import os
import re
from typing import Final

from langchain_core.tools import tool

logger = logging.getLogger(__name__)

# Constants
PROJECT_DIR: Final[str] = os.path.abspath("generated_project")
MAX_FILE_SIZE_BYTES: Final[int] = 500 * 1024  # 500 KB default limit


def ensure_project_directory() -> str:
    """Create generated_project if it doesn't exist."""
    if not os.path.exists(PROJECT_DIR):
        os.makedirs(PROJECT_DIR)
        logger.info(f"Created project directory: {PROJECT_DIR}")
    return PROJECT_DIR


ensure_project_directory()


def sanitize_filename(filename: str) -> tuple[bool, str]:
    """
    Sanitize and validate a filename for security.

    Args:
        filename: The filename to sanitize.

    Returns:
        Tuple of (is_valid, error_message_or_sanitized_name)
    """
    if not filename or not filename.strip():
        return False, "Filename cannot be empty."

    # Normalize path separators
    filename = filename.replace("\\", "/")

    # Check for dangerous patterns
    dangerous_patterns = [
        r"^\.\.",  # Starts with ..
        r"/\.\.",  # Contains /..
        r"^\./\.\.",  # Starts with ./..
        r"^/",  # Absolute path (Unix)
        r"^[A-Za-z]:",  # Absolute path (Windows drive letter)
        r"\x00",  # Null bytes
    ]

    for pattern in dangerous_patterns:
        if re.search(pattern, filename):
            return False, f"Dangerous path pattern detected: {pattern}"

    # Remove leading ./
    while filename.startswith("./"):
        filename = filename[2:]

    # Check for empty after sanitization
    if not filename:
        return False, "Filename resolves to empty after sanitization."

    return True, filename


def verify_directory(path: str) -> bool:
    """
    Ensure the path is safely inside the generated_project directory.

    Uses realpath to resolve symlinks and prevent symlink attacks.
    Handles Windows drive letter edge cases.

    Args:
        path: The path to verify.

    Returns:
        True if the path is inside PROJECT_DIR, False otherwise.
    """
    try:
        # Resolve symlinks and get real absolute path
        abs_path = os.path.realpath(path)
        project_real = os.path.realpath(PROJECT_DIR)

        # Check if path is under project directory
        common = os.path.commonpath([abs_path, project_real])
        return common == project_real
    except ValueError:
        # Happens on Windows when paths are on different drives
        logger.warning(f"Path verification failed (different drives?): {path}")
        return False
    except Exception as e:
        logger.error(f"Path verification error: {e}")
        return False


def check_file_size(content: str, max_size: int = MAX_FILE_SIZE_BYTES) -> tuple[bool, str]:
    """
    Check if file content exceeds the maximum allowed size.

    Args:
        content: The file content to check.
        max_size: Maximum allowed size in bytes.

    Returns:
        Tuple of (is_valid, error_message_or_empty_string)
    """
    size = len(content.encode("utf-8"))
    if size > max_size:
        return False, f"Content size ({size} bytes) exceeds limit ({max_size} bytes)."
    return True, ""


def _ensure_str(output) -> str:
    """Ensure output is a string for tool responses."""
    if output is None:
        return "Tool returned no output."
    if isinstance(output, (list, dict)):
        return json.dumps(output, ensure_ascii=False)
    return str(output)


@tool()
def write_file(filename: str, content: str) -> str:
    """
    Write plain text content to a file inside generated_project.

    Args:
        filename: Path relative to generated_project.
        content: UTF-8 text file content.

    Returns:
        Success message or error description.
    """
    # Sanitize filename
    is_valid, result = sanitize_filename(filename)
    if not is_valid:
        logger.warning(f"Filename sanitization failed: {result}")
        return f"Error: {result}"
    filename = result

    # Check file size
    size_ok, size_error = check_file_size(content)
    if not size_ok:
        logger.warning(f"File size check failed for {filename}: {size_error}")
        return f"Error: {size_error}"

    file_path = os.path.join(PROJECT_DIR, filename)

    # Verify path is inside project directory
    if not verify_directory(file_path):
        logger.warning(f"Attempted write outside project directory: {filename}")
        return "Error: Attempt to write outside generated_project directory."

    # Create parent directories
    parent_dir = os.path.dirname(file_path)
    if parent_dir:
        os.makedirs(parent_dir, exist_ok=True)

    try:
        with open(file_path, "w", encoding="utf-8") as f:
            f.write(content)
        logger.info(f"Successfully wrote file: {filename}")
        return _ensure_str(f"File written: {file_path}")
    except PermissionError:
        logger.error(f"Permission denied writing to: {filename}")
        return "Error: Permission denied."
    except Exception as e:
        logger.error(f"Failed to write file {filename}: {e}")
        return f"Error: Failed to write file: {e}"


@tool()
def read_file(filename: str) -> str:
    """
    Read a file and return its UTF-8 text content.

    Args:
        filename: Path relative to generated_project.

    Returns:
        File content or error description.
    """
    # Sanitize filename
    is_valid, result = sanitize_filename(filename)
    if not is_valid:
        logger.warning(f"Filename sanitization failed: {result}")
        return f"Error: {result}"
    filename = result

    file_path = os.path.join(PROJECT_DIR, filename)

    # Verify path is inside project directory
    if not verify_directory(file_path):
        logger.warning(f"Attempted read outside project directory: {filename}")
        return "Error: Attempt to read outside generated_project directory."

    if not os.path.exists(file_path):
        return "Error: File does not exist."

    if os.path.isdir(file_path):
        return "Error: Path is a directory, not a file."

    try:
        with open(file_path, encoding="utf-8") as f:
            content = f.read()
        logger.debug(f"Successfully read file: {filename}")
        return content
    except PermissionError:
        logger.error(f"Permission denied reading: {filename}")
        return "Error: Permission denied."
    except UnicodeDecodeError:
        logger.error(f"Unicode decode error reading: {filename}")
        return "Error: File is not valid UTF-8 text."
    except Exception as e:
        logger.error(f"Failed to read file {filename}: {e}")
        return f"Error: Failed to read file: {e}"


@tool()
def list_files() -> str:
    """
    List all files inside generated_project.

    Returns:
        Newline-separated list of file paths, or "No files found."
    """
    if not os.path.exists(PROJECT_DIR):
        return "No files found."

    files = []
    try:
        for root, _, filenames in os.walk(PROJECT_DIR):
            for fname in filenames:
                full_path = os.path.join(root, fname)
                rel_path = os.path.relpath(full_path, PROJECT_DIR)
                # Normalize to forward slashes for consistency
                rel_path = rel_path.replace("\\", "/")
                files.append(rel_path)
    except Exception as e:
        logger.error(f"Error listing files: {e}")
        return f"Error: Failed to list files: {e}"

    return "\n".join(sorted(files)) if files else "No files found."


@tool()
def get_current_directory() -> str:
    """
    Return the absolute path of generated_project.

    Returns:
        Absolute path to the project directory.
    """
    return PROJECT_DIR
