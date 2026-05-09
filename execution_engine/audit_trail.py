"""Audit trail: JSON-based logging of execution decisions."""

import json
import logging
from pathlib import Path
from datetime import datetime
from execution_engine.models import Decision

logger = logging.getLogger(__name__)


class AuditTrail:
    """Records execution decisions to JSON audit log."""

    def __init__(self, audit_dir: Path = None):
        """Initialize audit trail with audit directory.

        Args:
            audit_dir: Directory to store audit logs. Defaults to ./audit
        """
        self.audit_dir = Path(audit_dir) if audit_dir else Path.cwd() / "audit"
        self.audit_dir.mkdir(parents=True, exist_ok=True)

    def log_decision(self, decision: Decision) -> bool:
        """Record decision to JSON audit log (JSONL format, one per line).

        Args:
            decision: Decision object to log

        Returns:
            True if successful, False otherwise
        """
        try:
            audit_file = self.audit_dir / f"{decision.timestamp.strftime('%Y-%m-%d')}-audit.jsonl"

            entry = {
                "timestamp": decision.timestamp.isoformat(),
                "task_id": decision.task_id,
                "decision_type": decision.decision_type,
                "confidence": decision.confidence,
                "reasoning": decision.reasoning,
            }

            if decision.action:
                entry["action"] = decision.action

            if decision.escalation_reason:
                entry["escalation_reason"] = decision.escalation_reason

            # Append as JSONL (one JSON object per line)
            with open(audit_file, 'a', encoding='utf-8') as f:
                f.write(json.dumps(entry) + '\n')

            logger.info(f"Logged decision for task {decision.task_id}: {decision.decision_type}")
            return True
        except Exception as e:
            logger.error(f"log_decision error: {e}")
            return False

    def load_audit_log(self, audit_date: str) -> list[dict]:
        """Load all decisions from audit file for given date (YYYY-MM-DD).

        Args:
            audit_date: Date in format YYYY-MM-DD

        Returns:
            List of decision dicts, empty list if file doesn't exist
        """
        try:
            audit_file = self.audit_dir / f"{audit_date}-audit.jsonl"

            if not audit_file.exists():
                return []

            decisions = []
            with open(audit_file, 'r', encoding='utf-8') as f:
                for line in f:
                    line = line.strip()
                    if line:
                        decisions.append(json.loads(line))

            return decisions
        except Exception as e:
            logger.error(f"load_audit_log error: {e}")
            return []

    def generate_daily_summary(self, audit_date: str) -> str:
        """Generate human-readable daily summary of decisions.

        Args:
            audit_date: Date in format YYYY-MM-DD

        Returns:
            Formatted string with executed and escalated decisions, or empty string
        """
        decisions = self.load_audit_log(audit_date)

        if not decisions:
            return ""

        executed = [d for d in decisions if d["decision_type"] == "EXECUTE"]
        escalated = [d for d in decisions if d["decision_type"] == "ESCALATE"]

        summary_lines = []
        summary_lines.append(f"EXECUTION REPORT — {audit_date}\n")

        if executed:
            summary_lines.append(f"AUTONOMOUSLY EXECUTED ({len(executed)} tasks):")
            for d in executed:
                confidence_pct = int(d["confidence"] * 100)
                summary_lines.append(f"  ✓ Task-{d['task_id']} (confidence: {confidence_pct}%)")
                if d.get("action"):
                    summary_lines.append(f"    Action: {d['action']}")
            summary_lines.append("")

        if escalated:
            summary_lines.append(f"WAITING FOR YOUR APPROVAL ({len(escalated)} tasks):")
            for d in escalated:
                confidence_pct = int(d["confidence"] * 100)
                summary_lines.append(f"  ⏸ Task-{d['task_id']} (confidence: {confidence_pct}%)")
                if d.get("escalation_reason"):
                    summary_lines.append(f"    Reason: {d['escalation_reason']}")
            summary_lines.append("")

        return '\n'.join(summary_lines)
