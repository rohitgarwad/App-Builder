"""
Dependency Graph Export Module.

Exports TaskPlan dependency graphs to visual formats:
- Mermaid (for GitHub, documentation)
- GraphViz/DOT (for standalone rendering)
- ASCII (for terminal display)
"""

from pathlib import Path

from agent.states import TaskPlan


def export_mermaid(task_plan: TaskPlan, direction: str = "TD") -> str:
    """
    Export dependency graph as Mermaid diagram.

    Args:
        task_plan: The TaskPlan to visualize.
        direction: Graph direction - TD (top-down), LR (left-right), etc.

    Returns:
        Mermaid diagram string.
    """
    lines = [f"graph {direction}"]

    # Create node definitions with sanitized IDs
    node_ids = {}
    for i, step in enumerate(task_plan.implementation_steps):
        # Create a safe node ID
        node_id = f"node{i}"
        node_ids[step.filepath] = node_id

        # Escape special characters in filepath for display
        display_name = step.filepath.replace('"', '\\"')
        lines.append(f'    {node_id}["{display_name}"]')

    # Add edges for dependencies
    for step in task_plan.implementation_steps:
        target_id = node_ids.get(step.filepath)
        for dep in step.depends_on_files:
            source_id = node_ids.get(dep)
            if source_id and target_id:
                lines.append(f"    {source_id} --> {target_id}")

    # Add styling
    lines.append("")
    lines.append("    %% Styling")
    lines.append("    classDef default fill:#1a1a3a,stroke:#00d9ff,color:#fff")

    return "\n".join(lines)


def export_graphviz(task_plan: TaskPlan, rankdir: str = "TB") -> str:
    """
    Export dependency graph as GraphViz DOT format.

    Args:
        task_plan: The TaskPlan to visualize.
        rankdir: Rank direction - TB (top-bottom), LR (left-right), etc.

    Returns:
        DOT format string.
    """
    lines = [
        "digraph DependencyGraph {",
        f"    rankdir={rankdir};",
        '    node [shape=box, style=filled, fillcolor="#1a1a3a", fontcolor=white, color="#00d9ff"];',
        '    edge [color="#a78bfa"];',
        "",
    ]

    # Create node definitions
    node_ids = {}
    for i, step in enumerate(task_plan.implementation_steps):
        node_id = f"node{i}"
        node_ids[step.filepath] = node_id

        # Escape quotes
        label = step.filepath.replace('"', '\\"')
        lines.append(f'    {node_id} [label="{label}"];')

    lines.append("")

    # Add edges
    for step in task_plan.implementation_steps:
        target_id = node_ids.get(step.filepath)
        for dep in step.depends_on_files:
            source_id = node_ids.get(dep)
            if source_id and target_id:
                lines.append(f"    {source_id} -> {target_id};")

    lines.append("}")

    return "\n".join(lines)


def export_ascii(task_plan: TaskPlan) -> str:
    """
    Export dependency graph as ASCII tree.

    Args:
        task_plan: The TaskPlan to visualize.

    Returns:
        ASCII tree representation.
    """
    lines = ["Dependency Graph", "=" * 40, ""]

    # Build adjacency list (what depends on what)
    dependents: dict[str, list[str]] = {}
    all_files = set()

    for step in task_plan.implementation_steps:
        all_files.add(step.filepath)
        for dep in step.depends_on_files:
            if dep not in dependents:
                dependents[dep] = []
            dependents[dep].append(step.filepath)

    # Find root nodes (no dependencies)
    roots = []
    for step in task_plan.implementation_steps:
        if not step.depends_on_files:
            roots.append(step.filepath)

    # Recursive tree builder
    def build_tree(node: str, prefix: str = "", is_last: bool = True) -> list[str]:
        result = []
        connector = "└── " if is_last else "├── "
        result.append(f"{prefix}{connector}{node}")

        children = dependents.get(node, [])
        child_prefix = prefix + ("    " if is_last else "│   ")

        for i, child in enumerate(children):
            is_child_last = i == len(children) - 1
            result.extend(build_tree(child, child_prefix, is_child_last))

        return result

    # Build from roots
    for i, root in enumerate(roots):
        is_last = i == len(roots) - 1
        lines.extend(build_tree(root, "", is_last))

    # Show orphan files (no deps on them)
    orphans = [f for f in all_files if f not in roots and f not in dependents]
    if orphans:
        lines.append("")
        lines.append("Standalone files:")
        for orphan in orphans:
            lines.append(f"  • {orphan}")

    return "\n".join(lines)


def save_diagram(
    task_plan: TaskPlan,
    output_path: str,
    format: str = "mermaid",
) -> str:
    """
    Save dependency diagram to a file.

    Args:
        task_plan: The TaskPlan to visualize.
        output_path: Path to save the diagram.
        format: Export format - 'mermaid', 'graphviz', 'dot', 'ascii'.

    Returns:
        The generated diagram content.
    """
    format_lower = format.lower()

    if format_lower == "mermaid":
        content = export_mermaid(task_plan)
        # Wrap in markdown code block
        content = f"```mermaid\n{content}\n```"
    elif format_lower in ("graphviz", "dot"):
        content = export_graphviz(task_plan)
    elif format_lower == "ascii":
        content = export_ascii(task_plan)
    else:
        raise ValueError(f"Unknown format: {format}. Use 'mermaid', 'graphviz', or 'ascii'.")

    # Write to file
    path = Path(output_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")

    return content


def get_execution_waves_diagram(task_plan: TaskPlan) -> str:
    """
    Generate a diagram showing execution waves.

    Args:
        task_plan: The TaskPlan to visualize.

    Returns:
        Mermaid diagram showing parallel execution waves.
    """
    from agent.graph import compute_execution_waves

    waves = compute_execution_waves(task_plan)

    lines = ["graph LR"]

    # Create subgraphs for each wave
    node_ids = {}
    for wave_idx, wave in enumerate(waves):
        lines.append(f"    subgraph Wave{wave_idx}[Wave {wave_idx}]")
        for filepath in wave:
            node_id = f"w{wave_idx}_{filepath.replace('/', '_').replace('.', '_')}"
            node_ids[filepath] = node_id
            display = filepath.replace('"', '\\"')
            lines.append(f'        {node_id}["{display}"]')
        lines.append("    end")

    # Add edges between waves
    for step in task_plan.implementation_steps:
        target_id = node_ids.get(step.filepath)
        for dep in step.depends_on_files:
            source_id = node_ids.get(dep)
            if source_id and target_id and source_id != target_id:
                lines.append(f"    {source_id} --> {target_id}")

    # Styling
    lines.append("")
    lines.append("    classDef default fill:#1a1a3a,stroke:#00d9ff,color:#fff")

    return "\n".join(lines)
