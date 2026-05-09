import logging
from pathlib import Path
from datetime import datetime
from execution_engine.orchestrator import TaskOrchestrator
from execution_engine.context_loader import ContextLoader
from execution_engine.reasoning_engine import ReasoningEngine
from execution_engine.executor import Executor
from execution_engine.audit_trail import AuditTrail
from execution_engine.escalation_handler import EscalationHandler
from execution_engine.reporter import Reporter
from execution_engine.config import TWQ_PATH, WIKI_PATH, PROJECT_ROOT, MEMORY_PATH

logger = logging.getLogger(__name__)


class ExecutionEngine:
    """Main orchestration engine for AI-driven task automation."""

    def __init__(self, project_root: Path = None):
        """Initialize ExecutionEngine with all components."""
        self.project_root = Path(project_root) if project_root else PROJECT_ROOT

        # Initialize all components with their expected signatures
        # TaskOrchestrator uses TWQ_PATH from config by default
        twq_path = self.project_root / "TWQ" if self.project_root != PROJECT_ROOT else TWQ_PATH
        self.orchestrator = TaskOrchestrator(twq_path=twq_path)

        # ContextLoader uses wiki_root, claude_root, memory_root
        wiki_path = self.project_root / "wiki" if self.project_root != PROJECT_ROOT else WIKI_PATH
        self.context_loader = ContextLoader(
            wiki_root=wiki_path,
            claude_root=self.project_root,
            memory_root=self.project_root / ".claude" / "memory"
        )

        self.reasoning_engine = ReasoningEngine()

        # Executor uses project_root
        self.executor = Executor(project_root=self.project_root)

        # AuditTrail uses audit_dir
        self.audit_dir = self.project_root / "audit"
        self.audit_trail = AuditTrail(audit_dir=self.audit_dir)

        # EscalationHandler uses approval_log_dir
        self.escalation_handler = EscalationHandler(
            approval_log_dir=self.project_root / "approvals"
        )

        # Reporter uses audit_trail
        self.reporter = Reporter(audit_trail=self.audit_trail)

    def run_execution_cycle(self) -> dict:
        """Run one complete execution cycle: load -> decide -> execute -> log."""
        try:
            logger.info("Starting execution cycle")

            executed_count = 0
            escalated_count = 0
            failed_count = 0

            # Load tasks
            tasks = self.orchestrator.load_tasks()
            if not tasks:
                logger.info("No tasks in queue")
                return {
                    "executed": 0,
                    "escalated": 0,
                    "failed": 0,
                    "timestamp": datetime.now().isoformat()
                }

            # Group and sort
            batches = self.orchestrator.orchestrate()

            # Process each task
            for batch in batches:
                for task in batch:
                    result = self.execute_task(task)

                    if result.get("status") == "executed":
                        executed_count += 1
                    elif result.get("status") == "escalated":
                        escalated_count += 1
                    else:
                        failed_count += 1

            logger.info(f"Cycle complete: {executed_count} executed, {escalated_count} escalated, {failed_count} failed")

            return {
                "executed": executed_count,
                "escalated": escalated_count,
                "failed": failed_count,
                "timestamp": datetime.now().isoformat()
            }
        except Exception as e:
            logger.error(f"Execution cycle error: {e}")
            return {"executed": 0, "escalated": 0, "failed": 0, "error": str(e)}

    def execute_task(self, task) -> dict:
        """Decide whether to execute or escalate a single task."""
        try:
            logger.info(f"Processing task {task.id}: {task.name}")

            # Load context
            context = self.context_loader.build_context(task)

            # Reason about decision
            decision = self.reasoning_engine.reason(task, context)

            # Log decision
            self.audit_trail.log_decision(decision)

            # Execute or escalate
            if decision.decision_type == "EXECUTE":
                logger.info(f"Executing task {task.id}")
                # In real execution, would call executor methods here
                # For now, just log
                return {"task_id": task.id, "status": "executed"}
            else:
                logger.info(f"Escalating task {task.id}")
                return self.escalate_task(task, decision)
        except Exception as e:
            logger.error(f"execute_task error for {task.id}: {e}")
            return {"task_id": task.id, "status": "failed", "error": str(e)}

    def escalate_task(self, task, decision) -> dict:
        """Present escalation to user and wait for approval."""
        try:
            logger.info(f"Escalating task {task.id} for user approval")

            context = self.context_loader.build_context(task)
            prompt = self.escalation_handler.format_escalation_prompt(task, context, decision)

            # Print prompt (or send to user)
            print(prompt)

            # Get user response
            response = input()
            user_approved = response.lower() in ['y', 'yes', 'approve']

            # Log response
            self.escalation_handler.log_escalation_decision(
                decision=decision,
                user_response="approved" if user_approved else "rejected"
            )

            return {
                "task_id": task.id,
                "status": "escalated",
                "user_response": "approved" if user_approved else "rejected"
            }
        except Exception as e:
            logger.error(f"escalate_task error for {task.id}: {e}")
            return {"task_id": task.id, "status": "failed", "error": str(e)}

    def send_daily_report(self, date: str = None) -> bool:
        """Generate and send daily execution report."""
        try:
            if not date:
                date = datetime.now().strftime('%Y-%m-%d')

            logger.info(f"Sending daily report for {date}")
            return self.reporter.send_daily_report(date=date)
        except Exception as e:
            logger.error(f"send_daily_report error: {e}")
            return False
