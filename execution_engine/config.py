"""Configuration for Execution Engine."""

from pathlib import Path
import os
import logging

# Base paths
PROJECT_ROOT = Path(__file__).parent.parent
WIKI_PATH = PROJECT_ROOT / "wiki"
RAW_PATH = PROJECT_ROOT / "raw"
DOCS_PATH = PROJECT_ROOT / "docs"
TWQ_PATH = PROJECT_ROOT / "TWQ"
MEMORY_PATH = Path.home() / ".claude" / "projects" / "C--Users-rutak-Desktop--CORE" / "memory"

# API keys
CLAUDE_API_KEY = os.getenv("CLAUDE_API_KEY", "")
# Note: CLAUDE_API_KEY is required for actual execution, but optional for testing

# Execution settings
CONFIDENCE_THRESHOLD = 0.80  # Execute if confidence >= 80%
MAX_PARALLEL_TASKS = 5
TASK_TIMEOUT_SECONDS = 300

# Escalation settings
APPROVAL_TIMEOUT_HOURS = 24

# Email settings
SMTP_SERVER = os.getenv("SMTP_SERVER", "smtp.gmail.com")
try:
    SMTP_PORT = int(os.getenv("SMTP_PORT", "587"))
except ValueError:
    raise ValueError("SMTP_PORT must be a valid integer")
EMAIL_FROM = os.getenv("EMAIL_FROM")
EMAIL_TO = os.getenv("EMAIL_TO")
SMTP_PASSWORD = os.getenv("SMTP_PASSWORD")

# Logging
LOG_FILE = PROJECT_ROOT / "logs" / "execution-engine.log"


def ensure_log_directory():
    """Ensure logging directory exists."""
    LOG_FILE.parent.mkdir(parents=True, exist_ok=True)


logger = logging.getLogger(__name__)
logger.info(f"Config loaded: Wiki at {WIKI_PATH}, TWQ at {TWQ_PATH}")
