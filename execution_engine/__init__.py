"""Execution Engine: AI-driven autonomous task automation."""

from execution_engine.models import Task, Context, Decision
from execution_engine.orchestrator import TaskOrchestrator
from execution_engine.context_loader import ContextLoader
from execution_engine.reasoning_engine import ReasoningEngine
from execution_engine.executor import Executor
from execution_engine.audit_trail import AuditTrail
from execution_engine.escalation_handler import EscalationHandler
from execution_engine.reporter import Reporter
from execution_engine.engine import ExecutionEngine

__version__ = "1.0.0"

__all__ = [
    "Task",
    "Context",
    "Decision",
    "TaskOrchestrator",
    "ContextLoader",
    "ReasoningEngine",
    "Executor",
    "AuditTrail",
    "EscalationHandler",
    "Reporter",
    "ExecutionEngine",
]
