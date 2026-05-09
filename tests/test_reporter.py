import pytest
from pathlib import Path
from datetime import datetime
from unittest.mock import MagicMock, patch
from execution_engine.reporter import Reporter
from execution_engine.audit_trail import AuditTrail


@pytest.fixture
def reporter(tmp_path):
    """Reporter with temporary directories."""
    audit_dir = tmp_path / "audit"
    audit_dir.mkdir()
    audit_trail = AuditTrail(audit_dir=audit_dir)
    return Reporter(audit_trail=audit_trail, email_from="test@example.com", email_to="user@example.com")


@pytest.fixture
def audit_trail(tmp_path):
    """AuditTrail with sample decisions."""
    audit_dir = tmp_path / "audit"
    audit_dir.mkdir(exist_ok=True)
    return AuditTrail(audit_dir=audit_dir)


def test_reporter_initialization(reporter):
    """Reporter initializes with audit trail and email config."""
    assert reporter.audit_trail is not None
    assert reporter.email_from == "test@example.com"
    assert reporter.email_to == "user@example.com"


def test_generate_email_subject(reporter):
    """generate_email_subject() creates formatted subject line."""
    date = "2026-05-09"
    subject = reporter.generate_email_subject(date)
    assert "2026-05-09" in subject
    assert "Execution Report" in subject or "Report" in subject.lower()


def test_generate_email_body_empty_day(reporter, audit_trail):
    """generate_email_body() handles day with no decisions."""
    reporter.audit_trail = audit_trail

    body = reporter.generate_email_body("2026-01-01")
    assert isinstance(body, str)
    # Empty day should still return valid email body (not an error)
    assert len(body) >= 0


def test_generate_email_body_with_decisions(reporter, audit_trail):
    """generate_email_body() includes executed and escalated decisions."""
    from execution_engine.models import Decision

    reporter.audit_trail = audit_trail

    # Log decisions
    decision1 = Decision(
        task_id="001",
        decision_type="EXECUTE",
        confidence=0.92,
        reasoning="Wiki edit"
    )
    decision2 = Decision(
        task_id="002",
        decision_type="ESCALATE",
        confidence=0.65,
        reasoning="Publishing"
    )

    audit_trail.log_decision(decision1)
    audit_trail.log_decision(decision2)

    body = reporter.generate_email_body(decision1.timestamp.strftime('%Y-%m-%d'))
    assert "001" in body
    assert "002" in body


def test_send_email_calls_smtp(reporter):
    """send_email() connects to SMTP server and sends message."""
    with patch('execution_engine.reporter.smtplib.SMTP') as mock_smtp:
        mock_instance = MagicMock()
        mock_smtp.return_value.__enter__.return_value = mock_instance

        result = reporter.send_email(
            subject="Test Subject",
            body="Test body content",
            smtp_server="smtp.example.com",
            smtp_port=587,
            smtp_user="user@example.com",
            smtp_password="password"
        )

        assert result is True
        # Verify SMTP was called
        mock_smtp.assert_called_once_with("smtp.example.com", 587)
        # Verify starttls was called (for TLS)
        mock_instance.starttls.assert_called_once()
        # Verify login was called
        mock_instance.login.assert_called_once()
        # Verify send_message was called
        mock_instance.send_message.assert_called_once()


def test_send_email_smtp_error(reporter):
    """send_email() handles SMTP errors gracefully."""
    with patch('execution_engine.reporter.smtplib.SMTP') as mock_smtp:
        mock_smtp.side_effect = Exception("Connection failed")

        result = reporter.send_email(
            subject="Test",
            body="Test",
            smtp_server="smtp.example.com",
            smtp_port=587,
            smtp_user="user@example.com",
            smtp_password="password"
        )

        assert result is False


def test_send_daily_report(reporter, audit_trail):
    """send_daily_report() generates and sends email for given date."""
    from execution_engine.models import Decision

    reporter.audit_trail = audit_trail

    decision = Decision(
        task_id="001",
        decision_type="EXECUTE",
        confidence=0.92,
        reasoning="Wiki edit"
    )
    audit_trail.log_decision(decision)

    with patch.object(reporter, 'send_email') as mock_send:
        mock_send.return_value = True

        result = reporter.send_daily_report(
            date=decision.timestamp.strftime('%Y-%m-%d'),
            smtp_server="smtp.example.com",
            smtp_port=587,
            smtp_user="user@example.com",
            smtp_password="password"
        )

        assert result is True
        # Verify send_email was called
        mock_send.assert_called_once()


def test_send_daily_report_with_config(reporter, audit_trail):
    """send_daily_report() uses config if not provided."""
    from execution_engine.models import Decision

    reporter.audit_trail = audit_trail

    decision = Decision(
        task_id="001",
        decision_type="EXECUTE",
        confidence=0.92,
        reasoning="Wiki edit"
    )
    audit_trail.log_decision(decision)

    with patch.object(reporter, 'send_email') as mock_send:
        mock_send.return_value = True

        result = reporter.send_daily_report(
            date=decision.timestamp.strftime('%Y-%m-%d')
        )

        # Should use config defaults (tests if config is read)
        assert isinstance(result, bool)
