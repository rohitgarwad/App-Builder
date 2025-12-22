"""
Syntax validation for generated code files.

Provides basic validation without external dependencies.
Returns validation results with any detected issues.
"""

import re
import logging

logger = logging.getLogger(__name__)


def validate_javascript(content: str) -> dict:
    """
    Basic JavaScript syntax validation.
    Checks for common issues without requiring Node.js.
    
    Returns:
        dict: {"valid": bool, "errors": list[str], "warnings": list[str]}
    """
    errors = []
    warnings = []
    
    if not content.strip():
        return {"valid": False, "errors": ["Empty file content"], "warnings": []}
    
    # Check for balanced braces
    brace_count = content.count("{") - content.count("}")
    if brace_count != 0:
        errors.append(f"Unbalanced braces: {'+' if brace_count > 0 else ''}{brace_count}")
    
    # Check for balanced parentheses
    paren_count = content.count("(") - content.count(")")
    if paren_count != 0:
        errors.append(f"Unbalanced parentheses: {'+' if paren_count > 0 else ''}{paren_count}")
    
    # Check for balanced brackets
    bracket_count = content.count("[") - content.count("]")
    if bracket_count != 0:
        errors.append(f"Unbalanced brackets: {'+' if bracket_count > 0 else ''}{bracket_count}")
    
    # Check for unclosed strings (simple check)
    lines = content.split("\n")
    for i, line in enumerate(lines, 1):
        # Skip comments
        stripped = line.strip()
        if stripped.startswith("//") or stripped.startswith("/*"):
            continue
        
        # Count quotes (ignoring escaped)
        single_quotes = len(re.findall(r"(?<!\\)'", line))
        double_quotes = len(re.findall(r'(?<!\\)"', line))
        backticks = len(re.findall(r"(?<!\\)`", line))
        
        if single_quotes % 2 != 0 and double_quotes % 2 == 0 and backticks % 2 == 0:
            # Could be multi-line string or template
            pass  # Don't flag as error, could be valid
    
    # Check for undefined React import when using JSX
    if "<" in content and ">" in content and "React" not in content:
        if re.search(r"<[A-Z][a-zA-Z]*", content):  # JSX component pattern
            warnings.append("JSX detected but React import may be missing")
    
    # Enhanced import validation
    import_lines = re.findall(r"^import\s+.+$", content, re.MULTILINE)
    for import_line in import_lines:
        # Check for incomplete imports
        if import_line.count("{") != import_line.count("}"):
            errors.append(f"Malformed import: {import_line[:50]}...")
        # Check for missing 'from' in named imports
        if "{" in import_line and "from" not in import_line:
            errors.append(f"Missing 'from' in import: {import_line[:50]}...")
    
    # Check for common React hooks without import
    react_hooks = ["useState", "useEffect", "useRef", "useMemo", "useCallback", "useContext"]
    for hook in react_hooks:
        if f"{hook}(" in content:
            if hook not in content.split("import")[0] if "import" in content else True:
                # Check if imported
                import_section = content[:content.find("function")] if "function" in content else content[:500]
                if hook not in import_section:
                    warnings.append(f"'{hook}' used but may not be imported from React")
    
    # Check for common typos
    if "fucntion" in content:
        errors.append("Typo: 'fucntion' should be 'function'")
    if "retrun" in content:
        errors.append("Typo: 'retrun' should be 'return'")
    if "cosnt" in content:
        errors.append("Typo: 'cosnt' should be 'const'")
    
    return {
        "valid": len(errors) == 0,
        "errors": errors,
        "warnings": warnings,
    }


def validate_typescript(content: str) -> dict:
    """
    TypeScript-specific syntax validation.
    Extends JavaScript validation with TS-specific checks.
    
    Returns:
        dict: {"valid": bool, "errors": list[str], "warnings": list[str]}
    """
    # Start with JavaScript validation
    result = validate_javascript(content)
    errors = result["errors"]
    warnings = result["warnings"]
    
    if not content.strip():
        return result
    
    # TypeScript-specific checks
    
    # Check for 'any' type overuse
    any_count = len(re.findall(r':\s*any\b', content))
    if any_count > 3:
        warnings.append(f"Excessive use of 'any' type ({any_count} occurrences) - consider using proper types")
    
    # Check for missing type annotations in function parameters
    func_matches = re.findall(r'function\s+\w+\s*\(([^)]*)\)', content)
    for params in func_matches:
        if params.strip() and ':' not in params:
            warnings.append("Function parameters may be missing type annotations")
            break
    
    # Check for interface/type definitions
    if 'interface ' not in content and 'type ' not in content:
        if 'Props' in content or 'State' in content:
            warnings.append("Consider defining interfaces for Props/State types")
    
    return {
        "valid": len(errors) == 0,
        "errors": errors,
        "warnings": warnings,
    }


def validate_css(content: str) -> dict:
    """
    Basic CSS syntax validation.
    
    Returns:
        dict: {"valid": bool, "errors": list[str], "warnings": list[str]}
    """
    errors = []
    warnings = []
    
    if not content.strip():
        return {"valid": False, "errors": ["Empty file content"], "warnings": []}
    
    # Check for balanced braces
    brace_count = content.count("{") - content.count("}")
    if brace_count != 0:
        errors.append(f"Unbalanced braces: {'+' if brace_count > 0 else ''}{brace_count}")
    
    # Check for missing semicolons in property values
    lines = content.split("\n")
    in_block = False
    for i, line in enumerate(lines, 1):
        stripped = line.strip()
        
        # Track block state
        if "{" in stripped:
            in_block = True
        if "}" in stripped:
            in_block = False
            continue
        
        # Check property lines (should end with ; or { or be empty/comment)
        if in_block and stripped and not stripped.startswith("/*"):
            if ":" in stripped and not stripped.endswith(";") and not stripped.endswith("{"):
                if not stripped.endswith(","):  # Could be multi-value
                    warnings.append(f"Line {i}: Property may be missing semicolon")
    
    # Check for invalid selectors (empty before {)
    empty_selectors = re.findall(r"^\s*{", content, re.MULTILINE)
    if empty_selectors:
        errors.append("Empty selector found ('{' without selector)")
    
    return {
        "valid": len(errors) == 0,
        "errors": errors,
        "warnings": warnings,
    }


def validate_html(content: str) -> dict:
    """
    Basic HTML structure validation.
    
    Returns:
        dict: {"valid": bool, "errors": list[str], "warnings": list[str]}
    """
    errors = []
    warnings = []
    
    if not content.strip():
        return {"valid": False, "errors": ["Empty file content"], "warnings": []}
    
    content_lower = content.lower()
    
    # Check for DOCTYPE
    if "<!doctype html>" not in content_lower:
        warnings.append("Missing <!DOCTYPE html> declaration")
    
    # Check for required elements
    if "<html" not in content_lower:
        errors.append("Missing <html> tag")
    if "<head" not in content_lower:
        warnings.append("Missing <head> tag")
    if "<body" not in content_lower:
        errors.append("Missing <body> tag")
    
    # Check for closing tags
    important_tags = ["html", "head", "body", "div", "script", "style"]
    for tag in important_tags:
        open_count = len(re.findall(rf"<{tag}[\s>]", content_lower))
        close_count = len(re.findall(rf"</{tag}>", content_lower))
        if open_count > close_count:
            errors.append(f"Unclosed <{tag}> tag")
    
    # Check for title in head
    if "<title>" not in content_lower or "</title>" not in content_lower:
        warnings.append("Missing <title> tag")
    
    return {
        "valid": len(errors) == 0,
        "errors": errors,
        "warnings": warnings,
    }


def validate_json(content: str) -> dict:
    """
    JSON syntax validation.
    
    Returns:
        dict: {"valid": bool, "errors": list[str], "warnings": list[str]}
    """
    import json
    
    errors = []
    warnings = []
    
    if not content.strip():
        return {"valid": False, "errors": ["Empty file content"], "warnings": []}
    
    try:
        json.loads(content)
    except json.JSONDecodeError as e:
        errors.append(f"Invalid JSON: {e.msg} at line {e.lineno}, column {e.colno}")
    
    return {
        "valid": len(errors) == 0,
        "errors": errors,
        "warnings": warnings,
    }


def validate_file(filepath: str, content: str) -> dict:
    """
    Validate file content based on file extension.
    
    Args:
        filepath: Path to the file (for determining type)
        content: File content to validate
        
    Returns:
        dict: {"valid": bool, "errors": list[str], "warnings": list[str], "type": str}
    """
    filepath_lower = filepath.lower()
    
    if filepath_lower.endswith((".ts", ".tsx")):
        result = validate_typescript(content)
        result["type"] = "typescript"
    elif filepath_lower.endswith((".js", ".jsx")):
        result = validate_javascript(content)
        result["type"] = "javascript"
    elif filepath_lower.endswith(".css"):
        result = validate_css(content)
        result["type"] = "css"
    elif filepath_lower.endswith((".html", ".htm")):
        result = validate_html(content)
        result["type"] = "html"
    elif filepath_lower.endswith(".json"):
        result = validate_json(content)
        result["type"] = "json"
    else:
        # No validation for unknown types
        result = {"valid": True, "errors": [], "warnings": [], "type": "unknown"}
    
    # Log results
    if not result["valid"]:
        logger.warning(f"Validation failed for {filepath}: {result['errors']}")
    elif result["warnings"]:
        logger.info(f"Validation warnings for {filepath}: {result['warnings']}")
    
    return result


def format_errors_for_prompt(validation_result: dict, filepath: str) -> str:
    """
    Format validation errors into a prompt-friendly string for LLM retry.
    
    Args:
        validation_result: Result from validate_file()
        filepath: The file path being validated
        
    Returns:
        Formatted error message for inclusion in retry prompt
    """
    lines = [f"The generated code for '{filepath}' has the following issues:"]
    
    if validation_result.get("errors"):
        lines.append("\nERRORS (must fix):")
        for error in validation_result["errors"]:
            lines.append(f"  • {error}")
    
    if validation_result.get("warnings"):
        lines.append("\nWARNINGS (should fix):")
        for warning in validation_result["warnings"]:
            lines.append(f"  • {warning}")
    
    lines.append("\nPlease regenerate the file with these issues fixed.")
    
    return "\n".join(lines)


def format_code(filepath: str, content: str) -> tuple[str, bool]:
    """
    Basic code formatting for generated files.
    
    Uses simple Python-based formatting to clean up common issues.
    No external dependencies required.
    Only formats recognized file types.
    
    Args:
        filepath: File path (to determine type)
        content: File content to format
        
    Returns:
        Tuple of (formatted_content, was_changed)
    """
    filepath_lower = filepath.lower()
    original = content
    
    # Only format recognized code file types
    recognized_extensions = (".js", ".jsx", ".ts", ".tsx", ".css", ".html", ".htm", ".json", ".md")
    if not any(filepath_lower.endswith(ext) for ext in recognized_extensions):
        return content, False  # Return unchanged for unknown types
    
    # Basic whitespace cleanup (code files only)
    # Remove trailing whitespace from lines
    lines = content.split("\n")
    lines = [line.rstrip() for line in lines]
    content = "\n".join(lines)
    
    # Ensure file ends with single newline (code files only)
    content = content.rstrip() + "\n"
    
    # JSON formatting
    if filepath_lower.endswith(".json"):
        try:
            import json
            data = json.loads(content)
            content = json.dumps(data, indent=2, ensure_ascii=False) + "\n"
        except json.JSONDecodeError:
            pass  # Leave as-is if can't parse
    
    # CSS: basic cleanup
    elif filepath_lower.endswith(".css"):
        # Normalize multiple blank lines to single
        while "\n\n\n" in content:
            content = content.replace("\n\n\n", "\n\n")
    
    # JavaScript/JSX: basic cleanup
    elif filepath_lower.endswith((".js", ".jsx", ".ts", ".tsx")):
        # Normalize multiple blank lines to single
        while "\n\n\n" in content:
            content = content.replace("\n\n\n", "\n\n")
    
    # HTML: basic cleanup
    elif filepath_lower.endswith((".html", ".htm")):
        # Normalize multiple blank lines to single
        while "\n\n\n" in content:
            content = content.replace("\n\n\n", "\n\n")
    
    was_changed = content != original
    return content, was_changed


def format_with_prettier(filepath: str, content: str) -> tuple[str, bool]:
    """
    Format code using Prettier if available.
    
    This is a non-blocking function - if Prettier is not installed,
    it silently falls back to basic formatting.
    
    Args:
        filepath: File path (to determine parser)
        content: File content to format
        
    Returns:
        Tuple of (formatted_content, was_formatted_by_prettier)
    """
    import subprocess
    import shutil
    
    # Check if prettier is available
    prettier_path = shutil.which("prettier") or shutil.which("npx")
    if not prettier_path:
        logger.debug("Prettier not found, skipping external formatting")
        return content, False
    
    # Determine parser based on file extension
    filepath_lower = filepath.lower()
    parser = None
    if filepath_lower.endswith((".js", ".jsx")):
        parser = "babel"
    elif filepath_lower.endswith((".ts", ".tsx")):
        parser = "typescript"
    elif filepath_lower.endswith(".css"):
        parser = "css"
    elif filepath_lower.endswith((".html", ".htm")):
        parser = "html"
    elif filepath_lower.endswith(".json"):
        parser = "json"
    elif filepath_lower.endswith(".md"):
        parser = "markdown"
    
    if not parser:
        return content, False
    
    try:
        # Use npx prettier if prettier not directly available
        if "npx" in prettier_path:
            cmd = ["npx", "prettier", "--parser", parser, "--stdin-filepath", filepath]
        else:
            cmd = ["prettier", "--parser", parser, "--stdin-filepath", filepath]
        
        result = subprocess.run(
            cmd,
            input=content,
            capture_output=True,
            text=True,
            timeout=10  # 10 second timeout
        )
        
        if result.returncode == 0 and result.stdout:
            logger.debug(f"Formatted {filepath} with Prettier")
            return result.stdout, True
        else:
            logger.debug(f"Prettier failed for {filepath}: {result.stderr}")
            return content, False
            
    except subprocess.TimeoutExpired:
        logger.warning(f"Prettier timed out for {filepath}")
        return content, False
    except FileNotFoundError:
        logger.debug("Prettier not found")
        return content, False
    except Exception as e:
        logger.debug(f"Prettier error: {e}")
        return content, False


def run_eslint(filepath: str, content: str) -> list[str]:
    """
    Run ESLint on content if available.
    
    Returns list of linting issues (empty if ESLint not available or no issues).
    Non-blocking - returns empty list on any error.
    """
    import subprocess
    import shutil
    import tempfile
    import os
    
    # Only run on JS/TS files
    filepath_lower = filepath.lower()
    if not filepath_lower.endswith((".js", ".jsx", ".ts", ".tsx")):
        return []
    
    # Check if eslint is available
    eslint_path = shutil.which("eslint") or shutil.which("npx")
    if not eslint_path:
        return []
    
    try:
        # Write content to temp file for eslint
        suffix = os.path.splitext(filepath)[1]
        with tempfile.NamedTemporaryFile(mode="w", suffix=suffix, delete=False, encoding="utf-8") as f:
            f.write(content)
            temp_path = f.name
        
        try:
            if "npx" in eslint_path:
                cmd = ["npx", "eslint", "--no-eslintrc", "--format", "compact", temp_path]
            else:
                cmd = ["eslint", "--no-eslintrc", "--format", "compact", temp_path]
            
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=15
            )
            
            # Parse output for issues
            issues = []
            for line in result.stdout.split("\n"):
                if line.strip() and ":" in line:
                    # Extract just the message part
                    parts = line.split(":")
                    if len(parts) >= 4:
                        issues.append(parts[-1].strip())
            
            return issues[:5]  # Limit to 5 issues
            
        finally:
            os.unlink(temp_path)
            
    except Exception as e:
        logger.debug(f"ESLint error: {e}")
        return []
