import pytest
from pathlib import Path
from datetime import datetime
from unittest.mock import MagicMock, patch
from execution_engine.engine import ExecutionEngine


@pytest.fixture
def execution_engine(tmp_path):
    """ExecutionEngine with temporary project root."""
    return ExecutionEngine(project_root=tmp_path)


@pytest.fixture
def setup_twq_files(tmp_path):
    """Create sample TWQ files for testing."""
    twq_dir = tmp_path / "TWQ"
    twq_dir.mkdir()

    # High-priority READY task
    task1 = twq_dir / "001-wiki-audit.md"
    task1.write_text("""---
id: 001
name: Wiki Audit
priority: HIGH
status: READY
created: 2026-05-09
source: wiki/CORE/concepts/test
---

Audit wiki pages.""")

    # Medium-priority READY task
    task2 = twq_dir / "002-file-cleanup.md"
    task2.write_text("""---
id: 002
name: File Cleanup
priority: MEDIUM
status: READY
created: 2026-05-09
source: wiki/CORE/concepts/test
---

Cleanup raw files.""")


def test_execution_engine_initialization(execution_engine, tmp_path):
    """ExecutionEngine initializes with components."""
    assert execution_engine.project_root == tmp_path
    assert execution_engine.orchestrator is not None
    assert execution_engine.context_loader is not None
    assert execution_engine.reasoning_engine is not None
    assert execution_engine.executor is not None
    assert execution_engine.audit_trail is not None
    assert execution_engine.escalation_handler is not None
    assert execution_engine.reporter is not None


def test_run_execution_cycle_empty_queue(execution_engine, tmp_path):
    """run_execution_cycle() handles empty task queue."""
    # Create empty TWQ directory
    (tmp_path / "TWQ").mkdir()

    result = execution_engine.run_execution_cycle()
    assert isinstance(result, dict)
    assert "executed" in result
    assert "escalated" in result
    assert result["executed"] == 0
    assert result["escalated"] == 0


def test_run_execution_cycle_with_tasks(execution_engine, tmp_path, setup_twq_files):
    """run_execution_cycle() processes tasks from queue."""
    setup_twq_files

    with patch.object(execution_engine.executor, 'write_file', return_value=True):
        with patch.object(execution_engine.executor, 'git_add', return_value=True):
            with patch.object(execution_engine.executor, 'git_commit', return_value=True):
                result = execution_engine.run_execution_cycle()

    assert isinstance(result, dict)
    assert "executed" in result
    assert "escalated" in result


def test_execute_task_routine(execution_engine, tmp_path):
    """execute_task() processes routine wiki task."""
    from execution_engine.models import Task

    task = Task(
        id="001",
        name="Wiki Edit",
        priority="HIGH",
        status="READY",
        created=datetime.now(),
        source_page="wiki/CORE/concepts/test",
        description="Edit wiki page"
    )

    with patch.object(execution_engine.executor, 'write_file', return_value=True):
        result = execution_engine.execute_task(task)

    assert result is not None
    assert "status" in result
    assert result["status"] in ["executed", "escalated", "failed"]


def test_escalate_task(execution_engine, tmp_path):
    """escalate_task() handles irreversible action."""
    from execution_engine.models import Task, Decision

    task = Task(
        id="002",
        name="Publish Content",
        priority="HIGH",
        status="READY",
        created=datetime.now(),
        source_page="wiki/OSCAR/concepts/publish",
        description="Publish episode"
    )

    decision = Decision(
        task_id="002",
        decision_type="ESCALATE",
        confidence=0.65,
        reasoning="Irreversible action",
        escalation_reason="Publishing requires approval"
    )

    with patch('builtins.input', return_value='y'):
        result = execution_engine.escalate_task(task, decision)

    assert isinstance(result, dict)


def test_send_daily_report(execution_engine):
    """send_daily_report() sends email with summary."""
    with patch.object(execution_engine.reporter, 'send_daily_report', return_value=True):
        result = execution_engine.send_daily_report()

    assert result is True


def test_execution_engine_full_cycle(execution_engine, tmp_path, setup_twq_files):
    """Full execution cycle: load -> decide -> execute -> log -> report."""
    # Mock external calls
    with patch.object(execution_engine.executor, 'write_file', return_value=True):
        with patch.object(execution_engine.executor, 'git_add', return_value=True):
            with patch.object(execution_engine.executor, 'git_commit', return_value=True):
                result = execution_engine.run_execution_cycle()

    assert "executed" in result
    assert "escalated" in result
    assert isinstance(result["executed"], int)
    assert isinstance(result["escalated"], int)
