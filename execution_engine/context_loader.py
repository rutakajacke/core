from pathlib import Path
from execution_engine.models import Task, Context
from execution_engine.config import WIKI_PATH, MEMORY_PATH, PROJECT_ROOT
from execution_engine.utils import parse_frontmatter, extract_wikilinks, read_file_safe

class ContextLoader:
    """Load wiki pages, constraints, memory for task context."""

    def __init__(self, wiki_root: Path = WIKI_PATH, claude_root: Path = PROJECT_ROOT, memory_root: Path = MEMORY_PATH):
        self.wiki_root = wiki_root
        self.claude_root = claude_root
        self.memory_root = memory_root

    def load_wiki_page(self, wiki_path: str) -> str:
        """Load a wiki page. Path format: 'OSCAR/concepts/oscar-brand-architecture'"""
        full_path = self.wiki_root / (wiki_path + ".md")
        content = read_file_safe(full_path)
        if content:
            return content
        return f"[Wiki page not found: {wiki_path}]"

    def load_constraints(self) -> list[str]:
        """Load project constraints from CLAUDE.md files."""
        constraints = []

        # Global constraints
        global_claude = Path.home() / ".claude" / "CLAUDE.md"
        if global_claude.exists():
            try:
                content = global_claude.read_text(encoding="utf-8")
            except (UnicodeDecodeError, FileNotFoundError):
                content = ""
            if "Hard constraints" in content or "constraints" in content.lower():
                constraints.append("[Global] No 1:1 calls, no live sessions, no direct communication")

        # Project constraints
        project_claude = self.claude_root / "CLAUDE.md"
        if project_claude.exists():
            try:
                content = project_claude.read_text(encoding="utf-8")
            except (UnicodeDecodeError, FileNotFoundError):
                content = ""
            # Extract rules from CLAUDE.md
            if "Do not ask before general wiki edits" in content:
                constraints.append("[Project] Wiki edits OK without approval")
            if "no force-push" in content.lower() or "force push" in content.lower():
                constraints.append("[Project] No force-push without review")
            # Look for any "- " patterns as constraints
            if "- No force pushes" in content or "- No 1:1 calls" in content:
                constraints.append("[Project] Hard constraints from CLAUDE.md")

        return constraints

    def load_user_memory(self) -> dict[str, str]:
        """Load user profile + feedback from memory."""
        user_memory = {}

        # Load user profile
        profile_file = self.memory_root / "user_ruta_profile.md"
        if profile_file.exists():
            user_memory["profile"] = profile_file.read_text()

        # Load feedback files
        for feedback_file in self.memory_root.glob("feedback_*.md"):
            key = feedback_file.stem  # "feedback_wiki_edits" → "feedback_wiki_edits"
            user_memory[key] = feedback_file.read_text()

        return user_memory

    def load_related_wiki(self, source_page: str, depth: int = 2) -> dict[str, str]:
        """Load source page + referenced pages (via [[wikilinks]])."""
        pages = {}
        visited = set()

        def _load_recursive(page_path: str, current_depth: int):
            if current_depth == 0 or page_path in visited:
                return
            visited.add(page_path)

            content = self.load_wiki_page(page_path)
            pages[page_path] = content

            # Extract links and load recursively
            links = extract_wikilinks(content)
            for link in links:
                _load_recursive(link, current_depth - 1)

        _load_recursive(source_page, depth)
        return pages

    def build_context(self, task: Task) -> Context:
        """Build full Context object for a task."""
        wiki_pages = self.load_related_wiki(task.source_page, depth=2)
        constraints = self.load_constraints()
        user_memory = self.load_user_memory()

        return Context(
            task_id=task.id,
            task_name=task.name,
            wiki_pages=wiki_pages,
            constraints=constraints,
            user_patterns=user_memory,
            execution_history=[]  # TODO: load from audit trail
        )
