"""
Tests for agent/states.py - Pydantic models.

Tests cover:
- Model validation
- Required vs optional fields
- Serialization/deserialization
- Field constraints
"""

import pytest
from pydantic import ValidationError

from agent.states import CoderState, File, ImplementationTask, Plan, TaskPlan


class TestFileModel:
    """Tests for the File model."""

    def test_valid_file(self):
        """Test creating a valid File."""
        file = File(path="src/app.py", purpose="Main application")
        assert file.path == "src/app.py"
        assert file.purpose == "Main application"

    def test_file_requires_path(self):
        """Test that path is required."""
        with pytest.raises(ValidationError):
            File(purpose="Some purpose")  # type: ignore

    def test_file_requires_purpose(self):
        """Test that purpose is required."""
        with pytest.raises(ValidationError):
            File(path="app.py")  # type: ignore

    def test_file_serialization(self):
        """Test File serialization to dict."""
        file = File(path="src/app.py", purpose="Main application")
        data = file.model_dump()

        assert data["path"] == "src/app.py"
        assert data["purpose"] == "Main application"

    def test_file_json_serialization(self):
        """Test File serialization to JSON."""
        file = File(path="src/app.py", purpose="Main application")
        json_str = file.model_dump_json()

        assert "src/app.py" in json_str
        assert "Main application" in json_str


class TestPlanModel:
    """Tests for the Plan model."""

    def test_valid_plan(self, sample_files):
        """Test creating a valid Plan."""
        plan = Plan(
            name="My App",
            description="A cool app",
            techstack="Python, Flask",
            features=["Auth", "Dashboard"],
            files=sample_files,
        )

        assert plan.name == "My App"
        assert len(plan.features) == 2
        assert len(plan.files) == len(sample_files)

    def test_plan_requires_all_fields(self):
        """Test that all required fields must be provided."""
        with pytest.raises(ValidationError):
            Plan(name="My App")  # type: ignore

    def test_plan_features_must_be_list(self):
        """Test that features must be a list."""
        with pytest.raises(ValidationError):
            Plan(
                name="My App",
                description="Description",
                techstack="Python",
                features="Not a list",  # type: ignore
                files=[],
            )

    def test_plan_empty_files_allowed(self):
        """Test that empty files list is allowed."""
        plan = Plan(
            name="My App",
            description="Description",
            techstack="Python",
            features=["Feature"],
            files=[],
        )
        assert plan.files == []

    def test_plan_serialization(self, sample_plan):
        """Test Plan serialization."""
        data = sample_plan.model_dump()

        assert data["name"] == "Test Project"
        assert "files" in data
        assert isinstance(data["files"], list)


class TestImplementationTaskModel:
    """Tests for the ImplementationTask model."""

    def test_valid_task(self):
        """Test creating a valid ImplementationTask."""
        task = ImplementationTask(
            filepath="src/app.py",
            task_description="Create main app",
            depends_on_files=["src/utils.py"],
        )

        assert task.filepath == "src/app.py"
        assert task.task_description == "Create main app"
        assert task.depends_on_files == ["src/utils.py"]

    def test_task_default_dependencies(self):
        """Test that depends_on_files defaults to empty list."""
        task = ImplementationTask(
            filepath="src/app.py",
            task_description="Create main app",
        )

        assert task.depends_on_files == []

    def test_task_requires_filepath(self):
        """Test that filepath is required."""
        with pytest.raises(ValidationError):
            ImplementationTask(task_description="Some task")  # type: ignore

    def test_task_requires_description(self):
        """Test that task_description is required."""
        with pytest.raises(ValidationError):
            ImplementationTask(filepath="app.py")  # type: ignore


class TestTaskPlanModel:
    """Tests for the TaskPlan model."""

    def test_valid_task_plan(self, sample_tasks):
        """Test creating a valid TaskPlan."""
        plan = TaskPlan(implementation_steps=sample_tasks)

        assert len(plan.implementation_steps) == len(sample_tasks)

    def test_task_plan_empty_steps(self):
        """Test TaskPlan with empty steps."""
        plan = TaskPlan(implementation_steps=[])
        assert plan.implementation_steps == []

    def test_task_plan_allows_extra_fields(self):
        """Test that TaskPlan allows extra fields (ConfigDict)."""
        plan = TaskPlan(
            implementation_steps=[],
            extra_field="allowed",  # type: ignore
        )
        assert hasattr(plan, "extra_field")

    def test_task_plan_serialization(self, sample_task_plan):
        """Test TaskPlan serialization."""
        data = sample_task_plan.model_dump()

        assert "implementation_steps" in data
        assert isinstance(data["implementation_steps"], list)


class TestCoderStateModel:
    """Tests for the CoderState model."""

    def test_valid_coder_state(self, sample_task_plan):
        """Test creating a valid CoderState."""
        state = CoderState(
            task_plan=sample_task_plan,
            current_step_idx=0,
        )

        assert state.current_step_idx == 0
        assert state.current_file_content is None

    def test_coder_state_default_step_idx(self, sample_task_plan):
        """Test that current_step_idx defaults to 0."""
        state = CoderState(task_plan=sample_task_plan)
        assert state.current_step_idx == 0

    def test_coder_state_with_content(self, sample_task_plan):
        """Test CoderState with file content."""
        state = CoderState(
            task_plan=sample_task_plan,
            current_step_idx=1,
            current_file_content="# Some content",
        )

        assert state.current_file_content == "# Some content"

    def test_coder_state_requires_task_plan(self):
        """Test that task_plan is required."""
        with pytest.raises(ValidationError):
            CoderState(current_step_idx=0)  # type: ignore


class TestModelInteroperability:
    """Tests for model interoperability and nesting."""

    def test_nested_serialization(self, sample_plan, sample_task_plan):
        """Test that nested models serialize correctly."""
        plan_json = sample_plan.model_dump_json()
        task_plan_json = sample_task_plan.model_dump_json()

        assert "src/main.py" in plan_json
        assert "src/models.py" in task_plan_json

    def test_model_from_dict(self):
        """Test creating models from dictionaries."""
        file_data = {"path": "app.py", "purpose": "Main app"}
        file = File.model_validate(file_data)

        assert file.path == "app.py"
        assert file.purpose == "Main app"

    def test_model_from_json(self):
        """Test creating models from JSON strings."""
        json_str = '{"path": "app.py", "purpose": "Main app"}'
        file = File.model_validate_json(json_str)

        assert file.path == "app.py"
