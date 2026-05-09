"""Task Orchestrator: loads, groups, sorts, and queues TWQ tasks."""

from pathlib import Path
from execution_engine.models import Task
from execution_engine.config import TWQ_PATH
import logging

logger = logging.getLogger(__name__)


class TaskOrchestrator:
    """Orchestrates task loading, grouping, sorting, and queueing.

    Responsibilities:
    - Load TWQ markdown files from disk
    - Parse into Task objects
    - Group by theme (OSCAR, FREELANCE, CORE, etc.)
    - Sort by priority (HIGH > MEDIUM > LOW)
    - Queue for execution
    """

    def __init__(self, twq_path: Path = TWQ_PATH):
        """Initialize TaskOrchestrator.

        Args:
            twq_path: Path to TWQ directory (default: PROJECT_ROOT/TWQ)
        """
        self.twq_path = twq_path
        logger.info(f"TaskOrchestrator initialized with TWQ path: {self.twq_path}")

    def load_tasks(self) -> list[Task]:
        """Load all READY tasks from TWQ directory.

        Reads all .md files in self.twq_path, parses them into Task objects,
        and filters to only READY tasks (excludes BLOCKED, IN-PROGRESS, DONE).

        Returns:
            List of Task objects, sorted by filename (which correlates with ID)
        """
        tasks = []
        if not self.twq_path.exists():
            logger.warning(f"TWQ directory does not exist: {self.twq_path}")
            return tasks

        for twq_file in sorted(self.twq_path.glob("*.md")):
            try:
                content = twq_file.read_text(encoding="utf-8")
                task = Task.from_content(content, twq_file)
                if task.status == "READY":
                    tasks.append(task)
                    logger.debug(f"Loaded READY task: {task.id} ({task.name})")
                else:
                    logger.debug(f"Skipped task (status={task.status}): {task.id}")
            except Exception as e:
                logger.error(f"Failed to parse TWQ file {twq_file}: {e}")

        logger.info(f"Loaded {len(tasks)} READY tasks from {self.twq_path}")
        return tasks

    def group_by_theme(self, tasks: list[Task]) -> dict[str, list[Task]]:
        """Group tasks by theme (OSCAR, FREELANCE, CORE, etc.).

        Args:
            tasks: List of Task objects

        Returns:
            Dictionary mapping theme name (str) to list of Task objects
        """
        grouped = {}
        for task in tasks:
            if task.theme not in grouped:
                grouped[task.theme] = []
            grouped[task.theme].append(task)

        logger.info(f"Grouped {len(tasks)} tasks into {len(grouped)} themes: {list(grouped.keys())}")
        return grouped

    def sort_by_priority(self, tasks: list[Task]) -> list[Task]:
        """Sort tasks by priority: HIGH > MEDIUM > LOW.

        Args:
            tasks: List of Task objects

        Returns:
            List of Task objects sorted by priority
        """
        priority_order = {"HIGH": 0, "MEDIUM": 1, "LOW": 2}
        sorted_tasks = sorted(tasks, key=lambda t: priority_order.get(t.priority, 3))
        return sorted_tasks

    def orchestrate(self) -> list[list[Task]]:
        """Full orchestration: load, group, sort tasks.

        Workflow:
        1. Load all READY tasks from TWQ
        2. Group by theme
        3. Sort each theme by priority
        4. Return as batches (one list per theme)

        Returns:
            List of task batches, where each batch is tasks of one theme, sorted by priority
        """
        tasks = self.load_tasks()
        grouped = self.group_by_theme(tasks)

        batches = []
        for theme, theme_tasks in grouped.items():
            sorted_theme_tasks = self.sort_by_priority(theme_tasks)
            batches.append(sorted_theme_tasks)
            logger.debug(f"Theme {theme}: {len(sorted_theme_tasks)} tasks (priority-sorted)")

        logger.info(f"Orchestration complete: {len(batches)} batches, {len(tasks)} total tasks")
        return batches

    def get_next_task(self, tasks: list[Task]) -> Task | None:
        """Get the next highest-priority task from a list.

        Args:
            tasks: List of Task objects

        Returns:
            Task with highest priority, or None if list is empty
        """
        if not tasks:
            return None

        sorted_tasks = self.sort_by_priority(tasks)
        return sorted_tasks[0]
