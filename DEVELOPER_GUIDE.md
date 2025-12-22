# 🧑‍💻 Developer Guide: Understanding App-Builder

Welcome! This guide explains how App-Builder works from the ground up. Whether you're a fresh developer or just new to this project, this document will help you understand the complete workflow.

---

## 📋 Table of Contents

1. [What is App-Builder?](#what-is-app-builder)
2. [Project Structure](#project-structure)
3. [Core Concepts](#core-concepts)
4. [The Pipeline: How Code Gets Generated](#the-pipeline-how-code-gets-generated)
5. [Key Components Deep Dive](#key-components-deep-dive)
6. [Running the Project](#running-the-project)
7. [Adding New Features](#adding-new-features)
8. [Common Patterns](#common-patterns)

---

## What is App-Builder?

App-Builder is an **AI-powered code generator**. You give it a description like "Build a todo app with React", and it:

1. **Plans** the project structure
2. **Designs** what each file should contain
3. **Writes** the actual code for each file

It uses Large Language Models (LLMs) like Groq's Llama or Google's Gemini to do the "thinking".

### Why is it special?

- **Multi-stage pipeline**: Different AI agents handle different tasks
- **Parallel execution**: Multiple files can be generated simultaneously  
- **Dependency-aware**: Files are created in the right order (e.g., utility files before components that use them)

---

## Project Structure

```
app-builder/
│
├── agent/                 # 🧠 The brain - all AI logic
│   ├── graph.py          # Main pipeline orchestration (most important!)
│   ├── states.py         # Data models (Plan, TaskPlan)
│   ├── prompts.py        # Text prompts sent to the AI
│   ├── tools.py          # File operations (read, write)
│   ├── config.py         # Settings from environment
│   ├── providers.py      # LLM providers (Groq, Gemini, etc.)
│   ├── cache.py          # Caching AI responses
│   ├── templates.py      # Pre-built project templates
│   ├── export.py         # Export graphs as diagrams
│   └── incremental.py    # Skip unchanged files
│
├── web/                   # 🌐 Web UI
│   ├── api.py            # FastAPI backend
│   ├── models.py         # API data models
│   └── frontend/         # React app
│
├── tests/                 # ✅ Test files
├── cli.py                # 🖥️ Command-line interface
├── main.py               # Legacy CLI (older version)
└── pyproject.toml        # Dependencies & project config
```

---

## Core Concepts

### 1. LLM (Large Language Model)

An AI model that can understand and generate text. We use it to:
- Understand what the user wants to build
- Plan the file structure
- Write actual code

```python
# Example: Asking the LLM to plan a project
response = llm.invoke("Plan a REST API with user authentication")
```

### 2. Agents

An "agent" is an LLM with a specific job:

| Agent | Job | Input | Output |
|-------|-----|-------|--------|
| **Planner** | Decide what files to create | User prompt | `Plan` (project structure) |
| **Architect** | Design each file's task | `Plan` | `TaskPlan` (detailed tasks) |
| **Coder** | Write the actual code | Task description | File content |

### 3. Tools

Functions the AI can "call" to interact with the system:

```python
# The AI can use these tools:
write_file(filename, content)  # Write code to a file
read_file(filename)            # Read existing file
list_files(directory)          # See what files exist
```

### 4. Dependency Graph

Files often depend on each other. For example:
- `App.jsx` imports `Button.jsx`
- So `Button.jsx` must be created first!

We build a graph to figure out the right order.

---

## The Pipeline: How Code Gets Generated

Here's the step-by-step flow:

```
┌─────────────────────────────────────────────────────────────────┐
│                         USER PROMPT                             │
│         "Build a modern todo app with React"                    │
└───────────────────────────┬─────────────────────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────────────┐
│                    STEP 1: PLANNER                              │
│                                                                 │
│  Input: User's description                                      │
│  Output: Plan with:                                             │
│    - Project name: "TodoApp"                                    │
│    - Description: "A modern todo application"                   │
│    - Tech stack: "React, Vite, CSS"                             │
│    - Files: ["App.jsx", "TodoList.jsx", "styles.css", ...]      │
└───────────────────────────┬─────────────────────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────────────┐
│                    STEP 2: ARCHITECT                            │
│                                                                 │
│  Input: The Plan                                                │
│  Output: TaskPlan with detailed tasks for each file:            │
│    - "App.jsx": "Create main App component with state"          │
│    - "TodoList.jsx": "Create TodoList that displays items"      │
│    - Dependencies: TodoList depends on App                      │
└───────────────────────────┬─────────────────────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────────────┐
│                    STEP 3: VALIDATION                           │
│                                                                 │
│  Check for:                                                     │
│    ✓ All files have tasks                                       │
│    ✓ No circular dependencies (A→B→C→A is bad!)                 │
│    ✓ Dependencies refer to files that exist                     │
└───────────────────────────┬─────────────────────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────────────┐
│                    STEP 4: BUILD WAVES                          │
│                                                                 │
│  Group files by dependency level:                               │
│    Wave 0: ["styles.css"] (no dependencies)                     │
│    Wave 1: ["utils.js"]                                         │
│    Wave 2: ["TodoItem.jsx", "TodoList.jsx"]                     │
│    Wave 3: ["App.jsx"] (depends on everything)                  │
└───────────────────────────┬─────────────────────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────────────┐
│                    STEP 5: CODER (Parallel)                     │
│                                                                 │
│  For each wave:                                                 │
│    - Run all tasks in parallel (using ThreadPoolExecutor)       │
│    - Each task: AI writes the file content                      │
│    - Use tools to save to disk                                  │
│                                                                 │
│  Wave 0: Generate styles.css     ✅                             │
│  Wave 1: Generate utils.js       ✅                             │
│  Wave 2: Generate TodoItem.jsx   ✅  (parallel)                 │
│          Generate TodoList.jsx   ✅  (parallel)                 │
│  Wave 3: Generate App.jsx        ✅                             │
└───────────────────────────┬─────────────────────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────────────┐
│                         OUTPUT                                  │
│         generated_project/ folder with all files                │
└─────────────────────────────────────────────────────────────────┘
```

---

## Key Components Deep Dive

### 1. `agent/graph.py` - The Brain

This is the most important file (~950 lines). Key functions:

```python
# Run the full pipeline
agent.invoke({"user_prompt": "Build a todo app"})

# Run just planner + architect (good for testing)
plan, task_plan = run_planner_and_architect("Build a todo app")

# Build dependency graph
graph = build_dependency_graph(task_plan)
# Returns: {"App.jsx": {"TodoList.jsx"}, "TodoList.jsx": set(), ...}

# Get execution waves
waves = compute_execution_waves(task_plan)
# Returns: [["styles.css"], ["utils.js"], ["TodoItem.jsx", "TodoList.jsx"], ...]

# Execute with dependencies
run_dependency_aware_execution(task_plan, max_workers=4)
```

### 2. `agent/states.py` - Data Models

Pydantic models that define our data structures:

```python
class File:
    path: str      # "src/App.jsx"
    purpose: str   # "Main application component"

class Plan:
    name: str           # "TodoApp"
    description: str    # "A modern todo application"  
    techstack: str      # "React, Vite"
    features: list[str] # ["Add todos", "Mark complete"]
    files: list[File]   # List of files to create

class ImplementationTask:
    filepath: str           # "src/App.jsx"
    task_description: str   # "Create the main App component..."
    depends_on_files: list  # ["src/TodoList.jsx"]

class TaskPlan:
    implementation_steps: list[ImplementationTask]
```

### 3. `agent/prompts.py` - AI Instructions

Contains the text prompts that tell the AI what to do:

```python
planner_prompt = """
You are a software planning expert.
Given a project description, create a structured plan with:
- Project name
- File structure
- Tech stack
...
"""

coder_prompt = """
You are an expert coder.
Given a task description, write the complete file content.
Use the write_file tool to save your work.
...
"""
```

### 4. `agent/tools.py` - File Operations

Secure functions for file I/O:

```python
@tool
def write_file(filename: str, content: str) -> str:
    """Write content to a file."""
    # Security: Prevents writing outside generated_project/
    # Validates path doesn't escape (no ../../../etc)
    
@tool  
def read_file(filename: str) -> str:
    """Read a file's contents."""
```

### 5. `web/api.py` - Web Backend

FastAPI server for the browser UI:

```python
@app.post("/api/build")
async def start_build(request: BuildRequest):
    # Create a background job
    # Return job ID for tracking

@app.websocket("/ws/{job_id}")
async def websocket_progress(websocket, job_id):
    # Send real-time progress updates
    # "Generating file 3 of 10..."
```

---

## Running the Project

### Prerequisites

```bash
# Install uv (Python package manager)
pip install uv

# Clone and setup
git clone <repo>
cd app-builder
uv sync --extra all

# Create .env file
cp .sample_env .env
# Add your API key (GROQ_API_KEY, GOOGLE_API_KEY, etc.)
```

### CLI Usage

```bash
# Build a project
uv run python -m cli build "create a calculator app"

# See the plan without building
uv run python -m cli plan "create a REST API"

# Use a template
uv run python -m cli template fastapi

# View dependencies
uv run python -m cli deps "create a blog" --export mermaid
```

### Web UI

```bash
# Terminal 1: Backend
uv run uvicorn web.api:app --reload --port 8000

# Terminal 2: Frontend
cd web/frontend
npm install
npm run dev

# Open http://localhost:5173
```

### Running Tests

```bash
uv run pytest tests/ -v
```

---

## Adding New Features

### Adding a New LLM Provider

1. Open `agent/providers.py`
2. Create a new class:

```python
class MyNewProvider(LLMProvider):
    def __init__(self, model: Optional[str] = None):
        super().__init__(model or "default-model")
    
    @property
    def llm(self) -> BaseChatModel:
        from langchain_mynew import ChatMyNew
        return ChatMyNew(model=self.model_name)
    
    def invoke(self, prompt: str):
        return self.llm.invoke(prompt)
    
    def invoke_structured(self, prompt: str, schema: Type[T]) -> T:
        return self.llm.with_structured_output(schema).invoke(prompt)
```

3. Register it:
```python
PROVIDERS["mynew"] = MyNewProvider
```

### Adding a New Project Template

1. Open `agent/templates.py`
2. Add a new template:

```python
ProjectTemplate(
    name="my-template",
    display_name="My Custom Template",
    description="A template for XYZ",
    techstack="Python, FastAPI",
    prompt="""
    Create a project with:
    - Feature 1
    - Feature 2
    """,
)
```

### Adding a New CLI Command

1. Open `cli.py`
2. Add a new function with the `@app.command()` decorator:

```python
@app.command()
def mycommand(
    arg: str = typer.Argument(...),
    flag: bool = typer.Option(False, "--flag", "-f"),
) -> None:
    """Description of what this command does."""
    print(f"Running with {arg}, flag={flag}")
```

---

## Common Patterns

### 1. Error Handling with Retries

```python
from tenacity import retry, stop_after_attempt

@retry(stop=stop_after_attempt(3))
def call_llm(prompt):
    return llm.invoke(prompt)
```

### 2. Parallel Execution

```python
from concurrent.futures import ThreadPoolExecutor, as_completed

def run_task(filepath):
    # Generate file...
    return {"filepath": filepath, "success": True}

with ThreadPoolExecutor(max_workers=4) as executor:
    futures = {executor.submit(run_task, fp): fp for fp in filepaths}
    for future in as_completed(futures):
        result = future.result()
        print(f"Completed: {result['filepath']}")
```

### 3. Structured Output from LLM

```python
from pydantic import BaseModel

class MyOutput(BaseModel):
    name: str
    items: list[str]

# Ask LLM to respond in this format
result = llm.with_structured_output(MyOutput).invoke(prompt)
print(result.name, result.items)
```

### 4. Graceful Fallbacks

```python
def invoke_with_fallback(prompt, schema):
    try:
        # Try native structured output
        return llm.with_structured_output(schema).invoke(prompt)
    except Exception:
        # Fall back to parsing JSON from response
        response = llm.invoke(prompt)
        return schema.model_validate_json(response.content)
```

---

## 🆕 December 2025 Improvements

### LangChain 1.2.0 Migration
- Upgraded from LangChain 1.1.x to **1.2.0**
- Migrated from deprecated `create_react_agent` (langgraph) to new `create_agent` API
- Updated `langchain-core` to 1.2.4

### Enhanced Prompts for Complete Projects
- **Planner prompt**: Now requires mandatory files by tech stack (React/Vite, Vanilla JS, Node.js)
- **Architect prompt**: Includes import path validation and detailed task descriptions
- Projects now generate with proper `package.json`, `vite.config.js`, `main.jsx` entry points

### Bug Fixes
| Issue | Root Cause | Fix |
|-------|------------|-----|
| CSS with literal `\n` | JSON parsing path had no unescape logic | Added consistent unescape to both JSON and fallback paths |
| Wrong files in Web UI | API used `plan.files` instead of `task_plan.implementation_steps` | Changed to use architect's actual implementation steps |
| Trailing backslashes | XML fallback parser didn't clean `\` at line endings | Added regex cleanup: `re.sub(r'\\$', '', content)` |
| f-string errors in prompts | Curly braces `{todo}` interpreted as Python vars | Replaced with parentheses `(todo)` |

### Project Isolation
- Each build now creates a unique directory: `generated_projects/{name}_{timestamp}/`
- Prevents cross-build contamination
- Added `get_project_dir()`, `set_project_dir()` functions

### Code Quality Features (December 2025)
- **Syntax Validation**: Added `agent/validation.py` with validators for JS, CSS, HTML, JSON
- **Few-Shot Examples**: Coder prompt now includes working code examples for React, CSS, HTML, and vanilla JS
- **Auto-Validation**: Every written file is automatically validated and warnings logged
- **Self-Healing Loop**: Automatic retry on validation failure with error feedback to LLM (max 2 retries)
- **Enhanced Import Validation**: Checks for malformed imports, missing React hooks imports
- **Unicode Escape Handling**: XML parser now supports `\uXXXX` unicode escapes
- **Regex Markdown Cleanup**: Robust markdown code block stripping in plain LLM fallback
- **Metrics Logging**: Generation timing and method tracking (native_tool_call, xml_fallback, plain_llm_fallback, content_extraction)

### Provider System
- Added **OpenRouter** provider for access to 300+ models via single API
- Default provider: **Groq** (best free tier - 14,400 requests/day)
- Default model: `llama-3.3-70b-versatile`

### Additional Features (December 2025)
- **TypeScript Validation**: TS-specific checks for `any` overuse, missing type annotations
- **Token Usage Tracking**: New `agent/metrics.py` module tracks tokens per file and build totals
- **Generation History**: Build metadata stored in `build_history/history.jsonl`
- **File Diff View**: Track new vs modified files with `get_file_diffs()` and `get_diff_summary()`
- **Live Preview**: API endpoints to preview generated projects (`/api/preview/{job_id}/{path}`)
- **ESLint/Prettier Integration**: `format_with_prettier()` and `run_eslint()` functions (non-blocking)

## Questions?

If you're stuck:

1. **Read the tests** in `tests/` - they show how functions are used
2. **Add debug logging** - set `APP_BUILDER_DEBUG=true` in `.env`
3. **Check the logs** - `app_builder.log` has detailed output
4. **Ask the AI** - seriously, paste error messages into an LLM!

Happy coding! 🚀
