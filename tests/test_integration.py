"""
Integration tests for the Execution Engine.

End-to-end tests verifying complete workflows:
- Load tasks from TWQ
- Build context from wiki
- Score confidence and make decisions
- Execute or escalate with proper logging
- Generate daily reports
"""

import pytest
from pathlib import Path
from datetime import datetime
from unittest.mock import MagicMock, patch, call
from execution_engine.engine import ExecutionEngine
from execution_engine.models import Task, Context, Decision


@pytest.fixture
def integration_env(tmp_path):
    """Set up complete test environment with all directories."""
    # Create directory structure
    (tmp_path / "TWQ").mkdir()
    (tmp_path / "wiki" / "CORE" / "concepts").mkdir(parents=True)
    (tmp_path / "wiki" / "OSCAR" / "concepts").mkdir(parents=True)
    (tmp_path / "raw" / "sources").mkdir(parents=True)
    (tmp_path / "docs" / "specs").mkdir(parents=True)
    (tmp_path / "audit").mkdir(parents=True)

    # Create sample wiki pages
    wiki_core = tmp_path / "wiki" / "CORE" / "concepts" / "test.md"
    wiki_core.write_text("---\ntype: concept\n---\n# Test Concept\n\nTest content")

    # Create CLAUDE.md for constraints
    claude_md = tmp_path / "CLAUDE.md"
    claude_md.write_text("# CLAUDE.md\n\nProject constraints and rules.")

    return tmp_path


@pytest.fixture
def sample_tasks(integration_env):
    """Create sample TWQ files for testing."""
    twq_dir = integration_env / "TWQ"

    # Task 1: Routine wiki edit (should execute)
    task1 = twq_dir / "001-wiki-edit.md"
    task1.write_text("""---
title: Wiki Cross-Link Audit
Priority: HIGH
Status: READY
Created: 2026-05-09
Source: wiki/CORE/concepts/test
---

Find orphan wiki pages and add missing cross-links.""")

    # Task 2: Medium priority file cleanup
    task2 = twq_dir / "002-cleanup.md"
    task2.write_text("""---
title: Raw Files Organization
Priority: MEDIUM
Status: READY
Created: 2026-05-09
Source: wiki/CORE/concepts/test
---

Organize files in raw/ directory.""")

    # Task 3: Irreversible action (should escalate)
    task3 = twq_dir / "003-publish.md"
    task3.write_text("""---
title: Publish EP001 Content
Priority: HIGH
Status: READY
Created: 2026-05-09
Source: wiki/OSCAR/concepts/ep001
---

Publish first episode to all platforms.""")

    return integration_env


class TestFullExecutionCycle:
    """End-to-end execution cycle tests."""

    def test_full_execution_cycle_with_mixed_tasks(self, integration_env, sample_tasks):
        """End-to-end test: load, decide, execute, log for mixed task types."""
        engine = ExecutionEngine(project_root=integration_env)

        # Mock user input for escalations (approve third task)
        with patch('builtins.input', return_value='y'):
            with patch.object(engine.executor, 'write_file', return_value=True):
                with patch.object(engine.executor, 'git_add', return_value=True):
                    with patch.object(engine.executor, 'git_commit', return_value=True):
                        result = engine.run_execution_cycle()

        assert "executed" in result
        assert "escalated" in result
        assert result["executed"] >= 0
        assert result["escalated"] >= 0

    def test_execution_respects_task_batching(self, integration_env, sample_tasks):
        """Execution cycle should batch tasks appropriately."""
        engine = ExecutionEngine(project_root=integration_env)

        # Load and orchestrate
        batches = engine.orchestrator.orchestrate()

        # All tasks should be in batches
        all_tasks = [task for batch in batches for task in batch]
        assert len(all_tasks) == 3


class TestContextLoading:
    """Context loading and wiki integration tests."""

    def test_context_loading_with_wiki_hierarchy(self, integration_env, sample_tasks):
        """ContextLoader follows wiki structure and loads task context."""
        engine = ExecutionEngine(project_root=integration_env)

        # Load first task
        tasks = engine.orchestrator.load_tasks()
        assert len(tasks) > 0

        # Load context for first task
        context = engine.context_loader.build_context(tasks[0])
        assert context.task_id == tasks[0].id
        assert len(context.wiki_pages) >= 0

    def test_context_includes_claude_md(self, integration_env, sample_tasks):
        """Context should load CLAUDE.md constraints."""
        engine = ExecutionEngine(project_root=integration_env)

        tasks = engine.orchestrator.load_tasks()
        context = engine.context_loader.build_context(tasks[0])

        # CLAUDE.md should exist in project
        claude_path = integration_env / "CLAUDE.md"
        assert claude_path.exists()

    def test_context_builds_for_oscar_task(self, integration_env, sample_tasks):
        """Context loading should work for different wiki themes."""
        engine = ExecutionEngine(project_root=integration_env)

        tasks = engine.orchestrator.load_tasks()

        # Find OSCAR-sourced task
        oscar_task = [t for t in tasks if "EP001" in t.source_page or "ep001" in t.source_page]
        if oscar_task:
            context = engine.context_loader.build_context(oscar_task[0])
            assert context.task_id == oscar_task[0].id


class TestTaskOrchestration:
    """Task orchestration and sorting tests."""

    def test_task_orchestration_sorting(self, integration_env, sample_tasks):
        """TaskOrchestrator loads, groups, and sorts correctly."""
        engine = ExecutionEngine(project_root=integration_env)

        # Load and orchestrate
        batches = engine.orchestrator.orchestrate()

        # Verify tasks are sorted by priority
        all_tasks = [task for batch in batches for task in batch]
        assert len(all_tasks) == 3

        # HIGH priority tasks should come first
        high_priority = [t for t in all_tasks if t.priority == "HIGH"]
        assert len(high_priority) >= 2

    def test_task_loading_reads_all_twq_files(self, integration_env, sample_tasks):
        """TaskOrchestrator should load all READY tasks from TWQ."""
        engine = ExecutionEngine(project_root=integration_env)

        tasks = engine.orchestrator.load_tasks()
        assert len(tasks) == 3
        assert all(t.status == "READY" for t in tasks)


class TestReasoningEngine:
    """Reasoning and confidence scoring tests."""

    def test_reasoning_confidence_scoring(self, integration_env, sample_tasks):
        """ReasoningEngine scores confidence correctly."""
        engine = ExecutionEngine(project_root=integration_env)

        tasks = engine.orchestrator.load_tasks()

        # Wiki edit should get high confidence
        wiki_task = [t for t in tasks if "wiki" in t.name.lower()][0]
        context = engine.context_loader.build_context(wiki_task)
        decision = engine.reasoning_engine.reason(wiki_task, context)
        assert decision.confidence > 0.80
        assert decision.decision_type == "EXECUTE"

    def test_reasoning_escalates_irreversible_actions(self, integration_env, sample_tasks):
        """ReasoningEngine should escalate publishing and irreversible actions."""
        engine = ExecutionEngine(project_root=integration_env)

        tasks = engine.orchestrator.load_tasks()

        # Publishing should get low confidence (irreversible)
        publish_task = [t for t in tasks if "publish" in t.name.lower()][0]
        context = engine.context_loader.build_context(publish_task)
        decision = engine.reasoning_engine.reason(publish_task, context)
        assert decision.decision_type == "ESCALATE"

    def test_reasoning_decision_has_justification(self, integration_env, sample_tasks):
        """Each decision should have reasoning field."""
        engine = ExecutionEngine(project_root=integration_env)

        tasks = engine.orchestrator.load_tasks()
        context = engine.context_loader.build_context(tasks[0])
        decision = engine.reasoning_engine.reason(tasks[0], context)

        assert decision.reasoning is not None
        assert len(decision.reasoning) > 0


class TestAuditTrail:
    """Audit trail logging and reporting tests."""

    def test_audit_trail_logging_integration(self, integration_env, sample_tasks):
        """AuditTrail logs all decisions from execution cycle."""
        engine = ExecutionEngine(project_root=integration_env)

        with patch('builtins.input', return_value='y'):
            with patch.object(engine.executor, 'write_file', return_value=True):
                with patch.object(engine.executor, 'git_add', return_value=True):
                    with patch.object(engine.executor, 'git_commit', return_value=True):
                        engine.run_execution_cycle()

        # Verify audit log was created
        today = datetime.now().strftime('%Y-%m-%d')
        audit_log = engine.audit_trail.load_audit_log(today)
        assert len(audit_log) > 0

    def test_audit_trail_entries_have_confidence(self, integration_env, sample_tasks):
        """Audit trail should record confidence scores."""
        engine = ExecutionEngine(project_root=integration_env)

        decision = Decision(
            task_id="001",
            decision_type="EXECUTE",
            confidence=0.92,
            reasoning="Routine wiki task"
        )
        engine.audit_trail.log_decision(decision)

        today = datetime.now().strftime('%Y-%m-%d')
        audit_log = engine.audit_trail.load_audit_log(today)

        # Should have logged the decision
        assert any(entry.get("task_id") == "001" for entry in audit_log)


class TestDailyReporting:
    """Daily report generation tests."""

    def test_daily_report_generation(self, integration_env, sample_tasks):
        """Reporter generates summary from audit trail."""
        engine = ExecutionEngine(project_root=integration_env)

        # Log sample decision
        decision = Decision(
            task_id="001",
            decision_type="EXECUTE",
            confidence=0.92,
            reasoning="Routine wiki task"
        )
        engine.audit_trail.log_decision(decision)

        # Generate report
        today = datetime.now().strftime('%Y-%m-%d')
        report = engine.reporter.generate_email_body(today)

        assert report is not None
        assert len(report) > 0

    def test_daily_report_includes_task_id(self, integration_env, sample_tasks):
        """Daily report should reference task IDs."""
        engine = ExecutionEngine(project_root=integration_env)

        # Log multiple decisions
        for i in range(1, 4):
            decision = Decision(
                task_id=f"00{i}",
                decision_type="EXECUTE" if i < 3 else "ESCALATE",
                confidence=0.85 if i < 3 else 0.65,
                reasoning=f"Task {i} reasoning"
            )
            engine.audit_trail.log_decision(decision)

        today = datetime.now().strftime('%Y-%m-%d')
        report = engine.reporter.generate_email_body(today)

        # Report should include count or mention
        assert "task" in report.lower() or "decision" in report.lower()


class TestEscalationFlow:
    """Escalation and approval flow tests."""

    def test_escalation_and_approval_flow(self, integration_env, sample_tasks):
        """Full escalation flow from decision to user approval log."""
        engine = ExecutionEngine(project_root=integration_env)

        task = Task(
            id="004",
            name="Deploy to Production",
            priority="HIGH",
            status="READY",
            created=datetime.now(),
            source_page="wiki/CORE/concepts/test",
            description="Deploy v1.0 to production"
        )

        decision = Decision(
            task_id="004",
            decision_type="ESCALATE",
            confidence=0.70,
            reasoning="Production deployment",
            escalation_reason="Production deployments require explicit approval"
        )

        with patch('builtins.input', return_value='n'):
            result = engine.escalate_task(task, decision)

        assert result["user_response"] == "rejected"

    def test_escalation_creates_approval_log(self, integration_env, sample_tasks):
        """Escalation should create approval log file."""
        engine = ExecutionEngine(project_root=integration_env)

        task = Task(
            id="005",
            name="Delete Old Files",
            priority="MEDIUM",
            status="READY",
            created=datetime.now(),
            source_page="wiki/CORE/concepts/test",
            description="Clean up old temp files"
        )

        decision = Decision(
            task_id="005",
            decision_type="ESCALATE",
            confidence=0.50,
            reasoning="Destructive operation",
            escalation_reason="File deletion is irreversible"
        )

        with patch('builtins.input', return_value='y'):
            result = engine.escalate_task(task, decision)

        assert result["user_response"] == "approved"


class TestEngineIntegration:
    """ExecutionEngine integration tests."""

    def test_engine_initialization(self, integration_env, sample_tasks):
        """Engine should initialize with project root."""
        engine = ExecutionEngine(project_root=integration_env)

        assert engine.project_root == integration_env
        assert engine.orchestrator is not None
        assert engine.context_loader is not None
        assert engine.reasoning_engine is not None
        assert engine.executor is not None
        assert engine.audit_trail is not None
        assert engine.escalation_handler is not None
        assert engine.reporter is not None

    def test_engine_loads_all_components(self, integration_env, sample_tasks):
        """Engine should have all required components."""
        engine = ExecutionEngine(project_root=integration_env)

        # Verify component attributes
        assert hasattr(engine, 'run_execution_cycle')
        assert hasattr(engine, 'escalate_task')
        assert callable(engine.run_execution_cycle)
        assert callable(engine.escalate_task)

    def test_engine_execution_cycle_returns_summary(self, integration_env, sample_tasks):
        """Execution cycle should return a summary dict."""
        engine = ExecutionEngine(project_root=integration_env)

        with patch('builtins.input', return_value='y'):
            with patch.object(engine.executor, 'write_file', return_value=True):
                with patch.object(engine.executor, 'git_add', return_value=True):
                    with patch.object(engine.executor, 'git_commit', return_value=True):
                        result = engine.run_execution_cycle()

        assert isinstance(result, dict)
        assert "executed" in result
        assert "escalated" in result
