"""
App-Builder CLI - Rich and Typer based command-line interface.

This module provides a modern, user-friendly CLI with:
- Colored output and progress indicators
- Subcommands for different modes
- Better error handling and display
"""

import sys
from pathlib import Path

import typer
from rich.console import Console
from rich.panel import Panel
from rich.progress import Progress, SpinnerColumn, TextColumn
from rich.syntax import Syntax
from rich.table import Table
from rich.tree import Tree

# Create the Typer app
app = typer.Typer(
    name="app-builder",
    help="🚀 AI-Driven Engineering Project Builder",
    add_completion=False,
    rich_markup_mode="rich",
)

console = Console()


def print_header() -> None:
    """Print the application header."""
    console.print(
        Panel.fit(
            "[bold blue]App-Builder[/bold blue] - AI-Driven Project Generator",
            border_style="blue",
        )
    )


def print_json_block(title: str, content: str) -> None:
    """Print a syntax-highlighted JSON block."""
    console.print(f"\n[bold cyan]{title}[/bold cyan]")
    syntax = Syntax(content, "json", theme="monokai", line_numbers=False)
    console.print(syntax)


def print_success(message: str) -> None:
    """Print a success message."""
    console.print(f"[bold green]✓[/bold green] {message}")


def print_error(message: str) -> None:
    """Print an error message."""
    console.print(f"[bold red]✗[/bold red] {message}")


def print_warning(message: str) -> None:
    """Print a warning message."""
    console.print(f"[bold yellow]⚠[/bold yellow] {message}")


@app.command()
def build(
    prompt: str | None = typer.Argument(None, help="Project description prompt"),
    recursion_limit: int = typer.Option(100, "--limit", "-l", help="Recursion limit for agent"),
    workers: int = typer.Option(4, "--workers", "-w", help="Max parallel workers"),
) -> None:
    """
    🏗️  Build a complete project from a prompt.

    This runs the full Planner → Architect → Coder pipeline.
    """
    from agent.graph import agent

    print_header()

    if prompt is None:
        prompt = console.input("[bold]Enter your project prompt:[/bold] ")

    if not prompt.strip():
        print_error("Prompt cannot be empty")
        raise typer.Exit(1)

    console.print(f"\n[dim]Building project from:[/dim] {prompt}\n")

    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        console=console,
    ) as progress:
        task = progress.add_task("[cyan]Running agent pipeline...", total=None)

        try:
            result = agent.invoke(
                {"user_prompt": prompt},
                {"recursion_limit": recursion_limit},
            )
            progress.update(task, completed=True)

            print_success("Project generation complete!")

            if "coder_state" in result:
                steps = result["coder_state"].task_plan.implementation_steps
                console.print(f"\n[dim]Generated {len(steps)} files[/dim]")

        except Exception as e:
            progress.update(task, completed=True)
            print_error(f"Generation failed: {e}")
            raise typer.Exit(1)


@app.command()
def plan(
    prompt: str | None = typer.Argument(None, help="Project description prompt"),
    output: Path | None = typer.Option(None, "--output", "-o", help="Save plan to file"),
) -> None:
    """
    📝 Generate only the project plan (no code execution).

    Runs Planner and Architect to create the project structure.
    """
    from agent.graph import run_planner_and_architect, validate_plan_and_taskplan

    print_header()

    if prompt is None:
        prompt = console.input("[bold]Enter your project prompt:[/bold] ")

    console.print(f"\n[dim]Planning project:[/dim] {prompt}\n")

    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        console=console,
    ) as progress:
        task = progress.add_task("[cyan]Running planner and architect...", total=None)

        try:
            plan, task_plan = run_planner_and_architect(prompt)
            progress.update(task, completed=True)

        except Exception as e:
            progress.update(task, completed=True)
            print_error(f"Planning failed: {e}")
            raise typer.Exit(1)

    # Validate plan-architect sync
    report = validate_plan_and_taskplan(plan, task_plan)
    if report["issues"]:
        console.print("\n[bold red]⚠️ Sync Issues Detected:[/bold red]")
        for issue in report["issues"]:
            print_error(issue)
    if report["warnings"]:
        console.print("\n[bold yellow]Warnings:[/bold yellow]")
        for warning in report["warnings"]:
            console.print(f"  [yellow]• {warning}[/yellow]")

    # Display plan
    print_json_block("Project Plan", plan.model_dump_json(indent=2))
    print_json_block("Implementation Tasks", task_plan.model_dump_json(indent=2))

    # Save to file if requested
    if output:
        output.write_text(plan.model_dump_json(indent=2))
        print_success(f"Plan saved to {output}")


@app.command()
def validate(
    prompt: str | None = typer.Argument(None, help="Project description prompt"),
) -> None:
    """
    ✅ Validate plan consistency and detect issues.

    Checks for cycles, missing dependencies, and other problems.
    """
    from agent.graph import run_planner_and_architect, validate_plan_and_taskplan

    print_header()

    if prompt is None:
        prompt = console.input("[bold]Enter your project prompt:[/bold] ")

    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        console=console,
    ) as progress:
        task = progress.add_task("[cyan]Generating and validating plan...", total=None)

        try:
            plan, task_plan = run_planner_and_architect(prompt)
            report = validate_plan_and_taskplan(plan, task_plan)
            progress.update(task, completed=True)

        except Exception as e:
            progress.update(task, completed=True)
            print_error(f"Validation failed: {e}")
            raise typer.Exit(1)

    console.print("\n[bold]Validation Report[/bold]\n")

    # Issues
    if report["issues"]:
        console.print("[bold red]Issues:[/bold red]")
        for issue in report["issues"]:
            print_error(issue)
    else:
        print_success("No critical issues found")

    # Warnings
    if report["warnings"]:
        console.print("\n[bold yellow]Warnings:[/bold yellow]")
        for warning in report["warnings"]:
            print_warning(warning)
    else:
        print_success("No warnings")


@app.command()
def deps(
    prompt: str | None = typer.Argument(None, help="Project description prompt"),
    export: str | None = typer.Option(
        None, "--export", "-e", help="Export format: mermaid, graphviz, ascii"
    ),
    output: Path | None = typer.Option(None, "--output", "-o", help="Output file path"),
) -> None:
    """
    🌳 Show the dependency graph for a project.

    Visualizes task dependencies as a tree.
    Use --export to save in different formats.
    """
    from agent.graph import (
        build_dependency_graph,
        run_planner_and_architect,
        topo_sort_with_cycle_detection,
    )

    print_header()

    if prompt is None:
        prompt = console.input("[bold]Enter your project prompt:[/bold] ")

    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        console=console,
    ) as progress:
        task = progress.add_task("[cyan]Analyzing dependencies...", total=None)

        try:
            _, task_plan = run_planner_and_architect(prompt)
            graph = build_dependency_graph(task_plan)
            order, cycle = topo_sort_with_cycle_detection(graph)
            progress.update(task, completed=True)

        except Exception as e:
            progress.update(task, completed=True)
            print_error(f"Analysis failed: {e}")
            raise typer.Exit(1)

    # Export if requested
    if export:
        from agent.export import export_ascii, export_graphviz, export_mermaid

        export_lower = export.lower()

        if export_lower == "mermaid":
            content = export_mermaid(task_plan)
            ext = ".md"
        elif export_lower in ("graphviz", "dot"):
            content = export_graphviz(task_plan)
            ext = ".dot"
        elif export_lower == "ascii":
            content = export_ascii(task_plan)
            ext = ".txt"
        else:
            print_error(f"Unknown format: {export}. Use mermaid, graphviz, or ascii.")
            raise typer.Exit(1)

        if output:
            output.write_text(content, encoding="utf-8")
            print_success(f"Exported to {output}")
        else:
            # Default filename
            default_path = Path(f"dependency_graph{ext}")
            default_path.write_text(content, encoding="utf-8")
            print_success(f"Exported to {default_path}")

        console.print(f"\n[bold]Exported Diagram ({export}):[/bold]\n")
        console.print(Syntax(content, "text" if ext == ".txt" else "markdown", theme="monokai"))
        return

    # Create dependency tree
    console.print("\n[bold]Dependency Graph[/bold]\n")

    tree = Tree("[bold blue]Project Files[/bold blue]")
    for node, deps in sorted(graph.items()):
        if deps:
            branch = tree.add(f"[cyan]{node}[/cyan]")
            for dep in sorted(deps):
                branch.add(f"[dim]← {dep}[/dim]")
        else:
            tree.add(f"[green]{node}[/green] [dim](no dependencies)[/dim]")

    console.print(tree)

    # Show execution order
    console.print("\n[bold]Execution Order[/bold]\n")

    if cycle:
        print_error(f"Cycle detected: {' → '.join(cycle)}")
    else:
        table = Table(show_header=True, header_style="bold")
        table.add_column("#", style="dim", width=4)
        table.add_column("File")

        for i, file in enumerate(order, 1):
            table.add_row(str(i), file)

        console.print(table)

    console.print("\n[dim]Tip: Use --export mermaid/graphviz/ascii to export the graph[/dim]")


@app.command()
def simulate(
    prompt: str | None = typer.Argument(None, help="Project description prompt"),
) -> None:
    """
    🎭 Simulate code generation without writing files.

    Shows what the coder would generate for each task.
    """
    from agent.graph import run_planner_and_architect, simulate_coder_execution

    print_header()

    if prompt is None:
        prompt = console.input("[bold]Enter your project prompt:[/bold] ")

    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        console=console,
    ) as progress:
        task = progress.add_task("[cyan]Running simulation...", total=None)

        try:
            _, task_plan = run_planner_and_architect(prompt)
            simulations = simulate_coder_execution(task_plan)
            progress.update(task, completed=True)

        except Exception as e:
            progress.update(task, completed=True)
            print_error(f"Simulation failed: {e}")
            raise typer.Exit(1)

    console.print("\n[bold]Coder Simulation[/bold]\n")

    for sim in simulations:
        console.print(
            Panel(
                f"[bold]Task:[/bold] {sim['task_description']}\n\n"
                f"[dim]{sim['simulation_text']}[/dim]",
                title=f"[cyan]{sim['filepath']}[/cyan]",
                border_style="blue",
            )
        )


@app.command()
def template(
    name: str | None = typer.Argument(None, help="Template name to use"),
    list_all: bool = typer.Option(False, "--list", "-l", help="List available templates"),
    customize: str | None = typer.Option(
        None, "--customize", "-c", help="Additional customization"
    ),
    dry_run: bool = typer.Option(False, "--dry-run", "-d", help="Show prompt without executing"),
) -> None:
    """
    📋 Use pre-built project templates.

    Templates provide optimized prompts for common project types.
    """
    from agent.templates import get_template, get_template_names, list_templates

    print_header()

    # List all templates
    if list_all or name is None:
        console.print("\n[bold]Available Templates[/bold]\n")

        table = Table(show_header=True, header_style="bold cyan")
        table.add_column("Name", style="green")
        table.add_column("Description")
        table.add_column("Tech Stack", style="dim")

        for tmpl in list_templates():
            table.add_row(tmpl.name, tmpl.description, tmpl.techstack)

        console.print(table)
        console.print("\n[dim]Use: app-builder template <name> to use a template[/dim]")
        return

    # Get and use template
    tmpl = get_template(name)
    if tmpl is None:
        print_error(f"Template '{name}' not found")
        console.print(f"[dim]Available: {', '.join(get_template_names())}[/dim]")
        raise typer.Exit(1)

    prompt = tmpl.generate_prompt(customize)

    console.print(f"\n[bold]Template:[/bold] {tmpl.name}")
    console.print(f"[dim]Tech Stack:[/dim] {tmpl.techstack}\n")

    if dry_run:
        console.print("[bold]Generated Prompt:[/bold]\n")
        console.print(Panel(prompt, border_style="blue"))
        return

    # Execute with template prompt
    from agent.graph import agent

    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        console=console,
    ) as progress:
        task = progress.add_task("[cyan]Building from template...", total=None)

        try:
            agent.invoke(
                {"user_prompt": prompt},
                {"recursion_limit": 100},
            )
            progress.update(task, completed=True)
            print_success("Project generation complete!")

        except Exception as e:
            progress.update(task, completed=True)
            print_error(f"Generation failed: {e}")
            raise typer.Exit(1)


@app.command()
def cache(
    clear: bool = typer.Option(False, "--clear", "-c", help="Clear the build cache"),
    stats: bool = typer.Option(False, "--stats", "-s", help="Show cache statistics"),
) -> None:
    """
    💾 Manage the incremental build cache.

    View cache stats or clear cached file hashes.
    """
    from agent.incremental import clear_build_cache, get_hash_cache

    print_header()

    if clear:
        clear_build_cache()
        print_success("Build cache cleared")
        return

    # Show stats
    cache = get_hash_cache()
    cache_stats = cache.get_stats()
    cached_files = cache.get_cached_files()

    console.print("\n[bold]Build Cache Statistics[/bold]\n")

    table = Table(show_header=False)
    table.add_column("Stat", style="cyan")
    table.add_column("Value")

    table.add_row("Cached files", str(cache_stats["cached_files"]))
    table.add_row("Cache file", cache_stats["cache_file"])
    table.add_row("Cache size", f"{cache_stats['cache_size_bytes']} bytes")

    console.print(table)

    if cached_files and stats:
        console.print("\n[bold]Cached Files[/bold]\n")
        for f in cached_files:
            console.print(f"  [dim]•[/dim] {f}")

    console.print("\n[dim]Use --clear to clear the cache[/dim]")


@app.command()
def version() -> None:
    """Show version information."""
    console.print("[bold blue]App-Builder[/bold blue] v0.2.0")
    console.print("[dim]Built with LangGraph, Groq, and Rich[/dim]")
    console.print("[dim]Features: Web UI, Templates, Incremental Builds[/dim]")


def main() -> None:
    """Main entry point for the CLI."""
    try:
        app()
    except KeyboardInterrupt:
        console.print("\n[dim]Operation cancelled by user.[/dim]")
        sys.exit(0)


if __name__ == "__main__":
    main()
