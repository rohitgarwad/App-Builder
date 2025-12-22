"""
File I/O tools for the coder agent.

Security features:
- Symlink attack prevention using realpath
- Path traversal attack prevention
- File size limits
- Filename sanitization

Project Isolation:
- Each project gets its own directory inside generated_projects/
- Directory name based on project name (sanitized)
"""

import json
import logging
import os
import re
from typing import Final

from langchain_core.tools import tool
from pydantic import BaseModel, Field

logger = logging.getLogger(__name__)

# Constants
BASE_PROJECTS_DIR: Final[str] = os.path.abspath("generated_projects")
MAX_FILE_SIZE_BYTES: Final[int] = 500 * 1024  # 500 KB default limit

# Current project directory (set dynamically per build)
_current_project_dir: str | None = None

# File diff tracking: stores original content before writes
_file_diffs: dict[str, dict] = {}  # {filepath: {"before": str, "after": str}}


def get_project_dir() -> str:
    """Get the current project directory."""
    global _current_project_dir
    if _current_project_dir is None:
        # Fallback to default for backward compatibility
        return os.path.abspath("generated_project")
    return _current_project_dir


def set_project_dir(project_name: str) -> str:
    """
    Set the project directory for a new build.

    Args:
        project_name: Name of the project (will be sanitized).

    Returns:
        Absolute path to the project directory.
    """
    global _current_project_dir

    # Sanitize project name for filesystem
    safe_name = re.sub(r'[^\w\-_]', '_', project_name.strip())
    safe_name = safe_name[:50]  # Limit length
    if not safe_name:
        safe_name = "project"

    # Add timestamp to ensure uniqueness
    from datetime import datetime
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    dir_name = f"{safe_name}_{timestamp}"

    _current_project_dir = os.path.join(BASE_PROJECTS_DIR, dir_name)

    # Create the directory
    os.makedirs(_current_project_dir, exist_ok=True)
    logger.info(f"Set project directory: {_current_project_dir}")

    return _current_project_dir


def reset_project_dir():
    """Reset to no project directory (for testing)."""
    global _current_project_dir, _file_diffs
    _current_project_dir = None
    _file_diffs = {}


def reset_file_diffs():
    """Clear file diff tracking for a new build."""
    global _file_diffs
    _file_diffs = {}


def get_file_diffs() -> dict[str, dict]:
    """
    Get all file diffs from the current build.
    
    Returns:
        Dict mapping filepath to {"before": old_content, "after": new_content, "is_new": bool}
    """
    return _file_diffs.copy()


def get_diff_summary() -> str:
    """Get human-readable summary of file changes."""
    if not _file_diffs:
        return "No files modified."
    
    new_files = [f for f, d in _file_diffs.items() if d.get("is_new")]
    modified_files = [f for f, d in _file_diffs.items() if not d.get("is_new")]
    
    lines = []
    if new_files:
        lines.append(f"New files ({len(new_files)}):")
        for f in new_files:
            lines.append(f"  + {f}")
    if modified_files:
        lines.append(f"Modified files ({len(modified_files)}):")
        for f in modified_files:
            lines.append(f"  ~ {f}")
    
    return "\n".join(lines)


def ensure_base_directory() -> str:
    """Create generated_projects base directory if it doesn't exist."""
    if not os.path.exists(BASE_PROJECTS_DIR):
        os.makedirs(BASE_PROJECTS_DIR)
        logger.info(f"Created base projects directory: {BASE_PROJECTS_DIR}")
    return BASE_PROJECTS_DIR


ensure_base_directory()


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
    Ensure the path is safely inside the current project directory.

    Uses realpath to resolve symlinks and prevent symlink attacks.
    Handles Windows drive letter edge cases.

    Args:
        path: The path to verify.

    Returns:
        True if the path is inside the project directory, False otherwise.
    """
    try:
        project_dir = get_project_dir()
        # Resolve symlinks and get real absolute path
        abs_path = os.path.realpath(path)
        project_real = os.path.realpath(project_dir)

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


# Pydantic schemas for tool inputs
class WriteFileInput(BaseModel):
    """Input schema for write_file tool."""
    filename: str = Field(
        description="Relative file path under the project directory (e.g., 'src/App.jsx', 'README.md')"
    )
    content: str = Field(
        description="Complete UTF-8 text content of the file"
    )


class ReadFileInput(BaseModel):
    """Input schema for read_file tool."""
    filename: str = Field(
        description="Relative file path to read from the project directory"
    )


@tool(args_schema=WriteFileInput)
def write_file(filename: str, content: str) -> str:
    """
    Write plain text content to a file inside the project directory.

    Args:
        filename: Path relative to the project directory.
        content: UTF-8 text file content.

    Returns:
        Success message or error description.
    """
    project_dir = get_project_dir()

    # Ensure project directory exists
    os.makedirs(project_dir, exist_ok=True)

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

    # Unescape content from LLM tool calls
    # LLM often passes content with literal \n, \t strings that need conversion
    if "\\n" in content or "\\t" in content:
        content = (
            content
            .replace("\\n", "\n")
            .replace("\\t", "\t")
            .replace("\\r", "\r")
            .replace('\\"', '"')
            .replace("\\'", "'")
        )
        # Handle double-escaped backslashes last
        content = content.replace("\\\\", "\\")

    file_path = os.path.join(project_dir, filename)

    # Verify path is inside project directory
    if not verify_directory(file_path):
        logger.warning(f"Attempted write outside project directory: {filename}")
        return "Error: Attempt to write outside project directory."

    # Create parent directories
    parent_dir = os.path.dirname(file_path)
    if parent_dir:
        os.makedirs(parent_dir, exist_ok=True)

    try:
        # Format code before writing (optional, non-blocking)
        try:
            from agent.validation import format_code
            content, was_formatted = format_code(filename, content)
            if was_formatted:
                logger.debug(f"Formatted {filename} before writing")
        except ImportError:
            pass  # Formatting not available
        except Exception as fmt_error:
            logger.debug(f"Formatting skipped for {filename}: {fmt_error}")
        
        with open(file_path, "w", encoding="utf-8") as f:
            f.write(content)
        logger.info(f"Successfully wrote file: {filename}")
        
        # Validate the written content
        try:
            from agent.validation import validate_file
            validation = validate_file(filename, content)
            if not validation["valid"]:
                logger.warning(f"Validation errors in {filename}: {validation['errors']}")
            elif validation["warnings"]:
                logger.info(f"Validation warnings in {filename}: {validation['warnings']}")
        except ImportError:
            pass  # Validation module not available
        except Exception as val_error:
            logger.debug(f"Validation skipped for {filename}: {val_error}")
        
        return _ensure_str(f"File written: {file_path}")
    except PermissionError:
        logger.error(f"Permission denied writing to: {filename}")
        return "Error: Permission denied."
    except Exception as e:
        logger.error(f"Failed to write file {filename}: {e}")
        return f"Error: Failed to write file: {e}"


@tool(args_schema=ReadFileInput)
def read_file(filename: str) -> str:
    """
    Read a file and return its UTF-8 text content.

    Args:
        filename: Path relative to the project directory.

    Returns:
        File content or error description.
    """
    project_dir = get_project_dir()

    # Sanitize filename
    is_valid, result = sanitize_filename(filename)
    if not is_valid:
        logger.warning(f"Filename sanitization failed: {result}")
        return f"Error: {result}"
    filename = result

    file_path = os.path.join(project_dir, filename)

    # Verify path is inside project directory
    if not verify_directory(file_path):
        logger.warning(f"Attempted read outside project directory: {filename}")
        return "Error: Attempt to read outside project directory."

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
    List all files inside the current project directory.

    Returns:
        Newline-separated list of file paths, or "No files found."
    """
    project_dir = get_project_dir()

    if not os.path.exists(project_dir):
        return "No files found."

    files = []
    try:
        for root, _, filenames in os.walk(project_dir):
            for fname in filenames:
                full_path = os.path.join(root, fname)
                rel_path = os.path.relpath(full_path, project_dir)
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
    Return the absolute path of the current project directory.

    Returns:
        Absolute path to the project directory.
    """
    return get_project_dir()


def get_dependency_context(depends_on_files: list[str], max_chars_per_file: int = 2000) -> str:
    """
    Read already-generated dependency files and format for inclusion in coder prompt.
    
    Args:
        depends_on_files: List of file paths that the current file depends on
        max_chars_per_file: Maximum characters to include per file (truncates if longer)
        
    Returns:
        Formatted string with dependency file contents, or empty string if none exist
    """
    if not depends_on_files:
        return ""
    
    project_dir = get_project_dir()
    context_parts = []
    
    for filepath in depends_on_files:
        full_path = os.path.join(project_dir, filepath)
        
        if os.path.exists(full_path):
            try:
                with open(full_path, "r", encoding="utf-8") as f:
                    content = f.read()
                
                # Truncate if too long
                if len(content) > max_chars_per_file:
                    content = content[:max_chars_per_file] + "\n... (truncated)"
                
                context_parts.append(f"=== {filepath} ===\n{content}")
            except Exception as e:
                logger.debug(f"Could not read dependency {filepath}: {e}")
    
    if not context_parts:
        return ""
    
    return "\n\n--- DEPENDENCY FILES (already generated) ---\n\n" + "\n\n".join(context_parts) + "\n"

