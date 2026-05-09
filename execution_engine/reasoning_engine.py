"""Reasoning Engine: Confidence scoring and decision logic for task execution.

Determines whether a task should be EXECUTE (autonomous) or ESCALATE (human review).
Uses heuristic confidence scoring based on task characteristics and context patterns.
"""

from execution_engine.models import Task, Context, Decision
from execution_engine.config import CLAUDE_API_KEY
from typing import Optional
import anthropic


class ReasoningEngine:
    """Reasons through task decisions using confidence scoring and decision logic."""

    def __init__(self, api_key: str = CLAUDE_API_KEY):
        """Initialize ReasoningEngine.

        Args:
            api_key: Claude API key (optional, used for Phase 2+ reasoning)
        """
        self.client = anthropic.Anthropic(api_key=api_key) if api_key else None

    def score_confidence(self, task: Task, context: Context) -> float:
        """Score 0.0-1.0 confidence for autonomous execution.

        Factors:
        - Routine pattern (wiki edit, org) → 85-92%
        - User explicitly allows → +5%
        - Reversible action → base high
        - Novel situation / no history → -10-15%
        - Production/irreversible (publish/deploy/delete) → -30%

        Args:
            task: Task to score
            context: Context with wiki pages, constraints, user patterns, history

        Returns:
            float: Confidence score 0.0-1.0
        """
        base = 0.5

        # Check if routine wiki task
        is_wiki_task = "wiki" in task.name.lower() or "wiki" in task.source_page.lower()
        if is_wiki_task:
            base = 0.88
            # Check user patterns for explicit wiki approval
            for pattern in context.user_patterns.values():
                if "wiki edits ok" in pattern.lower() or "wiki edit" in pattern.lower():
                    base = 0.92
                    break

        # Check if irreversible (publish, deploy, delete, force-push)
        irreversible_keywords = ["publish", "deploy", "delete", "force", "remove"]
        is_irreversible = any(
            kw in task.description.lower() for kw in irreversible_keywords
        )
        if is_irreversible:
            base -= 0.30

        # Boost for execution history (similar tasks done before)
        if len(context.execution_history) > 0 and not is_irreversible:
            base += 0.05

        # Penalize for lack of history on non-wiki tasks
        if len(context.execution_history) == 0 and not is_wiki_task and base < 0.75:
            base -= 0.10

        # Clamp to 0.0-1.0
        return max(0.0, min(1.0, base))

    def reason(self, task: Task, context: Context) -> Decision:
        """Multi-step reasoning to decide EXECUTE or ESCALATE.

        Decision logic:
        1. Check for blockers → ESCALATE (wait for dependencies)
        2. Score confidence
        3. Check for irreversible actions
        4. If confidence >= 0.80 AND reversible → EXECUTE
        5. Otherwise → ESCALATE

        Args:
            task: Task to reason about
            context: Context with wiki pages, constraints, user patterns

        Returns:
            Decision object with decision_type (EXECUTE or ESCALATE) and reasoning
        """

        # Step 1: Check for blockers
        if task.blocked_by:
            return Decision(
                task_id=task.id,
                decision_type="ESCALATE",
                confidence=0.0,
                reasoning="Task has blockers that must be resolved first",
                escalation_reason=f"Task is blocked by: {', '.join(task.blocked_by)}. Resolve dependencies before executing.",
            )

        # Step 2: Score confidence
        confidence = self.score_confidence(task, context)

        # Step 3: Check for irreversible actions
        irreversible_keywords = [
            "publish",
            "deploy",
            "delete",
            "force-push",
            "remove",
        ]
        is_irreversible = any(
            kw in task.description.lower() for kw in irreversible_keywords
        )

        # Step 4: Decision logic
        if confidence >= 0.80 and not is_irreversible:
            return Decision(
                task_id=task.id,
                decision_type="EXECUTE",
                confidence=confidence,
                reasoning=f"High confidence ({confidence:.0%}), reversible action, user patterns align",
                action=f"Execute: {task.description}",
            )
        else:
            # Step 5: Build escalation reason
            reason_parts = []
            if confidence < 0.80:
                reason_parts.append(
                    f"Confidence below threshold ({confidence:.0%} < 80%)"
                )
            if is_irreversible:
                reason_parts.append(
                    "Action is irreversible (publish/deploy/delete) — requires human approval"
                )

            escalation_reason = "; ".join(reason_parts)

            return Decision(
                task_id=task.id,
                decision_type="ESCALATE",
                confidence=confidence,
                reasoning=f"Cannot auto-execute: {escalation_reason}",
                escalation_reason=escalation_reason,
            )

    def reason_with_claude(self, task: Task, context: Context) -> Decision:
        """Use Claude for sophisticated reasoning (Phase 2+).

        When available, calls Claude API for nuanced judgment on edge cases.
        Falls back to score_confidence logic if API unavailable.

        Args:
            task: Task to reason about
            context: Context with wiki pages, constraints, user patterns

        Returns:
            Decision object (from Claude reasoning or heuristic fallback)
        """
        if not self.client:
            # Fall back to heuristic reasoning
            return self.reason(task, context)

        # Phase 2: Call Claude API for reasoning
        # TODO: Implement Claude-based reasoning with prompt injection
        pass
