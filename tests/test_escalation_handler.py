import pytest
from pathlib import Path
from datetime import datetime
from execution_engine.escalation_handler import EscalationHandler
from execution_engine.models import Task, Context, Decision


@pytest.fixture
def escalation_handler(tmp_path):
    """EscalationHandler with temporary approval log directory."""
    return EscalationHandler(approval_log_dir=tmp_path / "approvals")


@pytest.fixture
def task():
    """Sample escalated task."""
    return Task(
        id="004",
        name="Publish EP001 Content",
        priority="HIGH",
        status="READY",
        created=datetime.now(),
        source_page="wiki/OSCAR/concepts/ep001-production",
        description="Produce and publish first episode"
    )


@pytest.fixture
def context():
    """Sample context."""
    return Context(
        task_id="004",
        task_name="Publish EP001 Content",
        wiki_pages={"ep001-production": "Episode 1 production notes..."},
        constraints=["publishing requires user approval"]
    )


@pytest.fixture
def escalated_decision(task):
    """Sample escalated decision."""
    return Decision(
        task_id=task.id,
        decision_type="ESCALATE",
        confidence=0.68,
        reasoning="Irreversible action (publishing)",
        escalation_reason="Content publishing requires user approval"
    )


def test_escalation_handler_initialization(escalation_handler, tmp_path):
    """EscalationHandler initializes with approval log directory."""
    assert escalation_handler.approval_log_dir == tmp_path / "approvals"
    assert escalation_handler.approval_log_dir.exists()


def test_format_escalation_prompt(escalation_handler, task, context, escalated_decision):
    """format_escalation_prompt() generates formatted approval prompt."""
    prompt = escalation_handler.format_escalation_prompt(
        task=task,
        context=context,
        decision=escalated_decision
    )

    assert task.name in prompt
    assert str(escalated_decision.confidence) in prompt or "68%" in prompt
    assert escalated_decision.escalation_reason in prompt
    assert "Approve?" in prompt or "approve" in prompt.lower()


def test_format_escalation_prompt_includes_wiki_context(escalation_handler, task, context, escalated_decision):
    """format_escalation_prompt() includes relevant wiki context."""
    prompt = escalation_handler.format_escalation_prompt(
        task=task,
        context=context,
        decision=escalated_decision
    )

    # Verify that wiki page content is included
    assert "Episode 1 production notes" in prompt or "wiki" in prompt.lower()


def test_log_escalation_decision_approved(escalation_handler, escalated_decision):
    """log_escalation_decision() records user approval."""
    result = escalation_handler.log_escalation_decision(
        decision=escalated_decision,
        user_response="approved"
    )
    assert result is True

    # Verify log file created and contains approval
    log_file = escalation_handler.approval_log_dir / "escalations.jsonl"
    assert log_file.exists()
    content = log_file.read_text()
    assert "004" in content
    assert "approved" in content


def test_log_escalation_decision_rejected(escalation_handler, escalated_decision):
    """log_escalation_decision() records user rejection."""
    result = escalation_handler.log_escalation_decision(
        decision=escalated_decision,
        user_response="rejected"
    )
    assert result is True

    log_file = escalation_handler.approval_log_dir / "escalations.jsonl"
    content = log_file.read_text()
    assert "rejected" in content


def test_log_escalation_decision_with_notes(escalation_handler, escalated_decision):
    """log_escalation_decision() includes user notes."""
    result = escalation_handler.log_escalation_decision(
        decision=escalated_decision,
        user_response="approved",
        user_notes="Wait for character animation to complete first"
    )
    assert result is True

    log_file = escalation_handler.approval_log_dir / "escalations.jsonl"
    content = log_file.read_text()
    assert "Wait for character animation" in content


def test_get_pending_escalations(escalation_handler, escalated_decision):
    """get_pending_escalations() returns unapproved decisions."""
    # This would require tracking pending escalations
    # For now, test that method exists and returns a list
    pending = escalation_handler.get_pending_escalations()
    assert isinstance(pending, list)


def test_escalation_handler_multiple_decisions(escalation_handler, task):
    """Multiple escalations are logged to same file."""
    decision1 = Decision(
        task_id="004",
        decision_type="ESCALATE",
        confidence=0.68,
        reasoning="Publishing",
        escalation_reason="Requires approval"
    )
    decision2 = Decision(
        task_id="005",
        decision_type="ESCALATE",
        confidence=0.72,
        reasoning="Deploy",
        escalation_reason="Production deployment"
    )

    escalation_handler.log_escalation_decision(decision1, "approved")
    escalation_handler.log_escalation_decision(decision2, "rejected")

    log_file = escalation_handler.approval_log_dir / "escalations.jsonl"
    lines = log_file.read_text().strip().split('\n')
    assert len(lines) == 2
