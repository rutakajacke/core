import subprocess
import logging
from pathlib import Path
from datetime import datetime
from execution_engine.utils import write_file_safe

logger = logging.getLogger(__name__)


class Executor:
    """Executes decisions by writing files, editing wiki, running git commands."""

    def __init__(self, project_root: Path = None, git_user: str = "Claude"):
        """Initialize executor with project root and optional git user."""
        self.project_root = Path(project_root) if project_root else Path.cwd()
        self.git_user = git_user

    def write_file(self, path: Path, content: str) -> bool:
        """Create parent directories and write file."""
        path = Path(path)
        return write_file_safe(path, content)

    def update_wiki_page(self, path: Path, old_str: str, new_str: str) -> bool:
        """Update wiki page by replacing content, preserving frontmatter."""
        path = Path(path)
        if not path.exists():
            logger.error(f"Wiki page not found: {path}")
            return False

        content = path.read_text(encoding="utf-8")

        if old_str not in content:
            logger.warning(f"String not found in {path}: {old_str[:50]}")
            return False

        updated = content.replace(old_str, new_str, 1)
        return write_file_safe(path, updated)

    def git_add(self, path: Path) -> bool:
        """Stage file in git."""
        try:
            result = subprocess.run(
                ["git", "add", str(path)],
                cwd=self.project_root,
                capture_output=True,
                text=True,
                timeout=10
            )
            if result.returncode == 0:
                logger.info(f"Staged: {path}")
                return True
            else:
                logger.error(f"git add failed: {result.stderr}")
                return False
        except Exception as e:
            logger.error(f"git_add error: {e}")
            return False

    def git_commit(self, message: str, task_id: str = None, confidence: float = None) -> bool:
        """Commit staged changes with audit message."""
        try:
            commit_msg = message
            if task_id:
                commit_msg += f"\n\n[task: {task_id}]"
            if confidence is not None:
                commit_msg += f"\n[confidence: {confidence:.2f}]"

            result = subprocess.run(
                ["git", "commit", "-m", commit_msg],
                cwd=self.project_root,
                capture_output=True,
                text=True,
                timeout=10
            )
            if result.returncode == 0:
                logger.info(f"Committed: {message}")
                return True
            else:
                logger.error(f"git commit failed: {result.stderr}")
                return False
        except Exception as e:
            logger.error(f"git_commit error: {e}")
            return False

    def mark_twq_done(self, twq_path: Path) -> bool:
        """Update TWQ file status from IN-PROGRESS to DONE."""
        twq_path = Path(twq_path)
        if not twq_path.exists():
            logger.error(f"TWQ file not found: {twq_path}")
            return False

        content = twq_path.read_text(encoding="utf-8")

        if "status: IN-PROGRESS" not in content:
            logger.warning(f"Status not IN-PROGRESS in {twq_path}")
            return False

        updated = content.replace("status: IN-PROGRESS", "status: DONE", 1)
        return write_file_safe(twq_path, updated)

    def create_design_doc(self, path: Path, title: str, content: str, version: str = "1.0") -> bool:
        """Create design specification document."""
        path = Path(path)

        doc_content = f"""---
title: {title}
date: {datetime.now().strftime('%Y-%m-%d')}
version: {version}
---

{content}"""
        return write_file_safe(path, doc_content)
