"""Utility functions for Execution Engine."""

from pathlib import Path
import re
import logging
from typing import Optional

logger = logging.getLogger(__name__)


def parse_frontmatter(content: str) -> tuple[dict, str]:
    """Parse YAML frontmatter from markdown file.

    Returns: (frontmatter_dict, content_without_frontmatter)
    Raises: ValueError if frontmatter is malformed.
    """
    if not content.startswith("---"):
        return {}, content

    try:
        lines = content.split("\n", 1)[1].split("\n")
        end_idx = 0
        for i, line in enumerate(lines):
            if line.strip() == "---":
                end_idx = i
                break

        fm_lines = lines[:end_idx]
        fm_dict = {}
        for line in fm_lines:
            if ":" in line:
                key, val = line.split(":", 1)
                fm_dict[key.strip()] = val.strip()

        rest = "\n".join(lines[end_idx + 1:])
        return fm_dict, rest
    except Exception as e:
        logger.error(f"Error parsing frontmatter: {e}")
        raise ValueError(f"Malformed YAML frontmatter: {e}") from e


def extract_wikilinks(content: str) -> list[str]:
    """Extract [[wiki/links]] from markdown content."""
    return re.findall(r'\[\[([^\]]+)\]\]', content)


def read_file_safe(path: Path) -> Optional[str]:
    """Read file, return None if not found."""
    if path.exists():
        return path.read_text(encoding="utf-8")
    return None


def write_file_safe(path: Path, content: str) -> bool:
    """Write file, create parents if needed. Return success."""
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
        return True
    except Exception as e:
        logger.error(f"Failed to write file {path}: {e}")
        return False


def slugify(text: str) -> str:
    """Convert text to kebab-case slug.

    - Converts to lowercase
    - Replaces spaces and underscores with hyphens
    - Removes non-alphanumeric characters (except hyphens)
    - Collapses consecutive hyphens
    """
    # Replace spaces and underscores with hyphens
    text = text.lower().replace(' ', '-').replace('_', '-')
    # Remove non-alphanumeric characters except hyphens
    text = re.sub(r'[^\w-]', '', text)
    # Collapse consecutive hyphens
    text = re.sub(r'-+', '-', text)
    # Strip hyphens from start and end
    text = text.strip('-')
    return text
