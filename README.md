# 🧠 AI‑Driven Engineering Project Builder

<p align="center">
  <img src="resources/banner.png" alt="App-Builder Banner" width="800">
</p>

[![Python](https://img.shields.io/badge/Python-3.11%2B-blue?style=for-the-badge&logo=python&logoColor=white)](https://python.org)
[![LangChain](https://img.shields.io/badge/LangChain-1.2.0-orange?style=for-the-badge)](https://python.langchain.com/)
[![Ruff](https://img.shields.io/badge/Linting-Ruff-purple?style=for-the-badge)](https://github.com/astral-sh/ruff)
[![Tests](https://img.shields.io/badge/Tests-70%20Passing-success?style=for-the-badge)](tests/)
[![Status](https://img.shields.io/badge/Status-Active-brightgreen?style=for-the-badge)]()

> **A modular, dependency‑aware, parallel‑executing project generator powered by LLMs.**

Takes a natural‑language prompt (e.g., *"Build a modern todo app"*) and orchestrates AI agents to plan, architect, and write the code file-by-file. Features self-validating architecture, parallel execution, Web UI, and multi-provider LLM support.

---

## ✨ Key Features

| Feature | Description |
| :--- | :--- |
| **🤖 Three-Stage Pipeline** | **Planner** → **Architect** → **Coder** with self-validation |
| **⚡ Parallel Execution** | Dependency graph with execution waves for speed |
| **🌐 Web UI** | Browser-based project builder with real-time progress |
| **🔌 Multi-LLM Support** | Groq, OpenRouter, OpenAI, Anthropic, Google Gemini |
| **📋 Project Templates** | FastAPI, Flask, CLI Tool, Data Pipeline, Discord Bot |
| **📊 Graph Export** | Export dependency graphs as Mermaid, GraphViz, ASCII |
| **🔄 Incremental Builds** | Skip unchanged files using hash caching |
| **🖥️ Modern CLI** | Rich terminal UI with Typer |
| **📁 Project Isolation** | Each build in its own `generated_projects/{name}_{timestamp}/` |
| **🛡️ Robust Tool Calling** | Forced tool choice with XML/plain fallback |
| **✅ Code Validation** | Syntax checking for JS, CSS, HTML, JSON, TypeScript |
| **📈 Metrics Logging** | Generation timing, token usage, and method tracking |
| **📦 Export to ZIP** | Download generated projects as ZIP files |
| **👁️ Live Preview** | Preview generated HTML/CSS/JS in browser |
| **🧹 Prettier/ESLint** | Auto-format code with external tools (if available) |

---

## ⚙️ How It Works

```mermaid
graph TD
    User([User Prompt]) --> Planner
    Planner -->|Plan| Architect
    Architect -->|TaskPlan| Validator{Valid?}
    Validator -- No --> Architect
    Validator -- Yes --> Graph[Dependency Graph]
    Graph -->|Wave 1| Executor
    Executor -->|Parallel| Coder1[Coder Agent]
    Executor -->|Parallel| Coder2[Coder Agent]
    Coder1 --> FileSys[(File System)]
    Coder2 --> FileSys[(File System)]
```

---

## 🛠 Installation

```bash
# Install all dependencies
uv sync --extra all
```

### Configure Environment

Create a `.env` file:

```bash
# Choose your provider (groq, openai, anthropic, gemini)
APP_BUILDER_LLM_PROVIDER="groq"
APP_BUILDER_LLM_MODEL="llama-3.3-70b-versatile"

# API Keys (set the one for your provider)
APP_BUILDER_GROQ_API_KEY="your_groq_key"
APP_BUILDER_GOOGLE_API_KEY="your_google_key"  # For Gemini
```

---

## 🧪 Usage & Modes

### 🖥️ CLI Commands

```bash
# Build a project
uv run python -m cli build "create a modern todo app"

# Use a template
uv run python -m cli template fastapi

# Just plan (no execution)
uv run python -m cli plan "create a REST API"

# Show dependencies with export
uv run python -m cli deps "create a dashboard" --export mermaid

# Manage build cache
uv run python -m cli cache          # View stats
uv run python -m cli cache --clear  # Clear cache
```

---

## 🌐 Web UI

Browser-based project builder with real-time progress!

```bash
# Terminal 1: Start backend
uv run uvicorn web.api:app --reload --port 8000

# Terminal 2: Start frontend
cd web/frontend && npm run dev
```

Open http://localhost:5173

### Features
- 📝 Prompt input with template selector
- 📊 Real-time progress via WebSocket
- 📁 File tree viewer with code preview
- 📥 Download project as ZIP

---

## 📊 Graph Export

Export dependency graphs in different formats:

```bash
# Mermaid (for GitHub/docs)
uv run python -m cli deps "create an API" --export mermaid -o deps.md

# GraphViz/DOT
uv run python -m cli deps "create an API" --export graphviz -o deps.dot

# ASCII (terminal)
uv run python -m cli deps "create an API" --export ascii
```

---

## 🔄 Incremental Builds

Skip regenerating unchanged files:

- Uses MD5 hash of (task description + existing content)
- Persists to `.cache/file_hashes.json`
- Automatically enabled for dependency-aware execution

```bash
# View cache stats
uv run python -m cli cache

# Clear cache to force rebuild
uv run python -m cli cache --clear
```

---

## 📋 Project Templates

| Template | Tech Stack |
| :--- | :--- |
| `fastapi` | FastAPI, Pydantic, SQLAlchemy, JWT |
| `flask` | Flask, SQLAlchemy, Jinja2 |
| `cli-tool` | Typer, Rich, Click |
| `data-pipeline` | Pandas, SQLAlchemy, APScheduler |
| `discord-bot` | discord.py, SQLite |

```bash
uv run python -m cli template --list
```

---

## 🔌 LLM Providers

| Provider | Model Examples | Notes |
| :--- | :--- | :--- |
| **Groq** | `llama-3.3-70b-versatile` | Free, fast |
| **Google Gemini** | `gemini-1.5-flash` | Free tier, reliable |
| **OpenAI** | `gpt-4o` | Requires API key |
| **Anthropic** | `claude-3-5-sonnet` | Requires API key |

---

## 🧱 Design Principles

| Principle | Description |
| :--- | :--- |
| **🛡 Reliability First** | Fail fast and transparently on errors |
| **🔗 Explicit Dependencies** | Dependencies declared upfront |
| **⚙️ Deterministic Execution** | Same plan yields same file structure |
| **🔒 Security Hardened** | Path traversal protection, file size limits |

---

## 🧪 Development

```bash
# Run tests (70+ tests)
uv run pytest tests/ -v

# Run linting
uv run ruff check .
```

---

> **💡 Want to contribute?** Check out the [Issues](https://github.com/rohitgarwad/App-Builder/issues) page!