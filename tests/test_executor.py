import pytest
from pathlib import Path
from datetime import datetime
from execution_engine.executor import Executor
from execution_engine.models import Task, Decision


@pytest.fixture
def executor(tmp_path):
    """Executor with temporary project root."""
    return Executor(project_root=tmp_path)


@pytest.fixture
def task():
    """Sample task for testing."""
    return Task(
        id="001",
        name="Test Wiki Edit",
        priority="HIGH",
        status="IN-PROGRESS",
        created=datetime.now(),
        source_page="wiki/CORE/concepts/test-concept",
        description="Test editing a wiki page"
    )


@pytest.fixture
def decision(task):
    """Sample decision."""
    return Decision(
        task_id=task.id,
        decision_type="EXECUTE",
        confidence=0.92,
        reasoning="Routine wiki edit, safe to execute"
    )


def test_executor_initialization(executor, tmp_path):
    """Executor initializes with project_root."""
    assert executor.project_root == tmp_path
    assert executor.git_user == "Claude"


def test_write_file_creates_parent_dirs(executor, tmp_path):
    """write_file() creates parent directories."""
    wiki_path = tmp_path / "wiki" / "CORE" / "concepts"
    result = executor.write_file(
        wiki_path / "test.md",
        "# Test\nContent here"
    )
    assert result is True
    assert (wiki_path / "test.md").exists()
    assert (wiki_path / "test.md").read_text() == "# Test\nContent here"


def test_write_file_handles_nonexistent_parent(executor, tmp_path):
    """write_file() creates deeply nested parent directories."""
    deep_path = tmp_path / "a" / "b" / "c" / "d" / "file.md"
    result = executor.write_file(deep_path, "content")
    assert result is True
    assert deep_path.exists()


def test_update_wiki_page_preserves_frontmatter(executor, tmp_path):
    """update_wiki_page() preserves YAML frontmatter."""
    wiki_file = tmp_path / "wiki" / "test.md"
    original = """---
type: concept
updated: 2026-05-09
---

# Original Title

Original content."""
    executor.write_file(wiki_file, original)

    result = executor.update_wiki_page(
        wiki_file,
        old_str="Original content.",
        new_str="Updated content."
    )
    assert result is True
    updated = wiki_file.read_text()
    assert "type: concept" in updated
    assert "Updated content." in updated
    assert "Original content." not in updated


def test_update_wiki_page_missing_old_str(executor, tmp_path):
    """update_wiki_page() returns False if old_str not found."""
    wiki_file = tmp_path / "wiki" / "test.md"
    executor.write_file(wiki_file, "# Test\n\nContent")

    result = executor.update_wiki_page(
        wiki_file,
        old_str="nonexistent text",
        new_str="replacement"
    )
    assert result is False


def test_git_add(executor, tmp_path):
    """git_add() stages file."""
    # Initialize git repo in tmp_path
    import subprocess
    subprocess.run(["git", "init"], cwd=tmp_path, capture_output=True)
    subprocess.run(["git", "config", "user.email", "test@example.com"], cwd=tmp_path, capture_output=True)
    subprocess.run(["git", "config", "user.name", "Test User"], cwd=tmp_path, capture_output=True)

    test_file = tmp_path / "test.txt"
    test_file.write_text("test content")

    result = executor.git_add(test_file)
    assert result is True


def test_git_commit(executor, tmp_path, task, decision):
    """git_commit() creates commit with audit message."""
    # Initialize git repo
    import subprocess
    subprocess.run(["git", "init"], cwd=tmp_path, capture_output=True)
    subprocess.run(["git", "config", "user.email", "test@example.com"], cwd=tmp_path, capture_output=True)
    subprocess.run(["git", "config", "user.name", "Test User"], cwd=tmp_path, capture_output=True)

    test_file = tmp_path / "test.txt"
    test_file.write_text("test content")
    executor.git_add(test_file)

    result = executor.git_commit(
        message="Test commit",
        task_id=task.id,
        confidence=decision.confidence
    )
    assert result is True

    # Verify commit was created
    log_result = subprocess.run(
        ["git", "log", "--oneline"],
        cwd=tmp_path,
        capture_output=True,
        text=True
    )
    assert "Test commit" in log_result.stdout


def test_mark_twq_done(executor, tmp_path):
    """mark_twq_done() updates TWQ status to DONE."""
    twq_file = tmp_path / "TWQ" / "001-test-task.md"
    twq_content = """---
id: 001
name: Test Task
priority: HIGH
status: IN-PROGRESS
created: 2026-05-09
source: wiki/CORE/concepts/test
---

Task description."""
    executor.write_file(twq_file, twq_content)

    result = executor.mark_twq_done(twq_file)
    assert result is True

    updated = twq_file.read_text()
    assert "status: DONE" in updated
    assert "status: IN-PROGRESS" not in updated


def test_create_design_doc(executor, tmp_path):
    """create_design_doc() generates design spec markdown."""
    doc_path = tmp_path / "docs" / "specs" / "2026-05-09-feature.md"

    result = executor.create_design_doc(
        path=doc_path,
        title="Feature Spec",
        content="## Design\n\nFeature details here.",
        version="1.0"
    )
    assert result is True
    assert doc_path.exists()

    content = doc_path.read_text()
    assert "title: Feature Spec" in content
    assert "version: 1.0" in content
    assert "Feature details here." in content
