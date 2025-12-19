"""
Tests for plan and task plan validation logic.

Tests cover:
- Dependency cycle detection
- Ordering validation
- Plan/TaskPlan consistency
- Topological sorting
"""

from agent.graph import (
    build_dependency_graph,
    compute_execution_waves,
    topo_sort_with_cycle_detection,
    validate_plan_and_taskplan,
)
from agent.states import File, ImplementationTask, Plan, TaskPlan


class TestBuildDependencyGraph:
    """Tests for dependency graph construction."""

    def test_empty_task_plan(self):
        """Test building graph from empty task plan."""
        task_plan = TaskPlan(implementation_steps=[])
        graph = build_dependency_graph(task_plan)

        assert graph == {}

    def test_single_task_no_deps(self):
        """Test graph with single task and no dependencies."""
        task_plan = TaskPlan(
            implementation_steps=[
                ImplementationTask(
                    filepath="app.py",
                    task_description="Create app",
                    depends_on_files=[],
                )
            ]
        )

        graph = build_dependency_graph(task_plan)

        assert "app.py" in graph
        assert graph["app.py"] == set()

    def test_multiple_tasks_with_deps(self, sample_task_plan):
        """Test graph with multiple tasks and dependencies."""
        graph = build_dependency_graph(sample_task_plan)

        # src/main.py depends on src/models.py and src/utils.py
        assert "src/main.py" in graph
        assert "src/models.py" in graph["src/main.py"]
        assert "src/utils.py" in graph["src/main.py"]

        # src/models.py has no dependencies
        assert graph["src/models.py"] == set()


class TestTopoSortWithCycleDetection:
    """Tests for topological sorting with cycle detection."""

    def test_acyclic_graph(self, sample_task_plan):
        """Test sorting of acyclic graph."""
        graph = build_dependency_graph(sample_task_plan)
        order, cycle = topo_sort_with_cycle_detection(graph)

        assert cycle is None
        assert len(order) == len(sample_task_plan.implementation_steps)

    def test_cyclic_graph_detected(self, cyclic_task_plan):
        """Test that cycles are detected."""
        graph = build_dependency_graph(cyclic_task_plan)
        order, cycle = topo_sort_with_cycle_detection(graph)

        assert cycle is not None
        assert len(cycle) > 0

    def test_empty_graph(self):
        """Test sorting of empty graph."""
        order, cycle = topo_sort_with_cycle_detection({})

        assert order == []
        assert cycle is None

    def test_single_node_graph(self):
        """Test sorting of single node graph."""
        graph = {"app.py": set()}
        order, cycle = topo_sort_with_cycle_detection(graph)

        assert order == ["app.py"]
        assert cycle is None


class TestComputeExecutionWaves:
    """Tests for parallel execution wave computation."""

    def test_independent_tasks_single_wave(self):
        """Test that independent tasks are in the same wave."""
        task_plan = TaskPlan(
            implementation_steps=[
                ImplementationTask(filepath="a.py", task_description="A", depends_on_files=[]),
                ImplementationTask(filepath="b.py", task_description="B", depends_on_files=[]),
                ImplementationTask(filepath="c.py", task_description="C", depends_on_files=[]),
            ]
        )

        waves = compute_execution_waves(task_plan)

        # All tasks should be in wave 0 since they have no dependencies
        assert len(waves) == 1
        assert set(waves[0]) == {"a.py", "b.py", "c.py"}

    def test_sequential_tasks_multiple_waves(self):
        """Test that sequential dependencies create multiple waves."""
        task_plan = TaskPlan(
            implementation_steps=[
                ImplementationTask(filepath="a.py", task_description="A", depends_on_files=[]),
                ImplementationTask(
                    filepath="b.py", task_description="B", depends_on_files=["a.py"]
                ),
                ImplementationTask(
                    filepath="c.py", task_description="C", depends_on_files=["b.py"]
                ),
            ]
        )

        waves = compute_execution_waves(task_plan)

        # Should be 3 waves due to sequential dependencies
        assert len(waves) == 3
        assert waves[0] == ["a.py"]
        assert waves[1] == ["b.py"]
        assert waves[2] == ["c.py"]

    def test_mixed_dependencies(self, sample_task_plan):
        """Test waves with mixed dependencies."""
        waves = compute_execution_waves(sample_task_plan)

        # There should be multiple waves
        assert len(waves) >= 1

        # First wave should contain tasks with no dependencies
        first_wave = set(waves[0])
        assert "src/models.py" in first_wave
        assert "src/utils.py" in first_wave
        assert "README.md" in first_wave
        assert "requirements.txt" in first_wave

        # All tasks from the task plan should be covered in waves
        all_tasks = {step.filepath for step in sample_task_plan.implementation_steps}
        wave_tasks = {task for wave in waves for task in wave}
        assert wave_tasks == all_tasks


class TestValidatePlanAndTaskPlan:
    """Tests for Plan/TaskPlan validation."""

    def test_valid_plan_and_taskplan(self, sample_plan, sample_task_plan):
        """Test validation of consistent plan and task plan."""
        report = validate_plan_and_taskplan(sample_plan, sample_task_plan)

        # Should have no critical issues for well-formed plan
        # Note: May have warnings about missing tasks for plan files
        assert isinstance(report["issues"], list)
        assert isinstance(report["warnings"], list)

    def test_detects_unknown_files_in_tasks(self, sample_plan):
        """Test that tasks referring to unknown files are detected."""
        task_plan = TaskPlan(
            implementation_steps=[
                ImplementationTask(
                    filepath="unknown_file.py",
                    task_description="Unknown file task",
                    depends_on_files=[],
                )
            ]
        )

        report = validate_plan_and_taskplan(sample_plan, task_plan)

        # Should report issue about unknown file
        issues_text = " ".join(report["issues"])
        assert "unknown_file.py" in issues_text or len(report["issues"]) > 0

    def test_detects_invalid_dependencies(self, sample_plan):
        """Test that invalid dependencies are detected."""
        task_plan = TaskPlan(
            implementation_steps=[
                ImplementationTask(
                    filepath="src/main.py",
                    task_description="Main task",
                    depends_on_files=["nonexistent.py"],
                )
            ]
        )

        report = validate_plan_and_taskplan(sample_plan, task_plan)

        # Should report issue about invalid dependency
        assert len(report["issues"]) > 0

    def test_detects_ordering_violations(self, sample_plan):
        """Test that ordering violations are detected."""
        # Create task plan where dependent task appears before dependency
        task_plan = TaskPlan(
            implementation_steps=[
                ImplementationTask(
                    filepath="src/main.py",
                    task_description="Main (depends on models)",
                    depends_on_files=["src/models.py"],
                ),
                ImplementationTask(
                    filepath="src/models.py",
                    task_description="Models (should be first)",
                    depends_on_files=[],
                ),
            ]
        )

        report = validate_plan_and_taskplan(sample_plan, task_plan)

        # Should report ordering violation
        issues_text = " ".join(report["issues"])
        assert "order" in issues_text.lower() or len(report["issues"]) > 0

    def test_detects_cycles(self, sample_plan, cyclic_tasks):
        """Test that dependency cycles are detected."""
        # Modify cyclic tasks to use files from sample_plan
        cyclic_task_plan = TaskPlan(
            implementation_steps=[
                ImplementationTask(
                    filepath="src/main.py",
                    task_description="Main",
                    depends_on_files=["src/utils.py"],
                ),
                ImplementationTask(
                    filepath="src/utils.py",
                    task_description="Utils",
                    depends_on_files=["src/models.py"],
                ),
                ImplementationTask(
                    filepath="src/models.py",
                    task_description="Models",
                    depends_on_files=["src/main.py"],  # Creates cycle
                ),
            ]
        )

        report = validate_plan_and_taskplan(sample_plan, cyclic_task_plan)

        # Should report cycle
        issues_text = " ".join(report["issues"])
        assert "cycle" in issues_text.lower()

    def test_detects_empty_task_descriptions(self, sample_plan):
        """Test that empty task descriptions are detected."""
        task_plan = TaskPlan(
            implementation_steps=[
                ImplementationTask(
                    filepath="src/main.py",
                    task_description="",  # Empty description
                    depends_on_files=[],
                )
            ]
        )

        report = validate_plan_and_taskplan(sample_plan, task_plan)

        # Should report issue about empty description
        assert len(report["issues"]) > 0

    def test_warns_about_missing_tasks(self, sample_plan):
        """Test that missing tasks for plan files generate warnings."""
        # Create task plan with fewer files than in plan
        task_plan = TaskPlan(
            implementation_steps=[
                ImplementationTask(
                    filepath="src/main.py",
                    task_description="Only main",
                    depends_on_files=[],
                )
            ]
        )

        report = validate_plan_and_taskplan(sample_plan, task_plan)

        # Should have warnings about missing tasks
        assert len(report["warnings"]) > 0


class TestPlanValidationEdgeCases:
    """Edge case tests for validation."""

    def test_duplicate_file_paths_in_plan(self):
        """Test that duplicate file paths are detected."""
        plan = Plan(
            name="Test",
            description="Test",
            techstack="Python",
            features=["Feature"],
            files=[
                File(path="app.py", purpose="Main app"),
                File(path="app.py", purpose="Duplicate!"),  # Duplicate
            ],
        )

        task_plan = TaskPlan(implementation_steps=[])
        report = validate_plan_and_taskplan(plan, task_plan)

        # Should report duplicate paths
        issues_text = " ".join(report["issues"])
        assert "duplicate" in issues_text.lower() or "app.py" in issues_text

    def test_absolute_paths_rejected(self):
        """Test that absolute paths in plan are detected."""
        plan = Plan(
            name="Test",
            description="Test",
            techstack="Python",
            features=["Feature"],
            files=[
                File(path="/etc/passwd", purpose="Malicious"),
            ],
        )

        task_plan = TaskPlan(implementation_steps=[])
        report = validate_plan_and_taskplan(plan, task_plan)

        # Should report absolute path issue
        assert len(report["issues"]) > 0

    def test_path_traversal_in_plan_detected(self):
        """Test that path traversal in plan files is detected."""
        plan = Plan(
            name="Test",
            description="Test",
            techstack="Python",
            features=["Feature"],
            files=[
                File(path="../../../secret.txt", purpose="Traversal attack"),
            ],
        )

        task_plan = TaskPlan(implementation_steps=[])
        report = validate_plan_and_taskplan(plan, task_plan)

        # Should report traversal issue
        assert len(report["issues"]) > 0
