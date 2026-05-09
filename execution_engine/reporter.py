"""Reporter: Email generation and SMTP delivery for daily execution summaries."""

import smtplib
import logging
from pathlib import Path
from datetime import datetime
from email.message import EmailMessage
from execution_engine.audit_trail import AuditTrail
from execution_engine.config import SMTP_SERVER, SMTP_PORT, EMAIL_FROM, EMAIL_TO, SMTP_PASSWORD

logger = logging.getLogger(__name__)


class Reporter:
    """Generates and sends daily execution reports via email."""

    def __init__(self, audit_trail: AuditTrail, email_from: str = None, email_to: str = None):
        """Initialize reporter with audit trail and email config.

        Args:
            audit_trail: AuditTrail instance for accessing decision logs
            email_from: Sender email address (defaults to EMAIL_FROM config)
            email_to: Recipient email address (defaults to EMAIL_TO config)
        """
        self.audit_trail = audit_trail
        self.email_from = email_from or EMAIL_FROM
        self.email_to = email_to or EMAIL_TO

    def generate_email_subject(self, date: str) -> str:
        """Generate email subject line (YYYY-MM-DD format).

        Args:
            date: Date in YYYY-MM-DD format

        Returns:
            Formatted subject line
        """
        return f"Execution Report — {date}"

    def generate_email_body(self, date: str) -> str:
        """Generate email body from daily audit summary.

        Args:
            date: Date in YYYY-MM-DD format

        Returns:
            Formatted email body text
        """
        summary = self.audit_trail.generate_daily_summary(date)

        if not summary:
            return f"No tasks executed on {date}.\n"

        return summary

    def send_email(self, subject: str, body: str, smtp_server: str = None,
                   smtp_port: int = None, smtp_user: str = None,
                   smtp_password: str = None) -> bool:
        """Send email via SMTP.

        Args:
            subject: Email subject line
            body: Email body text
            smtp_server: SMTP server address (defaults to SMTP_SERVER config)
            smtp_port: SMTP port (defaults to SMTP_PORT config)
            smtp_user: SMTP username (defaults to EMAIL_FROM config)
            smtp_password: SMTP password (defaults to SMTP_PASSWORD config)

        Returns:
            True if successful, False otherwise
        """
        try:
            smtp_server = smtp_server or SMTP_SERVER
            smtp_port = smtp_port or SMTP_PORT
            smtp_user = smtp_user or EMAIL_FROM
            smtp_password = smtp_password or SMTP_PASSWORD

            # Create email message
            msg = EmailMessage()
            msg["From"] = self.email_from
            msg["To"] = self.email_to
            msg["Subject"] = subject
            msg.set_content(body)

            # Connect and send
            with smtplib.SMTP(smtp_server, smtp_port) as server:
                server.starttls()
                server.login(smtp_user, smtp_password)
                server.send_message(msg)

            logger.info(f"Email sent: {subject}")
            return True
        except Exception as e:
            logger.error(f"send_email error: {e}")
            return False

    def send_daily_report(self, date: str = None, smtp_server: str = None,
                         smtp_port: int = None, smtp_user: str = None,
                         smtp_password: str = None) -> bool:
        """Generate and send daily execution report.

        Args:
            date: Date in YYYY-MM-DD format (defaults to today)
            smtp_server: SMTP server address (defaults to SMTP_SERVER config)
            smtp_port: SMTP port (defaults to SMTP_PORT config)
            smtp_user: SMTP username (defaults to EMAIL_FROM config)
            smtp_password: SMTP password (defaults to SMTP_PASSWORD config)

        Returns:
            True if successful, False otherwise
        """
        try:
            if not date:
                date = datetime.now().strftime('%Y-%m-%d')

            subject = self.generate_email_subject(date)
            body = self.generate_email_body(date)

            return self.send_email(
                subject=subject,
                body=body,
                smtp_server=smtp_server,
                smtp_port=smtp_port,
                smtp_user=smtp_user,
                smtp_password=smtp_password
            )
        except Exception as e:
            logger.error(f"send_daily_report error: {e}")
            return False
