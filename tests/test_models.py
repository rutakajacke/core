"""Tests for execution_engine.models module."""

from pathlib import Path
from execution_engine.models import Task, Context, Decision
import pytest
from datetime import datetime


def test_task_from_twq_file():
    """Parse TWQ file into Task object."""
    twq_content = """---
title: "Test Task"
Priority: HIGH
Status: READY
Created: 2026-05-09
Source: wiki/OSCAR/concepts/oscar-brand-architecture
---

Do something important.
"""
    task = Task.from_content(twq_content, Path("TWQ/001-test.md"))

    assert task.id == "001"
    assert task.name == "Test Task"
    assert task.priority == "HIGH"
    assert task.status == "READY"
    assert task.source_page == "wiki/OSCAR/concepts/oscar-brand-architecture"
    assert task.description == "Do something important."


def test_task_from_twq_file_theme_detection():
    """Task should infer theme from source page."""
    twq_oscar = """---
title: "Oscar Task"
Priority: MEDIUM
Status: IN-PROGRESS
Created: 2026-05-09
Source: wiki/OSCAR/concepts/brand
---

Content.
"""
    task = Task.from_content(twq_oscar, Path("TWQ/001-oscar.md"))
    assert task.theme == "OSCAR"

    twq_freelance = """---
title: "Freelance Task"
Priority: LOW
Status: BLOCKED
Created: 2026-05-09
Source: wiki/FREELANCE/concepts/pricing
---

Content.
"""
    task = Task.from_content(twq_freelance, Path("TWQ/002-freelance.md"))
    assert task.theme == "FREELANCE"


def test_context_creation():
    """Create Context with task + wiki pages."""
    context = Context(
        task_id="001",
        task_name="Test",
        wiki_pages={"page1": "content1", "page2": "content2"},
        constraints=["no deletions", "wiki edits OK"]
    )

    assert context.task_id == "001"
    assert len(context.wiki_pages) == 2
    assert "no deletions" in context.constraints


def test_context_summary():
    """Context.summary() produces readable text for Claude."""
    context = Context(
        task_id="001",
        task_name="Update Oscar Brand",
        wiki_pages={"wiki/OSCAR/brand": "Brand guidelines..."},
        constraints=["preserve existing links"]
    )

    summary = context.summary()
    assert "Update Oscar Brand" in summary
    assert "Wiki pages loaded: 1" in summary
    assert "preserve existing links" in summary


def test_decision_creation():
    """Create Decision with reasoning."""
    decision = Decision(
        task_id="001",
        decision_type="EXECUTE",
        confidence=0.92,
        reasoning="Task is safe and well-tested pattern"
    )

    assert decision.task_id == "001"
    assert decision.decision_type == "EXECUTE"
    assert decision.confidence == 0.92
    assert isinstance(decision.timestamp, datetime)


def test_decision_escalation():
    """Decision can represent escalation."""
    decision = Decision(
        task_id="002",
        decision_type="ESCALATE",
        confidence=0.45,
        reasoning="Task involves destructive operations",
        escalation_reason="Requires user approval for git reset"
    )

    assert decision.decision_type == "ESCALATE"
    assert decision.escalation_reason is not None
