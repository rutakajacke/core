"""Tests for ReasoningEngine: confidence scoring and decision logic."""

from execution_engine.reasoning_engine import ReasoningEngine
from execution_engine.models import Task, Context, Decision
from datetime import datetime
import pytest


class TestConfidenceScoring:
    """Test confidence scoring for various task types."""

    def test_score_confidence_routine_task(self):
        """Routine wiki edit task should have high confidence."""
        task = Task(
            id="001",
            name="Wiki Cross-Link Audit",
            priority="MEDIUM",
            status="READY",
            created=datetime.now(),
            source_page="wiki/test",
            description="Fix wiki links",
            theme="TEST"
        )
        context = Context(
            task_id="001",
            task_name="Wiki Cross-Link Audit",
            wiki_pages={},
            constraints=["Wiki edits OK without approval"],
            user_patterns={"feedback_wiki_edits": "Do not ask before general wiki edits"},
            execution_history=[]
        )

        engine = ReasoningEngine()
        confidence = engine.score_confidence(task, context)

        assert confidence >= 0.85, f"Routine wiki task should have high confidence, got {confidence}"

    def test_score_confidence_novel_task(self):
        """Production deployment should have lower confidence."""
        task = Task(
            id="013",
            name="Deploy Agentic OS",
            priority="HIGH",
            status="READY",
            created=datetime.now(),
            source_page="wiki/AGENTIC-OS/test",
            description="Deploy to production",
            theme="AGENTIC-OS"
        )
        context = Context(
            task_id="013",
            task_name="Deploy Agentic OS",
            wiki_pages={"agentic-os": "live client system"},
            constraints=["No production deploys without verification"],
            user_patterns={},
            execution_history=[]
        )

        engine = ReasoningEngine()
        confidence = engine.score_confidence(task, context)

        assert confidence < 0.75, f"Production task should have lower confidence, got {confidence}"

    def test_score_confidence_routine_org_task(self):
        """Routine organization task (not wiki) should have high confidence."""
        task = Task(
            id="002",
            name="Organize Files",
            priority="MEDIUM",
            status="READY",
            created=datetime.now(),
            source_page="wiki/CORE/concepts",
            description="Reorganize folder structure",
            theme="CORE"
        )
        context = Context(
            task_id="002",
            task_name="Organize Files",
            wiki_pages={},
            constraints=[],
            user_patterns={},
            execution_history=["001", "002", "003"]  # history of similar tasks
        )

        engine = ReasoningEngine()
        confidence = engine.score_confidence(task, context)

        assert confidence >= 0.70, f"Org task with history should have moderate-high confidence, got {confidence}"

    def test_score_confidence_irreversible_action(self):
        """Publish/delete tasks should have reduced confidence."""
        task = Task(
            id="004",
            name="Publish EP001",
            priority="HIGH",
            status="READY",
            created=datetime.now(),
            source_page="wiki/OSCAR",
            description="Publish video to production",
            theme="OSCAR"
        )
        context = Context(
            task_id="004",
            task_name="Publish EP001",
            wiki_pages={},
            constraints=[],
            user_patterns={},
            execution_history=[]
        )

        engine = ReasoningEngine()
        confidence = engine.score_confidence(task, context)

        assert confidence < 0.70, f"Irreversible action should reduce confidence, got {confidence}"


class TestDecisionLogic:
    """Test decision logic (EXECUTE vs ESCALATE)."""

    def test_decision_execute_wiki_task(self):
        """High-confidence reversible task → EXECUTE."""
        task = Task(
            id="001",
            name="Wiki Edit",
            priority="MEDIUM",
            status="READY",
            created=datetime.now(),
            source_page="wiki/test",
            description="Edit wiki page",
            theme="TEST"
        )
        context = Context(
            task_id="001",
            task_name="Wiki Edit",
            wiki_pages={},
            constraints=["Wiki OK"],
            user_patterns={"feedback_wiki_edits": "Do not ask"},
            execution_history=[]
        )

        engine = ReasoningEngine()
        decision = engine.reason(task, context)

        assert decision.decision_type == "EXECUTE", f"Expected EXECUTE, got {decision.decision_type}"
        assert decision.confidence >= 0.80, f"Expected confidence >= 0.80, got {decision.confidence}"

    def test_decision_escalate_irreversible(self):
        """Publishing task (irreversible) → ESCALATE."""
        task = Task(
            id="004",
            name="Publish EP001",
            priority="HIGH",
            status="READY",
            created=datetime.now(),
            source_page="wiki/OSCAR/test",
            description="Publish video to YouTube",
            theme="OSCAR"
        )
        context = Context(
            task_id="004",
            task_name="Publish EP001",
            wiki_pages={"oscar": "character locked"},
            constraints=[],
            user_patterns={},
            execution_history=[]
        )

        engine = ReasoningEngine()
        decision = engine.reason(task, context)

        assert decision.decision_type == "ESCALATE", f"Expected ESCALATE, got {decision.decision_type}"
        assert "irreversible" in decision.escalation_reason.lower(), \
            f"Expected 'irreversible' in reason, got: {decision.escalation_reason}"

    def test_decision_escalate_blocked(self):
        """Blocked task → ESCALATE (wait for blocker)."""
        task = Task(
            id="004",
            name="EP001 Production",
            priority="HIGH",
            status="READY",
            created=datetime.now(),
            source_page="wiki/test",
            description="Produce episode",
            theme="OSCAR",
            blocked_by=["003"]
        )
        context = Context(
            task_id="004",
            task_name="EP001",
            wiki_pages={},
            constraints=[],
            user_patterns={},
            execution_history=[]
        )

        engine = ReasoningEngine()
        decision = engine.reason(task, context)

        assert decision.decision_type == "ESCALATE", f"Expected ESCALATE, got {decision.decision_type}"
        assert "blocked" in decision.escalation_reason.lower(), \
            f"Expected 'blocked' in reason, got: {decision.escalation_reason}"

    def test_decision_escalate_low_confidence(self):
        """Low-confidence task → ESCALATE."""
        task = Task(
            id="005",
            name="Deploy System",
            priority="HIGH",
            status="READY",
            created=datetime.now(),
            source_page="wiki/AGENTIC-OS",
            description="Deploy Agentic OS to production",
            theme="AGENTIC-OS"
        )
        context = Context(
            task_id="005",
            task_name="Deploy System",
            wiki_pages={},
            constraints=["No production deploys without verification"],
            user_patterns={},
            execution_history=[]
        )

        engine = ReasoningEngine()
        decision = engine.reason(task, context)

        assert decision.decision_type == "ESCALATE", f"Expected ESCALATE, got {decision.decision_type}"
        assert decision.confidence < 0.80, f"Expected confidence < 0.80, got {decision.confidence}"


class TestDecisionProperties:
    """Test properties of Decision objects."""

    def test_decision_has_action_on_execute(self):
        """EXECUTE decision should have an action."""
        task = Task(
            id="001",
            name="Wiki Edit",
            priority="MEDIUM",
            status="READY",
            created=datetime.now(),
            source_page="wiki/test",
            description="Fix link",
            theme="TEST"
        )
        context = Context(
            task_id="001",
            task_name="Wiki Edit",
            wiki_pages={},
            constraints=[],
            user_patterns={"feedback_wiki_edits": "Do not ask"},
            execution_history=[]
        )

        engine = ReasoningEngine()
        decision = engine.reason(task, context)

        if decision.decision_type == "EXECUTE":
            assert decision.action is not None, "EXECUTE decision must have action"

    def test_decision_has_escalation_reason_on_escalate(self):
        """ESCALATE decision should have escalation_reason."""
        task = Task(
            id="004",
            name="Publish EP001",
            priority="HIGH",
            status="READY",
            created=datetime.now(),
            source_page="wiki/OSCAR",
            description="Publish video",
            theme="OSCAR"
        )
        context = Context(
            task_id="004",
            task_name="Publish EP001",
            wiki_pages={},
            constraints=[],
            user_patterns={},
            execution_history=[]
        )

        engine = ReasoningEngine()
        decision = engine.reason(task, context)

        if decision.decision_type == "ESCALATE":
            assert decision.escalation_reason is not None, "ESCALATE decision must have escalation_reason"

    def test_decision_is_safe_on_high_confidence_execute(self):
        """is_safe() should return True for EXECUTE with confidence >= 0.85."""
        task = Task(
            id="001",
            name="Wiki Edit",
            priority="MEDIUM",
            status="READY",
            created=datetime.now(),
            source_page="wiki/test",
            description="Edit wiki page",
            theme="TEST"
        )
        context = Context(
            task_id="001",
            task_name="Wiki Edit",
            wiki_pages={},
            constraints=["Wiki OK"],
            user_patterns={"feedback_wiki_edits": "Do not ask"},
            execution_history=[]
        )

        engine = ReasoningEngine()
        decision = engine.reason(task, context)

        if decision.confidence >= 0.85:
            assert decision.is_safe(), "High-confidence EXECUTE should be safe"
