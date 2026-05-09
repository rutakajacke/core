"""Tests for execution_engine.orchestrator module."""

from pathlib import Path
from execution_engine.orchestrator import TaskOrchestrator
from execution_engine.models import Task
import pytest
from datetime import datetime
import tempfile


def test_load_twq_tasks():
    """Load all TWQ files and parse into Task objects."""
    with tempfile.TemporaryDirectory() as tmp_dir:
        twq_dir = Path(tmp_dir) / "TWQ"
        twq_dir.mkdir()

        # Create test TWQ files
        (twq_dir / "001-task-one.md").write_text("""---
title: "Task One"
Priority: HIGH
Status: READY
Created: 2026-05-09
Source: wiki/OSCAR/concepts/test
---
Do task one.""")

        (twq_dir / "002-task-two.md").write_text("""---
title: "Task Two"
Priority: MEDIUM
Status: READY
Created: 2026-05-09
Source: wiki/CORE/concepts/test
---
Do task two.""")

        (twq_dir / "003-task-blocked.md").write_text("""---
title: "Task Blocked"
Priority: HIGH
Status: BLOCKED
Created: 2026-05-09
Source: wiki/OSCAR/concepts/test
---
This task is blocked.""")

        orchestrator = TaskOrchestrator(twq_dir)
        tasks = orchestrator.load_tasks()

        # Should only load READY tasks, not BLOCKED
        assert len(tasks) == 2
        assert tasks[0].id == "001"
        assert tasks[1].id == "002"
        assert all(t.status == "READY" for t in tasks)


def test_group_by_theme():
    """Group tasks by theme (OSCAR, CORE, etc.)."""
    tasks = [
        Task("001", "Oscar Task", "HIGH", "READY", datetime.now(), "wiki/OSCAR/test", "desc", theme="OSCAR"),
        Task("002", "Freelance Task", "HIGH", "READY", datetime.now(), "wiki/FREELANCE/test", "desc", theme="FREELANCE"),
        Task("003", "Oscar Task 2", "MEDIUM", "READY", datetime.now(), "wiki/OSCAR/test2", "desc", theme="OSCAR"),
    ]

    orchestrator = TaskOrchestrator(Path("TWQ"))
    grouped = orchestrator.group_by_theme(tasks)

    assert "OSCAR" in grouped
    assert len(grouped["OSCAR"]) == 2
    assert "FREELANCE" in grouped
    assert len(grouped["FREELANCE"]) == 1


def test_sort_by_priority():
    """Sort tasks by Priority: HIGH > MEDIUM > LOW."""
    tasks = [
        Task("001", "Low", "LOW", "READY", datetime.now(), "test", "desc", theme="TEST"),
        Task("002", "High", "HIGH", "READY", datetime.now(), "test", "desc", theme="TEST"),
        Task("003", "Medium", "MEDIUM", "READY", datetime.now(), "test", "desc", theme="TEST"),
    ]

    orchestrator = TaskOrchestrator(Path("TWQ"))
    sorted_tasks = orchestrator.sort_by_priority(tasks)

    assert sorted_tasks[0].priority == "HIGH"
    assert sorted_tasks[1].priority == "MEDIUM"
    assert sorted_tasks[2].priority == "LOW"


def test_orchestrate_full_workflow():
    """Full orchestration: load, group, sort. Return batches by theme."""
    with tempfile.TemporaryDirectory() as tmp_dir:
        twq_dir = Path(tmp_dir) / "TWQ"
        twq_dir.mkdir()

        # Create varied tasks
        (twq_dir / "001-oscar-high.md").write_text("""---
title: "Oscar High"
Priority: HIGH
Status: READY
Created: 2026-05-09
Source: wiki/OSCAR/concepts/test
---
Content.""")

        (twq_dir / "002-oscar-medium.md").write_text("""---
title: "Oscar Medium"
Priority: MEDIUM
Status: READY
Created: 2026-05-09
Source: wiki/OSCAR/concepts/test
---
Content.""")

        (twq_dir / "003-freelance-high.md").write_text("""---
title: "Freelance High"
Priority: HIGH
Status: READY
Created: 2026-05-09
Source: wiki/FREELANCE/concepts/test
---
Content.""")

        orchestrator = TaskOrchestrator(twq_dir)
        batches = orchestrator.orchestrate()

        # Should have 2 batches (OSCAR, FREELANCE)
        assert len(batches) == 2

        # Each batch should be sorted by priority
        for batch in batches:
            priorities = [t.priority for t in batch]
            assert priorities == sorted(priorities, key=lambda p: {"HIGH": 0, "MEDIUM": 1, "LOW": 2}[p])


def test_get_next_task_empty():
    """get_next_task returns None when no tasks available."""
    orchestrator = TaskOrchestrator(Path("TWQ"))
    next_task = orchestrator.get_next_task([])
    assert next_task is None


def test_get_next_task_priority():
    """get_next_task returns highest priority task."""
    tasks = [
        Task("001", "Low", "LOW", "READY", datetime.now(), "test", "desc", theme="TEST"),
        Task("002", "High", "HIGH", "READY", datetime.now(), "test", "desc", theme="TEST"),
        Task("003", "Medium", "MEDIUM", "READY", datetime.now(), "test", "desc", theme="TEST"),
    ]

    orchestrator = TaskOrchestrator(Path("TWQ"))
    next_task = orchestrator.get_next_task(tasks)

    assert next_task is not None
    assert next_task.id == "002"
    assert next_task.priority == "HIGH"
