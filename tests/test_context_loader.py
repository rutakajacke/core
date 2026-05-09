from pathlib import Path
from execution_engine.context_loader import ContextLoader
from execution_engine.models import Task
from datetime import datetime
import pytest

def test_load_wiki_page(tmp_path):
    """Load a wiki page by path."""
    wiki_dir = tmp_path / "wiki" / "OSCAR" / "concepts"
    wiki_dir.mkdir(parents=True)

    test_page = wiki_dir / "test-page.md"
    test_page.write_text("# Test Page\nContent here.")

    loader = ContextLoader(wiki_root=tmp_path / "wiki")
    content = loader.load_wiki_page("OSCAR/concepts/test-page")

    assert "Test Page" in content
    assert "Content here" in content

def test_load_constraints(tmp_path):
    """Load project constraints from CLAUDE.md."""
    claude_md = tmp_path / "CLAUDE.md"
    claude_md.write_text("""
# Project Rules
- No force pushes
- Wiki edits OK without approval
- No 1:1 calls
""")

    loader = ContextLoader(claude_root=tmp_path)
    constraints = loader.load_constraints()

    # Should extract at least one constraint mentioning force-push or hard constraints
    constraints_str = str(constraints).lower()
    assert "force" in constraints_str or "constraints" in constraints_str

def test_build_context():
    """Build full Context object for a task."""
    from execution_engine.models import Context

    task = Task("001", "Test", "HIGH", "READY", datetime.now(), "wiki/test", "Do it", theme="TEST")

    loader = ContextLoader()
    context = loader.build_context(task)

    assert context.task_id == "001"
    assert context.task_name == "Test"
    assert isinstance(context.constraints, list)
