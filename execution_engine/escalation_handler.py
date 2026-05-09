import json
import logging
from pathlib import Path
from datetime import datetime
from execution_engine.models import Task, Context, Decision

logger = logging.getLogger(__name__)


class EscalationHandler:
    """Handles escalated decisions requiring user approval."""

    def __init__(self, approval_log_dir: Path = None):
        """Initialize escalation handler with approval log directory."""
        self.approval_log_dir = Path(approval_log_dir) if approval_log_dir else Path.cwd() / "approvals"
        self.approval_log_dir.mkdir(parents=True, exist_ok=True)
        self.pending_escalations = []

    def format_escalation_prompt(self, task: Task, context: Context, decision: Decision) -> str:
        """Format human-readable escalation prompt for user approval."""
        prompt_lines = []

        prompt_lines.append("=" * 70)
        prompt_lines.append(f"ESCALATION: {task.name}")
        prompt_lines.append("=" * 70)
        prompt_lines.append("")

        prompt_lines.append(f"Task ID: {task.id}")
        prompt_lines.append(f"Priority: {task.priority}")
        prompt_lines.append(f"Confidence: {int(decision.confidence * 100)}%")
        prompt_lines.append("")

        prompt_lines.append("REASONING:")
        prompt_lines.append(f"  {decision.reasoning}")
        prompt_lines.append("")

        if decision.escalation_reason:
            prompt_lines.append("REASON FOR ESCALATION:")
            prompt_lines.append(f"  {decision.escalation_reason}")
            prompt_lines.append("")

        if task.description:
            prompt_lines.append("DESCRIPTION:")
            prompt_lines.append(f"  {task.description}")
            prompt_lines.append("")

        if context.wiki_pages:
            prompt_lines.append("RELEVANT CONTEXT:")
            for page_name, page_content in list(context.wiki_pages.items())[:2]:
                summary = page_content[:200] if page_content else "[empty]"
                prompt_lines.append(f"  [{page_name}]")
                prompt_lines.append(f"  {summary}...")
                prompt_lines.append("")

        prompt_lines.append("-" * 70)
        prompt_lines.append("Approve? [y/n] > ")

        return '\n'.join(prompt_lines)

    def log_escalation_decision(self, decision: Decision, user_response: str, user_notes: str = None) -> bool:
        """Log user's approval or rejection of escalated decision."""
        try:
            log_file = self.approval_log_dir / "escalations.jsonl"

            entry = {
                "timestamp": datetime.now().isoformat(),
                "task_id": decision.task_id,
                "original_decision_confidence": decision.confidence,
                "user_response": user_response,  # "approved" or "rejected"
            }

            if user_notes:
                entry["user_notes"] = user_notes

            # Append as JSONL
            with open(log_file, 'a', encoding='utf-8') as f:
                f.write(json.dumps(entry) + '\n')

            logger.info(f"Escalation decision logged for task {decision.task_id}: {user_response}")
            return True
        except Exception as e:
            logger.error(f"log_escalation_decision error: {e}")
            return False

    def get_pending_escalations(self) -> list[Decision]:
        """Get list of pending escalations awaiting user approval."""
        # Phase 1: returns empty list
        # Phase 2: would read from persistent storage of pending escalations
        return self.pending_escalations

    def add_pending_escalation(self, decision: Decision) -> bool:
        """Add decision to pending escalations queue."""
        try:
            self.pending_escalations.append(decision)
            logger.info(f"Added pending escalation for task {decision.task_id}")
            return True
        except Exception as e:
            logger.error(f"add_pending_escalation error: {e}")
            return False

    def clear_pending_escalation(self, task_id: str) -> bool:
        """Remove decision from pending escalations after user response."""
        try:
            self.pending_escalations = [
                d for d in self.pending_escalations if d.task_id != task_id
            ]
            logger.info(f"Cleared pending escalation for task {task_id}")
            return True
        except Exception as e:
            logger.error(f"clear_pending_escalation error: {e}")
            return False
