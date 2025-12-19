"""
Project Templates for App-Builder.

Pre-defined templates for common project types to speed up generation.
"""

from dataclasses import dataclass, field


@dataclass
class ProjectTemplate:
    """Template for a project type."""

    name: str
    description: str
    techstack: str
    base_prompt: str
    features: list[str] = field(default_factory=list)
    files: list[str] = field(default_factory=list)

    def generate_prompt(self, user_customization: str | None = None) -> str:
        """Generate a full prompt from the template."""
        prompt = self.base_prompt
        if user_customization:
            prompt += f"\n\nAdditional requirements:\n{user_customization}"
        return prompt


# Pre-built templates
TEMPLATES: dict[str, ProjectTemplate] = {
    "fastapi": ProjectTemplate(
        name="FastAPI REST API",
        description="A production-ready REST API with FastAPI",
        techstack="Python, FastAPI, Pydantic, SQLAlchemy, PostgreSQL",
        base_prompt="""Create a production-ready REST API using FastAPI with:
- Proper project structure with routers, models, schemas, and services
- SQLAlchemy ORM with async support
- Pydantic schemas for request/response validation
- JWT authentication with password hashing
- CRUD operations for a sample resource
- Database migrations setup with Alembic
- Environment-based configuration
- Health check endpoint
- Proper error handling and logging""",
        features=[
            "JWT Authentication",
            "SQLAlchemy ORM",
            "Pydantic Validation",
            "CRUD Operations",
            "Database Migrations",
        ],
        files=[
            "app/__init__.py",
            "app/main.py",
            "app/config.py",
            "app/database.py",
            "app/models/base.py",
            "app/schemas/base.py",
            "app/routers/__init__.py",
            "app/services/__init__.py",
            "requirements.txt",
            "README.md",
        ],
    ),
    "flask": ProjectTemplate(
        name="Flask Web Application",
        description="A Flask web application with blueprints",
        techstack="Python, Flask, SQLAlchemy, Jinja2",
        base_prompt="""Create a Flask web application with:
- Blueprint-based modular structure
- SQLAlchemy database integration
- Flask-Login for user authentication
- Jinja2 templates with a base layout
- Static files setup (CSS, JS)
- Configuration management
- Flash messages for user feedback
- Basic CRUD for a sample resource""",
        features=[
            "Blueprints",
            "SQLAlchemy",
            "User Authentication",
            "Jinja2 Templates",
        ],
        files=[
            "app/__init__.py",
            "app/config.py",
            "app/models.py",
            "app/auth/__init__.py",
            "app/main/__init__.py",
            "app/templates/base.html",
            "app/static/css/style.css",
            "requirements.txt",
            "run.py",
        ],
    ),
    "cli-tool": ProjectTemplate(
        name="CLI Tool",
        description="A command-line tool with Typer and Rich",
        techstack="Python, Typer, Rich, Click",
        base_prompt="""Create a CLI tool using Typer and Rich with:
- Multiple subcommands
- Rich console output with tables and panels
- Progress bars for long operations
- Configuration file support (TOML/YAML)
- Logging setup
- Proper error handling
- Help text and documentation
- Version command""",
        features=[
            "Subcommands",
            "Rich Output",
            "Progress Bars",
            "Config Files",
        ],
        files=[
            "src/__init__.py",
            "src/main.py",
            "src/commands/__init__.py",
            "src/config.py",
            "src/utils.py",
            "pyproject.toml",
            "README.md",
        ],
    ),
    "data-pipeline": ProjectTemplate(
        name="Data Pipeline",
        description="An ETL data pipeline with scheduling",
        techstack="Python, Pandas, SQLAlchemy, APScheduler",
        base_prompt="""Create a data pipeline with:
- Extract, Transform, Load (ETL) structure
- Multiple data source connectors
- Data validation and cleaning
- Scheduling with APScheduler
- Progress tracking and logging
- Error handling and retry logic
- Configuration management
- Sample pipeline for CSV to database""",
        features=[
            "ETL Structure",
            "Scheduling",
            "Multiple Sources",
            "Validation",
        ],
        files=[
            "pipeline/__init__.py",
            "pipeline/extractors/__init__.py",
            "pipeline/transformers/__init__.py",
            "pipeline/loaders/__init__.py",
            "pipeline/scheduler.py",
            "pipeline/config.py",
            "run_pipeline.py",
            "requirements.txt",
        ],
    ),
    "discord-bot": ProjectTemplate(
        name="Discord Bot",
        description="A Discord bot with slash commands",
        techstack="Python, discord.py, SQLite",
        base_prompt="""Create a Discord bot with:
- Slash commands using discord.py
- Cog-based modular structure
- SQLite database for persistence
- Configuration from environment variables
- Logging and error handling
- Sample commands (ping, help, etc.)
- Event handlers (on_ready, on_message)
- Admin-only commands with permission checks""",
        features=[
            "Slash Commands",
            "Cogs",
            "Database",
            "Permissions",
        ],
        files=[
            "bot/__init__.py",
            "bot/main.py",
            "bot/cogs/admin.py",
            "bot/cogs/general.py",
            "bot/database.py",
            "bot/config.py",
            "run.py",
            "requirements.txt",
        ],
    ),
}


def get_template(name: str) -> ProjectTemplate | None:
    """Get a template by name."""
    return TEMPLATES.get(name.lower())


def list_templates() -> list[ProjectTemplate]:
    """Get all available templates."""
    return list(TEMPLATES.values())


def get_template_names() -> list[str]:
    """Get all template names."""
    return list(TEMPLATES.keys())
