# graph.py
"""
Core pipeline, dependency execution, and validation logic for App-Builder.

This module contains:
- LangGraph agent orchestration (planner -> architect -> coder)
- Dependency graph construction and validation
- Parallel execution engine with wave-based scheduling
- Plan/TaskPlan validation utilities
"""

import logging
import os
import sys
import time
from collections import deque
from concurrent.futures import ThreadPoolExecutor, as_completed

from dotenv import load_dotenv
from langchain_core.globals import set_debug, set_verbose
from langchain_groq.chat_models import ChatGroq
from langgraph.constants import END
from langgraph.graph import StateGraph
from langgraph.prebuilt import create_react_agent
from tenacity import (
    before_sleep_log,
    retry,
    retry_if_exception_type,
    stop_after_attempt,
    wait_exponential,
)

from agent.config import settings
from agent.prompts import (
    architect_prompt,
    coder_prompt,
    coder_system_prompt,
    planner_prompt,
)
from agent.states import CoderState, Plan, TaskPlan
from agent.tools import PROJECT_DIR, get_current_directory, list_files, read_file, write_file

# ------------------------------------------------------------
# Logging setup
# ------------------------------------------------------------

logger = logging.getLogger(__name__)


def setup_logging() -> None:
    """Configure logging for the application."""
    log_level = getattr(logging, settings.log_level.upper(), logging.INFO)

    # Create formatters
    console_formatter = logging.Formatter(
        "%(asctime)s - %(levelname)s - %(message)s", datefmt="%H:%M:%S"
    )
    file_formatter = logging.Formatter("%(asctime)s - %(name)s - %(levelname)s - %(message)s")

    # Console handler
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(log_level)
    console_handler.setFormatter(console_formatter)

    # File handler
    file_handler = logging.FileHandler(settings.log_file, encoding="utf-8")
    file_handler.setLevel(logging.DEBUG)
    file_handler.setFormatter(file_formatter)

    # Configure root logger for agent package
    agent_logger = logging.getLogger("agent")
    agent_logger.setLevel(logging.DEBUG if settings.debug else log_level)
    agent_logger.addHandler(console_handler)
    agent_logger.addHandler(file_handler)


# Initialize logging
setup_logging()

# ------------------------------------------------------------
# Environment / debug setup
# ------------------------------------------------------------

load_dotenv()

_debug = settings.debug
set_debug(_debug)
set_verbose(_debug)

# ------------------------------------------------------------
# LLMs and coder agent
# ------------------------------------------------------------

# Base LLM (no tools)
# Pass API key from settings if available, otherwise ChatGroq will use GROQ_API_KEY env var
llm_kwargs = {"model": settings.llm_model}
if settings.groq_api_key:
    llm_kwargs["api_key"] = settings.groq_api_key

llm = ChatGroq(**llm_kwargs)
logger.info(f"Initialized LLM with model: {settings.llm_model}")

# Tool-enabled LLM for the CODER agent using native tool calling
coder_tools = [write_file, read_file, list_files, get_current_directory]
coder_system = coder_system_prompt()

# Bind tools to the LLM to enable native tool calling
# This tells the model to use JSON tool calls instead of text-based format
llm_with_tools = llm.bind_tools(coder_tools)

# Use langgraph's create_react_agent with the tool-bound model
coder_agent_runnable = create_react_agent(
    model=llm_with_tools,
    tools=coder_tools,
    prompt=coder_system,
)


def parse_xml_tool_call(content: str, default_filepath: str) -> str | None:
    """
    Parse XML-format tool calls from content or error messages.

    Handles: <function=write_file {"filename": "...", "content": "..."}>
    Returns the result of the tool call, or None if parsing failed.
    """
    import re

    if not content:
        return None

    # Try to extract filename and content using multiple patterns
    patterns = [
        # Pattern 1: JSON in the function tag
        (r'"filename":\s*"([^"]+)"', r'"content":\s*"((?:[^"\\]|\\.)*)"'),
        # Pattern 2: Looser pattern for escaped content
        (r'"filename"\s*:\s*"([^"]+)"', r'"content"\s*:\s*"(.*?)"(?:\s*\}|\s*\<)'),
    ]

    for filename_pattern, content_pattern in patterns:
        filename_match = re.search(filename_pattern, content)
        content_match = re.search(content_pattern, content, re.DOTALL)

        if filename_match and content_match:
            try:
                filename = filename_match.group(1)
                file_content = content_match.group(1)

                # Unescape common escape sequences
                file_content = (
                    file_content.replace("\\n", "\n")
                    .replace("\\t", "\t")
                    .replace('\\"', '"')
                    .replace("\\'", "'")
                    .replace("\\\\", "\\")
                )

                logger.info(f"Parsed XML tool call for: {filename}")
                result = write_file.invoke({"filename": filename, "content": file_content})
                return result
            except Exception as e:
                logger.warning(f"Failed to execute parsed tool call: {e}")
                continue

    return None


def run_coder_task(task_description: str, filepath: str, existing_content: str) -> str:
    """
    Run a single coder task using the tool-bound LLM.

    This function handles tool calls manually for more robust execution.
    Supports:
    - Native JSON tool calls (preferred)
    - XML-format fallback from response content
    - API error interception for failed_generation parsing

    Returns the result message or raises an exception on failure.
    """
    import re

    from langchain_core.messages import HumanMessage, SystemMessage

    # Build messages
    messages = [
        SystemMessage(content=coder_system),
        HumanMessage(content=coder_prompt(task_description, filepath, existing_content)),
    ]

    try:
        # Invoke the tool-bound LLM
        response = llm_with_tools.invoke(messages)
    except Exception as api_error:
        # ULTIMATE FIX: Intercept API errors that contain failed_generation
        error_str = str(api_error)

        if "failed_generation" in error_str or "<function=" in error_str:
            logger.warning(f"Caught XML tool call error, attempting to parse: {filepath}")

            # Try to parse the failed generation from the error
            result = parse_xml_tool_call(error_str, filepath)
            if result:
                return result

            # If that didn't work, try extracting just the error message body
            try:
                # Look for the error JSON in the string
                error_json_match = re.search(
                    r"\{['\"]error['\"]:\s*\{.*?\}\}", error_str, re.DOTALL
                )
                if error_json_match:
                    # Try to parse and extract failed_generation
                    error_text = error_json_match.group(0).replace("'", '"')
                    result = parse_xml_tool_call(error_text, filepath)
                    if result:
                        return result
            except Exception:
                pass

            logger.error(f"Could not parse failed_generation for {filepath}")

        # Re-raise if we couldn't handle it
        raise

    # Check for native tool calls first (JSON format)
    if hasattr(response, "tool_calls") and response.tool_calls:
        for tool_call in response.tool_calls:
            tool_name = tool_call.get("name", "")
            tool_args = tool_call.get("args", {})

            if tool_name == "write_file":
                result = write_file.invoke(tool_args)
                logger.info(f"Successfully wrote file: {tool_args.get('filename', filepath)}")
                return result
            elif tool_name == "read_file":
                result = read_file.invoke(tool_args)
                return result
            elif tool_name == "list_files":
                result = list_files.invoke(tool_args)
                return result
            elif tool_name == "get_current_directory":
                result = get_current_directory.invoke(tool_args)
                return result

    # Fallback: Parse XML-format tool calls from response content
    content = response.content if hasattr(response, "content") else str(response)

    if content:
        result = parse_xml_tool_call(content, filepath)
        if result:
            return result

        # If content looks like code, write it directly
        content_stripped = content.strip()
        if content_stripped and not content_stripped.startswith("<function"):
            # Remove any XML tags that might be wrapping the content
            content_stripped = re.sub(r"</?function[^>]*>", "", content_stripped).strip()
            if content_stripped:
                result = write_file.invoke({"filename": filepath, "content": content_stripped})
                logger.info(f"Wrote file from content: {filepath}")
                return result

    return "No action taken"


# ------------------------------------------------------------
# Retry decorator for LLM calls
# ------------------------------------------------------------


def create_retry_decorator(max_attempts: int = None):
    """Create a retry decorator with configurable attempts."""
    attempts = max_attempts or settings.max_retries
    return retry(
        stop=stop_after_attempt(attempts),
        wait=wait_exponential(multiplier=1, min=2, max=30),
        retry=retry_if_exception_type((TimeoutError, ConnectionError)),
        before_sleep=before_sleep_log(logger, logging.WARNING),
        reraise=True,
    )


retry_llm = create_retry_decorator()

# ------------------------------------------------------------
# Helper: structured output with fallback
# ------------------------------------------------------------

import json
import re
from typing import TypeVar

from pydantic import BaseModel

T = TypeVar("T", bound=BaseModel)


def invoke_with_structured_output(prompt: str, model_class: type[T]) -> T:
    """
    Invoke LLM with structured output, with fallback for models that don't support it.

    Tries native structured output first, then falls back to JSON parsing from content.
    """
    try:
        # Try native structured output first
        resp = llm.with_structured_output(model_class).invoke(prompt)
        if resp is not None:
            return resp
    except Exception as e:
        error_str = str(e)
        # If the error indicates the model didn't use tool calling, try fallback
        if "tool" in error_str.lower() or "function" in error_str.lower():
            logger.warning(f"Structured output failed, trying JSON fallback: {e}")
        else:
            raise

    # Fallback: Get raw response and parse JSON
    raw_resp = llm.invoke(prompt)
    content = raw_resp.content if hasattr(raw_resp, "content") else str(raw_resp)

    # Try to extract JSON from the response
    # Look for JSON block in markdown code blocks first
    json_match = re.search(r"```(?:json)?\s*([\s\S]*?)\s*```", content)
    if json_match:
        json_str = json_match.group(1)
    else:
        # Try to find JSON object directly
        json_match = re.search(r"\{[\s\S]*\}", content)
        if json_match:
            json_str = json_match.group(0)
        else:
            raise ValueError(f"Could not extract JSON from response: {content[:200]}...")

    # Parse and validate with Pydantic
    data = json.loads(json_str)
    return model_class.model_validate(data)


# ------------------------------------------------------------
# Helper: planner / architect runners
# ------------------------------------------------------------


@retry_llm
def run_planner_only(user_prompt: str) -> Plan:
    """Run only the planner and return a Plan."""
    logger.info("Running planner...")
    resp = invoke_with_structured_output(planner_prompt(user_prompt), Plan)
    logger.info(f"Planner completed: {resp.name}")
    return resp


@retry_llm
def run_planner_and_architect(user_prompt: str) -> tuple[Plan, TaskPlan]:
    """Run planner and architect and return (Plan, TaskPlan)."""
    plan = run_planner_only(user_prompt)

    logger.info("Running architect...")
    task_plan = invoke_with_structured_output(
        architect_prompt(plan=plan.model_dump_json()), TaskPlan
    )

    # Attach original plan for potential downstream use
    task_plan.plan = plan  # type: ignore[attr-defined]

    num_steps = len(task_plan.implementation_steps)
    logger.info(f"Architect completed: {num_steps} implementation steps")

    if _debug:
        logger.debug(f"TaskPlan: {task_plan.model_dump_json(indent=2)}")

    return plan, task_plan


# ------------------------------------------------------------
# Diff preview
# ------------------------------------------------------------


def compute_diff_preview(task_plan: TaskPlan) -> dict:
    """
    Compute which files would be created vs overwritten if we ran the coder.
    """
    new_files: list[str] = []
    existing_files: list[str] = []

    for step in task_plan.implementation_steps:
        file_path = os.path.join(PROJECT_DIR, step.filepath)
        if os.path.exists(file_path):
            existing_files.append(step.filepath)
        else:
            new_files.append(step.filepath)

    return {
        "new_files": sorted(new_files),
        "existing_files": sorted(existing_files),
    }


# ------------------------------------------------------------
# Coder simulation (no tools, no writes)
# ------------------------------------------------------------


def _simulation_prompt(task_description: str, filepath: str, existing_content: str) -> str:
    return f"""
You are simulating the CODER behavior.

Task:
{task_description}

Target file:
{filepath}

Current file content (may be an error message if file does not exist):
{existing_content}

Simulate what the CODER would write into this file to accomplish the task.
Do NOT use tools. Respond with the full hypothetical file contents only.
"""


def simulate_coder_execution(task_plan: TaskPlan) -> list[dict]:
    """
    For each implementation step, simulate coder behavior without actually
    calling tools or writing files.
    """
    simulations: list[dict] = []

    for idx, step in enumerate(task_plan.implementation_steps):
        # Try to read existing file content (best-effort; we allow errors here)
        existing_content = read_file.invoke({"filename": step.filepath})

        prompt = _simulation_prompt(
            task_description=step.task_description,
            filepath=step.filepath,
            existing_content=existing_content,
        )

        resp = llm.invoke(prompt)
        simulation_text = resp.content if hasattr(resp, "content") else str(resp)

        simulations.append(
            {
                "step_index": idx,
                "filepath": step.filepath,
                "task_description": step.task_description,
                "simulation_text": simulation_text,
            }
        )

    return simulations


# ------------------------------------------------------------
# Plan / TaskPlan validation (explicit deps, ordering, cycles)
# ------------------------------------------------------------


def validate_plan_and_taskplan(plan: Plan, task_plan: TaskPlan) -> dict:
    """
    Validate consistency between Plan.files and TaskPlan.implementation_steps.

    Returns:
      - issues: critical problems that must be fixed
      - warnings: non-critical but suspicious patterns
    """
    issues: list[str] = []
    warnings: list[str] = []

    file_paths = [f.path for f in plan.files]
    task_files = [step.filepath for step in task_plan.implementation_steps]

    # --- Validate Plan.files ---
    def validate_plan_files():
        # Duplicate paths
        duplicates = {p for p in file_paths if file_paths.count(p) > 1}
        if duplicates:
            issues.append(f"Duplicate file paths in Plan: {sorted(duplicates)}")

        # Absolute paths
        abs_paths = [p for p in file_paths if os.path.isabs(p)]
        if abs_paths:
            issues.append(f"Absolute paths found (must be relative): {abs_paths}")

        # Directory traversal
        traversal = [p for p in file_paths if ".." in p.split("/")]
        if traversal:
            issues.append(f"Illegal '../' in file paths: {traversal}")

        # Empty paths
        empty_paths = [p for p in file_paths if not p.strip()]
        if empty_paths:
            issues.append("Empty file paths found in Plan.")

    validate_plan_files()

    # --- Validate TaskPlan basic structure ---
    def validate_task_files():
        # Unknown files
        unknown = [p for p in task_files if p not in file_paths]
        if unknown:
            issues.append(f"Tasks refer to files not in Plan.files: {unknown}")

        # Missing tasks
        missing = [p for p in file_paths if p not in task_files]
        if missing:
            warnings.append(f"No tasks found for these Plan files: {missing}")

        # Empty descriptions
        empty_desc = [
            step.filepath
            for step in task_plan.implementation_steps
            if not step.task_description.strip()
        ]
        if empty_desc:
            issues.append(f"Empty task descriptions for files: {empty_desc}")

    validate_task_files()

    # --- Validate explicit dependencies ---
    def validate_dependencies():
        invalid_deps: list[tuple[str, str]] = []
        for step in task_plan.implementation_steps:
            for dep in step.depends_on_files:
                if dep not in file_paths:
                    invalid_deps.append((step.filepath, dep))

        if invalid_deps:
            issues.append(
                "Invalid dependencies found: "
                + ", ".join([f"{f} depends on {d}" for f, d in invalid_deps])
            )

    validate_dependencies()

    # --- Validate ordering: tasks must appear AFTER dependencies ---
    def validate_ordering():
        task_index = {step.filepath: idx for idx, step in enumerate(task_plan.implementation_steps)}
        ordering_violations: list[str] = []

        for step in task_plan.implementation_steps:
            current_idx = task_index[step.filepath]
            for dep in step.depends_on_files:
                if dep not in task_index:
                    continue  # already handled as invalid dep
                dep_idx = task_index[dep]
                if dep_idx > current_idx:
                    ordering_violations.append(
                        f"Task '{step.filepath}' appears BEFORE its dependency '{dep}'"
                    )

        if ordering_violations:
            issues.append("Ordering violations detected: " + "; ".join(ordering_violations))

    validate_ordering()

    # --- Detect cycles in explicit dependency graph ---
    def validate_cycles():
        graph = {
            step.filepath: set(step.depends_on_files) for step in task_plan.implementation_steps
        }

        indegree = dict.fromkeys(graph, 0)
        for node, deps in graph.items():
            for d in deps:
                if d in indegree:
                    indegree[d] += 1

        queue = deque([n for n in indegree if indegree[n] == 0])
        visited: list[str] = []

        while queue:
            node = queue.popleft()
            visited.append(node)
            for dep in graph[node]:
                if dep in indegree:
                    indegree[dep] -= 1
                    if indegree[dep] == 0:
                        queue.append(dep)

        if len(visited) != len(graph):
            cycle_nodes = [n for n in indegree if indegree[n] > 0]
            issues.append(f"Dependency cycle detected among: {cycle_nodes}")

    validate_cycles()

    return {"issues": issues, "warnings": warnings}


# ------------------------------------------------------------
# Dependency graph utilities (explicit deps only)
# ------------------------------------------------------------


def build_dependency_graph(task_plan: TaskPlan) -> dict[str, set[str]]:
    """
    Build a dependency graph from explicit depends_on_files.
    node -> set of nodes it depends on.
    """
    graph: dict[str, set[str]] = {}
    for step in task_plan.implementation_steps:
        graph[step.filepath] = set(step.depends_on_files)
    return graph


def print_dependency_graph(graph: dict[str, set[str]]) -> None:
    """Pretty-print the dependency graph."""
    if not graph:
        print("(empty graph)")
        return

    for node, deps in graph.items():
        if deps:
            print(f"{node}: depends on {sorted(deps)}")
        else:
            print(f"{node}: [no dependencies]")


def topo_sort_with_cycle_detection(
    graph: dict[str, set[str]],
) -> tuple[list[str], list[str] | None]:
    """
    Topologically sort the graph.
    Returns (order, cycle_nodes_or_None).
    """
    indegree = dict.fromkeys(graph, 0)
    for node, deps in graph.items():
        for d in deps:
            if d in indegree:
                indegree[d] += 1

    queue = deque([n for n in indegree if indegree[n] == 0])
    order: list[str] = []

    while queue:
        node = queue.popleft()
        order.append(node)
        for dep in graph[node]:
            if dep in indegree:
                indegree[dep] -= 1
                if indegree[dep] == 0:
                    queue.append(dep)

    if len(order) != len(graph):
        cycle_nodes = [n for n in indegree if indegree[n] > 0]
        return order, cycle_nodes

    return order, None


# ------------------------------------------------------------
# Execution waves (for dep-aware execution)
# ------------------------------------------------------------


def compute_execution_waves(task_plan: TaskPlan) -> list[list[str]]:
    """
    Given explicit dependencies, compute execution waves (levels).
    Each wave contains tasks that can run in parallel.

    Tasks with no dependencies are in wave 0.
    Tasks whose dependencies are in wave N are in wave N+1.
    """
    graph = build_dependency_graph(task_plan)

    if not graph:
        return []

    # Indegree = number of dependencies each node has
    # A node can execute when all its dependencies (indegree) are satisfied
    indegree = {node: len(deps) for node, deps in graph.items()}

    # Start with nodes that have no dependencies (indegree == 0)
    queue = deque([n for n in indegree if indegree[n] == 0])
    waves: list[list[str]] = []

    processed: set[str] = set()

    while queue:
        # Current wave: all nodes ready to execute
        wave = list(queue)
        waves.append(wave)
        processed.update(wave)

        next_queue: list[str] = []
        for node in wave:
            # Find nodes that depend on 'node' and decrement their indegree
            for candidate, deps in graph.items():
                if node in deps and candidate not in processed:
                    indegree[candidate] -= 1
                    if indegree[candidate] == 0:
                        next_queue.append(candidate)

        queue = deque(next_queue)

    # Check if all nodes were processed (detect cycles)
    if len(processed) != len(graph):
        logger.warning(
            f"Not all tasks could be scheduled. Possible cycle. "
            f"Processed: {len(processed)}, Total: {len(graph)}"
        )

    return waves


# ------------------------------------------------------------
# Dependency-aware execution (parallel, failure-aware)
# ------------------------------------------------------------


def run_dependency_aware_execution(task_plan: TaskPlan, max_workers: int = 4) -> dict:
    """
    Run tasks in dependency-respecting waves.
    Each wave runs in parallel.
    If any task fails, execution stops and dependent tasks are skipped.
    """
    waves = compute_execution_waves(task_plan)
    wave_profiles: list[dict] = []

    for i, wave in enumerate(waves):
        logger.info(f"Running Wave {i}: {wave}")

        wave_steps = [
            (filepath, next(s for s in task_plan.implementation_steps if s.filepath == filepath))
            for filepath in wave
        ]

        results: list[dict] = []

        def run_single(filepath: str, step) -> dict:
            try:
                from agent.incremental import mark_file_built, should_rebuild_file

                start = time.time()

                existing_content = read_file.invoke({"filename": filepath})

                # Check if rebuild is needed (incremental build)
                if not should_rebuild_file(filepath, step.task_description, existing_content):
                    duration = time.time() - start
                    return {
                        "filepath": filepath,
                        "duration": duration,
                        "error": None,
                        "skipped": True,
                    }

                # Use the robust run_coder_task function
                run_coder_task(step.task_description, filepath, existing_content)

                # Mark as built for future runs
                mark_file_built(filepath, step.task_description, existing_content)

                duration = time.time() - start
                return {"filepath": filepath, "duration": duration, "error": None, "skipped": False}
            except Exception as e:
                return {"filepath": filepath, "duration": 0.0, "error": str(e), "skipped": False}

        with ThreadPoolExecutor(max_workers=max_workers) as executor:
            futures = {executor.submit(run_single, fp, step): fp for fp, step in wave_steps}
            for future in as_completed(futures):
                results.append(future.result())

        failed = [r for r in results if r["error"]]

        if failed:
            logger.error("FAILURE DETECTED — Halting execution")
            for f in failed:
                logger.error(f"  Task failed: {f['filepath']}")
                logger.error(f"    Reason: {f['error']}")

            skipped: list[str] = []
            for later_wave in waves[i + 1 :]:
                skipped.extend(later_wave)

            if skipped:
                logger.warning("Skipped dependent tasks:")
                for s in skipped:
                    logger.warning(f"  - {s}")

            return {
                "status": "FAILED",
                "failed_tasks": failed,
                "skipped_tasks": skipped,
                "completed_waves": wave_profiles,
            }

        wave_profiles.append(
            {
                "wave_index": i,
                "filepaths": wave,
                "tasks": results,
            }
        )

    return {
        "status": "SUCCESS",
        "completed_waves": wave_profiles,
    }


# ------------------------------------------------------------
# Profiling: measure coder execution sequentially
# ------------------------------------------------------------


def profile_coder_execution(user_prompt: str, recursion_limit: int = 100) -> dict:
    """
    Run planner + architect + coder sequentially and measure per-step timing.
    Does not use LangGraph; runs a linear simulation.
    """
    plan, task_plan = run_planner_and_architect(user_prompt)

    step_profiles: list[dict] = []
    start_total = time.time()

    for idx, step in enumerate(task_plan.implementation_steps):
        step_start = time.time()

        existing_content = read_file.invoke({"filename": step.filepath})

        try:
            run_coder_task(step.task_description, step.filepath, existing_content)
            error = None
        except Exception as e:
            error = str(e)

        duration = time.time() - step_start

        step_profiles.append(
            {
                "step_index": idx,
                "filepath": step.filepath,
                "duration": duration,
                "error": error,
            }
        )

    total_duration = time.time() - start_total

    return {
        "status": "SUCCESS",
        "total_duration": total_duration,
        "steps": step_profiles,
        "plan": plan.model_dump(),
        "task_plan": task_plan.model_dump(),
    }


# ------------------------------------------------------------
# LangGraph planner / architect / coder nodes
# ------------------------------------------------------------


def planner_agent(state: dict) -> dict:
    """Converts user prompt into a structured Plan."""
    try:
        user_prompt = state["user_prompt"]
        resp = invoke_with_structured_output(planner_prompt(user_prompt), Plan)
        return {"plan": resp}
    except Exception as e:
        logger.error(f"Error in planner_agent: {e}")
        raise


# Help function for architect_agent
def generate_validated_taskplan(plan: Plan, max_attempts: int = 3) -> TaskPlan:
    """
    Ask the Architect to generate a TaskPlan.
    Validate it.
    If invalid, regenerate up to max_attempts times.
    """
    for attempt in range(1, max_attempts + 1):
        logger.info(f"[Architect] Attempt {attempt}/{max_attempts}")

        try:
            task_plan = invoke_with_structured_output(
                architect_prompt(plan=plan.model_dump_json()), TaskPlan
            )
        except Exception as e:
            logger.warning(f"Architect attempt {attempt} failed: {e}")
            continue

        # Attach original plan
        task_plan.plan = plan  # type: ignore[attr-defined]

        # Validate
        report = validate_plan_and_taskplan(plan, task_plan)

        if not report["issues"]:
            logger.info("[Architect] TaskPlan validated successfully.")
            return task_plan

        logger.warning("[Architect] Validation failed:")
        for issue in report["issues"]:
            logger.warning(f"  - {issue}")
        logger.info("Retrying…")

    raise ValueError(f"Architect failed to produce a valid TaskPlan after {max_attempts} attempts.")


def architect_agent(state: dict) -> dict:
    """Creates a validated TaskPlan from Plan."""
    try:
        plan: Plan = state["plan"]

        task_plan = generate_validated_taskplan(plan)

        if _debug:
            logger.debug(f"Architect TaskPlan: {task_plan.model_dump_json()}")

        return {"task_plan": task_plan}

    except Exception as e:
        logger.error(f"Error in architect_agent: {e}")
        raise


def coder_agent(state: dict) -> dict:
    """LangGraph tool-using coder agent."""
    try:
        coder_state: CoderState | None = state.get("coder_state")  # type: ignore[assignment]
        if coder_state is None:
            coder_state = CoderState(task_plan=state["task_plan"], current_step_idx=0)

        steps = coder_state.task_plan.implementation_steps
        if coder_state.current_step_idx >= len(steps):
            return {"coder_state": coder_state, "status": "DONE"}

        current_task = steps[coder_state.current_step_idx]

        existing_content = read_file.invoke({"filename": current_task.filepath})
        coder_state.current_file_content = existing_content

        user_prompt = coder_prompt(
            current_task.task_description,
            current_task.filepath,
            existing_content,
        )

        result = coder_agent_runnable.invoke(
            {"messages": [{"role": "user", "content": user_prompt}]}
        )

        if _debug:
            logger.debug(f"Coder agent result: {result}")

        coder_state.current_step_idx += 1
        return {"coder_state": coder_state}
    except Exception as e:
        logger.error(f"Error in coder_agent: {e}")
        raise


# ------------------------------------------------------------
# Build LangGraph
# ------------------------------------------------------------

graph = StateGraph(dict)

graph.add_node("planner", planner_agent)
graph.add_node("architect", architect_agent)
graph.add_node("coder", coder_agent)

graph.add_edge("planner", "architect")
graph.add_edge("architect", "coder")

graph.add_conditional_edges(
    "coder",
    lambda s: "END" if s.get("status") == "DONE" else "coder",
    {"END": END, "coder": "coder"},
)

graph.set_entry_point("planner")
agent = graph.compile()

# ------------------------------------------------------------
# CLI entry (for direct testing)
# ------------------------------------------------------------

if __name__ == "__main__":
    try:
        user_prompt = input("Enter your project prompt: ")
        result = agent.invoke({"user_prompt": user_prompt}, {"recursion_limit": 100})
        logger.info(f"Final State: {result}")
    except KeyboardInterrupt:
        logger.info("Operation cancelled by user.")
        sys.exit(0)
