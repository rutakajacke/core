"""Data models for Execution Engine: Task, Context, Decision."""

from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional
from datetime import datetime
from execution_engine.utils import parse_frontmatter


@dataclass
class Task:
    """Represents a single TWQ task."""
    id: str  # "001", "002", etc.
    name: str
    priority: str  # HIGH, MEDIUM, LOW
    status: str  # READY, IN-PROGRESS, BLOCKED, DONE
    created: datetime
    source_page: str  # wiki path
    description: str
    blocked_by: list[str] = field(default_factory=list)  # task IDs
    theme: str = ""  # OSCAR, FREELANCE, CORE, etc.

    @classmethod
    def from_content(cls, content: str, path: Path) -> "Task":
        """Parse TWQ markdown file into Task.

        Args:
            content: Full markdown content of TWQ file (with frontmatter)
            path: Path to the TWQ file (used to extract ID)

        Returns:
            Task object with all fields populated
        """
        fm, body = parse_frontmatter(content)

        # Extract task ID from filename: "001-slug" → "001"
        task_id = path.stem.split("-")[0]
        name = fm.get("title", "Untitled").strip('"')
        priority = fm.get("Priority", "MEDIUM")
        status = fm.get("Status", "READY")

        # Parse created date
        created_str = fm.get("Created", datetime.now().isoformat())
        try:
            created = datetime.fromisoformat(created_str)
        except (ValueError, TypeError):
            created = datetime.now()

        source_page = fm.get("Source", "")

        # Infer theme from source page
        theme = "UNKNOWN"
        if "OSCAR" in source_page:
            theme = "OSCAR"
        elif "FREELANCE" in source_page:
            theme = "FREELANCE"
        elif "CORE" in source_page:
            theme = "CORE"
        elif "AGENTIC-OS" in source_page:
            theme = "AGENTIC-OS"
        elif "BOOKS" in source_page:
            theme = "BOOKS"
        elif "NOWCLOCK" in source_page:
            theme = "NOWCLOCK"
        elif "VISKIS" in source_page:
            theme = "VISKIS"
        elif "_shared" in source_page:
            theme = "SHARED"

        return cls(
            id=task_id,
            name=name,
            priority=priority,
            status=status,
            created=created,
            source_page=source_page,
            description=body.strip(),
            theme=theme
        )


@dataclass
class Context:
    """Context for a task: wiki pages, constraints, user patterns."""
    task_id: str
    task_name: str
    wiki_pages: dict[str, str]  # path → content
    constraints: list[str]  # user/project rules
    user_patterns: dict[str, str] = field(default_factory=dict)  # key → pattern
    execution_history: list[str] = field(default_factory=list)  # past similar tasks

    def summary(self) -> str:
        """Generate text summary of context for Claude.

        Returns:
            Human-readable markdown-formatted summary for prompt injection
        """
        lines = [
            f"Task: {self.task_name}",
            f"Wiki pages loaded: {len(self.wiki_pages)}",
            f"Constraints: {', '.join(self.constraints)}",
            "",
            "Wiki content:",
        ]
        for path, content in self.wiki_pages.items():
            lines.append(f"\n## {path}")
            # First 500 chars to avoid overwhelming context
            preview = content[:500]
            if len(content) > 500:
                preview += "\n... (truncated)"
            lines.append(preview)

        return "\n".join(lines)


@dataclass
class Decision:
    """Result of reasoning engine decision on whether to EXECUTE or ESCALATE."""
    task_id: str
    decision_type: str  # "EXECUTE" or "ESCALATE"
    confidence: float  # 0.0-1.0
    reasoning: str
    action: Optional[str] = None  # What to execute (e.g., tool call, file path)
    escalation_reason: Optional[str] = None  # Why escalate (human needed)
    timestamp: datetime = field(default_factory=datetime.now)

    def is_safe(self) -> bool:
        """Return True if decision is EXECUTE with confidence >= 0.85."""
        return self.decision_type == "EXECUTE" and self.confidence >= 0.85
