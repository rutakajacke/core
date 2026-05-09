#!/usr/bin/env python3
"""CLI entry point for Execution Engine."""

import argparse
import logging
from pathlib import Path
from execution_engine.engine import ExecutionEngine
from execution_engine.config import ensure_log_directory

# Setup logging
ensure_log_directory()
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler('logs/execution-engine.log')
    ]
)


def main():
    """Main CLI entry point."""
    parser = argparse.ArgumentParser(
        description="Execution Engine — AI-driven task automation"
    )
    parser.add_argument(
        "--project-root",
        type=Path,
        default=Path.cwd(),
        help="Project root directory (default: current working directory)"
    )
    parser.add_argument(
        "--cycle",
        action="store_true",
        help="Run one execution cycle (load, decide, execute, log)"
    )
    parser.add_argument(
        "--report",
        action="store_true",
        help="Send daily execution report"
    )
    parser.add_argument(
        "--date",
        type=str,
        help="Date for report (YYYY-MM-DD, default: today)"
    )

    args = parser.parse_args()

    # Initialize engine
    engine = ExecutionEngine(project_root=args.project_root)

    # Run requested action
    if args.cycle:
        result = engine.run_execution_cycle()
        print(f"Execution cycle complete: {result}")
    elif args.report:
        success = engine.send_daily_report(date=args.date)
        if success:
            print("Report sent successfully")
        else:
            print("Failed to send report")
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
