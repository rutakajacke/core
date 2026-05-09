"""Utility functions for Execution Engine."""

from pathlib import Path
import re
from typing import Optional


def parse_frontmatter(content: str) -> tuple[dict, str]:
    """Parse YAML frontmatter from markdown file.

    Returns: (frontmatter_dict, content_without_frontmatter)
    """
    if not content.startswith("---"):
        return {}, content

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
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")
    return True


def slugify(text: str) -> str:
    """Convert text to kebab-case slug."""
    return re.sub(r'[^\w-]', '', text.lower().replace(' ', '-'))
