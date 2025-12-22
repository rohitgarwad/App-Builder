"""
Token usage tracking and build metrics for App-Builder.

Provides:
- Token counting from LLM responses
- Build statistics aggregation
- Generation history storage
"""

import json
import logging
import os
from dataclasses import dataclass, field, asdict
from datetime import datetime
from typing import Optional

logger = logging.getLogger(__name__)


@dataclass
class TokenUsage:
    """Token usage for a single LLM call."""
    prompt_tokens: int = 0
    completion_tokens: int = 0
    total_tokens: int = 0


@dataclass
class FileGeneration:
    """Metadata for a single file generation."""
    filepath: str
    method: str  # native_tool_call, xml_fallback, plain_llm_fallback, content_extraction
    duration_seconds: float
    tokens: TokenUsage = field(default_factory=TokenUsage)
    success: bool = True
    validation_errors: list = field(default_factory=list)
    validation_warnings: list = field(default_factory=list)


@dataclass
class BuildMetrics:
    """Aggregated metrics for a complete build."""
    build_id: str
    prompt: str
    project_name: str
    started_at: str
    completed_at: Optional[str] = None
    total_files: int = 0
    successful_files: int = 0
    failed_files: int = 0
    total_tokens: int = 0
    total_duration_seconds: float = 0.0
    files: list = field(default_factory=list)  # List of FileGeneration dicts
    
    def to_dict(self) -> dict:
        return asdict(self)


class MetricsTracker:
    """Tracks token usage and build metrics across a session."""
    
    def __init__(self):
        self.current_build: Optional[BuildMetrics] = None
        self.history: list[BuildMetrics] = []
        self._history_file = None
    
    def start_build(self, prompt: str, project_name: str) -> str:
        """Start tracking a new build."""
        build_id = datetime.now().strftime("%Y%m%d_%H%M%S")
        self.current_build = BuildMetrics(
            build_id=build_id,
            prompt=prompt,
            project_name=project_name,
            started_at=datetime.now().isoformat()
        )
        logger.info(f"Started tracking build: {build_id}")
        return build_id
    
    def record_file(
        self,
        filepath: str,
        method: str,
        duration: float,
        tokens: Optional[dict] = None,
        success: bool = True,
        validation_result: Optional[dict] = None
    ):
        """Record metrics for a single file generation."""
        if not self.current_build:
            return
        
        token_usage = TokenUsage()
        if tokens:
            token_usage.prompt_tokens = tokens.get("prompt_tokens", 0)
            token_usage.completion_tokens = tokens.get("completion_tokens", 0)
            token_usage.total_tokens = tokens.get("total_tokens", 0)
        
        file_gen = FileGeneration(
            filepath=filepath,
            method=method,
            duration_seconds=round(duration, 2),
            tokens=token_usage,
            success=success,
            validation_errors=validation_result.get("errors", []) if validation_result else [],
            validation_warnings=validation_result.get("warnings", []) if validation_result else []
        )
        
        self.current_build.files.append(asdict(file_gen))
        self.current_build.total_files += 1
        self.current_build.total_tokens += token_usage.total_tokens
        self.current_build.total_duration_seconds += duration
        
        if success:
            self.current_build.successful_files += 1
        else:
            self.current_build.failed_files += 1
        
        logger.debug(f"Recorded file: {filepath} ({method}, {token_usage.total_tokens} tokens)")
    
    def end_build(self) -> Optional[dict]:
        """End the current build and return summary."""
        if not self.current_build:
            return None
        
        self.current_build.completed_at = datetime.now().isoformat()
        summary = self.current_build.to_dict()
        self.history.append(self.current_build)
        
        # Save to history file
        self._save_to_history(summary)
        
        logger.info(
            f"Build complete: {self.current_build.successful_files}/{self.current_build.total_files} files, "
            f"{self.current_build.total_tokens} tokens, "
            f"{self.current_build.total_duration_seconds:.1f}s"
        )
        
        self.current_build = None
        return summary
    
    def _save_to_history(self, summary: dict):
        """Save build summary to history file."""
        try:
            history_dir = os.path.join(os.path.dirname(__file__), "..", "build_history")
            os.makedirs(history_dir, exist_ok=True)
            
            history_file = os.path.join(history_dir, "history.jsonl")
            with open(history_file, "a", encoding="utf-8") as f:
                f.write(json.dumps(summary) + "\n")
        except Exception as e:
            logger.warning(f"Failed to save build history: {e}")
    
    def get_build_summary(self) -> Optional[str]:
        """Get human-readable summary of current build."""
        if not self.current_build:
            return None
        
        b = self.current_build
        lines = [
            f"Build: {b.project_name}",
            f"Files: {b.successful_files}/{b.total_files} successful",
            f"Tokens: {b.total_tokens:,}",
            f"Duration: {b.total_duration_seconds:.1f}s",
        ]
        
        if b.failed_files > 0:
            lines.append(f"Failed: {b.failed_files} files")
        
        return "\n".join(lines)


# Global tracker instance
_tracker = MetricsTracker()


def get_tracker() -> MetricsTracker:
    """Get the global metrics tracker."""
    return _tracker


def extract_token_usage(response) -> Optional[dict]:
    """Extract token usage from LLM response metadata."""
    try:
        # Try different attribute locations based on provider
        if hasattr(response, "response_metadata"):
            meta = response.response_metadata
            if "token_usage" in meta:
                return meta["token_usage"]
            if "usage" in meta:
                return meta["usage"]
        
        if hasattr(response, "usage_metadata"):
            return {
                "prompt_tokens": getattr(response.usage_metadata, "input_tokens", 0),
                "completion_tokens": getattr(response.usage_metadata, "output_tokens", 0),
                "total_tokens": getattr(response.usage_metadata, "total_tokens", 0),
            }
    except Exception as e:
        logger.debug(f"Could not extract token usage: {e}")
    
    return None
