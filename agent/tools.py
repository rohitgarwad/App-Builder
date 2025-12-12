from langchain_core.tools import tool

import os
import json
import base64

PROJECT_DIR = os.path.abspath("generated_project")

def ensure_project_directory():
    """Create generated_project if it doesn't exist."""
    if not os.path.exists(PROJECT_DIR):
        os.makedirs(PROJECT_DIR)
    return PROJECT_DIR

ensure_project_directory()

def verify_directory(path: str) -> bool:
    """Ensure the path is inside the generated_project directory."""
    abs_path = os.path.abspath(path)
    return abs_path.startswith(PROJECT_DIR)

def sanitize_content(content: str) -> str:
    """Ensure content is safe for JSON transport."""
    safe = (
        content.replace("```", "'''")
               .replace("\"\"\"", "'''")   # replace triple quotes
               .replace("←", "<-")
               .replace("‑", "-")
               .replace("…", "...")
    )
    # Ensure it's valid JSON string
    try:
        json.dumps(safe)  # will raise if not serializable
    except Exception:
        safe = safe.encode("unicode_escape").decode("utf-8")
    return safe

def _ensure_str(output) -> str:
    if output is None:
        return "Tool returned no output."
    if isinstance(output, (list, dict)):
        return json.dumps(output, ensure_ascii=False)
    return str(output)

@tool()
def write_file(filename: str, content_base64: str) -> str:
    """
    Write Base64‑encoded content to a file inside generated_project.

    Args:
        filename: Path relative to generated_project.
        content_base64: Base64-encoded file content.
    """
    file_path = os.path.join(PROJECT_DIR, filename)
    if not verify_directory(file_path):
        return "Error: Attempt to write outside generated_project directory."
    os.makedirs(os.path.dirname(file_path), exist_ok=True)
    try:
        decoded = base64.b64decode(content_base64).decode("utf-8")
    except Exception as e:
        return f"Error: Failed to decode Base64 content: {e}"
    with open(file_path, "w", encoding="utf-8") as f:
        f.write(decoded)
    return _ensure_str(f"File written: {file_path}")


@tool()
def read_file(filename: str) -> str:
    """Read a file and return Base64‑encoded content."""
    file_path = os.path.join(PROJECT_DIR, filename)
    if not verify_directory(file_path):
        return "Error: Attempt to read outside generated_project directory."
    if not os.path.exists(file_path):
        return "Error: File does not exist."
    with open(file_path, "rb") as f:
        encoded = base64.b64encode(f.read()).decode("utf-8")
    return encoded if encoded else "file is empty"

@tool()
def list_files() -> str:
    """List all files inside generated_project."""
    if not os.path.exists(PROJECT_DIR):
        return "No files found."
    files = [
        os.path.relpath(os.path.join(root, file), PROJECT_DIR)
        for root, _, files in os.walk(PROJECT_DIR) for file in files
    ]
    return "\n".join(files) if files else "No files found."


# @tool()
# def list_files() -> list:
#     """List all files inside generated_project."""
#     if not os.path.exists(PROJECT_DIR):
#         return []
#     return [os.path.relpath(os.path.join(root, file), PROJECT_DIR)
#             for root, _, files in os.walk(PROJECT_DIR) for file in files]

@tool()
def get_current_directory() -> str:
    """Return the absolute path of generated_project."""
    return PROJECT_DIR


# @tool("run_cmd")
# def run_cmd(cmd: str, cwd: str = None, timeout: int = 30) -> Tuple[int, str, str]:
#     """Runs a shell command in the specified directory and returns the result."""
#     cwd_dir = safe_path_for_project(cwd) if cwd else PROJECT_ROOT
#     res = subprocess.run(cmd, shell=True, cwd=str(cwd_dir), capture_output=True, text=True, timeout=timeout)
#     return res.returncode, res.stdout, res.stderr
#
#
# def init_project_root():
#     PROJECT_ROOT.mkdir(parents=True, exist_ok=True)
#     return str(PROJECT_ROOT)
