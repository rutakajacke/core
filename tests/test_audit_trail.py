import pytest
import json
from pathlib import Path
from datetime import datetime
from execution_engine.audit_trail import AuditTrail
from execution_engine.models import Decision


@pytest.fixture
def audit_trail(tmp_path):
    """AuditTrail with temporary audit directory."""
    return AuditTrail(audit_dir=tmp_path / "audit")


@pytest.fixture
def decision():
    """Sample decision."""
    return Decision(
        task_id="001",
        decision_type="EXECUTE",
        confidence=0.92,
        reasoning="Routine wiki edit, safe to execute",
        action="Updated wiki page"
    )


@pytest.fixture
def escalated_decision():
    """Sample escalated decision."""
    return Decision(
        task_id="002",
        decision_type="ESCALATE",
        confidence=0.65,
        reasoning="Irreversible action (publish)",
        escalation_reason="Content publishing requires user approval"
    )


def test_audit_trail_initialization(audit_trail, tmp_path):
    """AuditTrail initializes with audit directory."""
    assert audit_trail.audit_dir == tmp_path / "audit"
    assert audit_trail.audit_dir.exists()


def test_log_decision_execute(audit_trail, decision):
    """log_decision() records executed decision to JSON."""
    result = audit_trail.log_decision(decision)
    assert result is True

    # Verify JSON file created
    audit_file = audit_trail.audit_dir / f"{decision.timestamp.strftime('%Y-%m-%d')}-audit.jsonl"
    assert audit_file.exists()

    # Verify content
    lines = audit_file.read_text().strip().split('\n')
    assert len(lines) >= 1
    entry = json.loads(lines[0])
    assert entry["task_id"] == "001"
    assert entry["decision_type"] == "EXECUTE"
    assert entry["confidence"] == 0.92


def test_log_decision_escalate(audit_trail, escalated_decision):
    """log_decision() records escalated decision with escalation_reason."""
    result = audit_trail.log_decision(escalated_decision)
    assert result is True

    audit_file = audit_trail.audit_dir / f"{escalated_decision.timestamp.strftime('%Y-%m-%d')}-audit.jsonl"
    lines = audit_file.read_text().strip().split('\n')
    entry = json.loads(lines[0])
    assert entry["decision_type"] == "ESCALATE"
    assert entry["escalation_reason"] == "Content publishing requires user approval"


def test_log_decision_multiple(audit_trail, decision, escalated_decision):
    """log_decision() appends multiple decisions to same file (same day)."""
    audit_trail.log_decision(decision)
    audit_trail.log_decision(escalated_decision)

    audit_file = audit_trail.audit_dir / f"{decision.timestamp.strftime('%Y-%m-%d')}-audit.jsonl"
    lines = audit_file.read_text().strip().split('\n')
    assert len(lines) == 2

    entry1 = json.loads(lines[0])
    entry2 = json.loads(lines[1])
    assert entry1["task_id"] == "001"
    assert entry2["task_id"] == "002"


def test_load_audit_log(audit_trail, decision, escalated_decision):
    """load_audit_log() reads all decisions from audit file."""
    audit_trail.log_decision(decision)
    audit_trail.log_decision(escalated_decision)

    decisions = audit_trail.load_audit_log(
        audit_date=decision.timestamp.strftime('%Y-%m-%d')
    )
    assert len(decisions) == 2
    assert decisions[0]["task_id"] == "001"
    assert decisions[1]["task_id"] == "002"


def test_load_audit_log_nonexistent_file(audit_trail):
    """load_audit_log() returns empty list if file doesn't exist."""
    decisions = audit_trail.load_audit_log(audit_date="2026-01-01")
    assert decisions == []


def test_generate_daily_summary_single_execute(audit_trail, decision):
    """generate_daily_summary() formats executed decisions."""
    audit_trail.log_decision(decision)

    summary = audit_trail.generate_daily_summary(
        audit_date=decision.timestamp.strftime('%Y-%m-%d')
    )
    assert "AUTONOMOUSLY EXECUTED" in summary
    assert "001" in summary
    assert "92%" in summary


def test_generate_daily_summary_mixed(audit_trail, decision, escalated_decision):
    """generate_daily_summary() formats both executed and escalated decisions."""
    audit_trail.log_decision(decision)
    audit_trail.log_decision(escalated_decision)

    summary = audit_trail.generate_daily_summary(
        audit_date=decision.timestamp.strftime('%Y-%m-%d')
    )
    assert "AUTONOMOUSLY EXECUTED" in summary
    assert "WAITING FOR YOUR APPROVAL" in summary
    assert "001" in summary
    assert "002" in summary


def test_generate_daily_summary_empty(audit_trail):
    """generate_daily_summary() returns empty message if no decisions."""
    summary = audit_trail.generate_daily_summary(audit_date="2026-01-01")
    assert summary.strip() == ""


def test_audit_trail_records_timestamp(audit_trail, decision):
    """Logged decision includes timestamp."""
    audit_trail.log_decision(decision)

    audit_file = audit_trail.audit_dir / f"{decision.timestamp.strftime('%Y-%m-%d')}-audit.jsonl"
    lines = audit_file.read_text().strip().split('\n')
    entry = json.loads(lines[0])
    assert "timestamp" in entry
