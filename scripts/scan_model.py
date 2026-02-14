#!/usr/bin/env python3
"""
Scan ML model files for security issues using the ModelScan programmatic API.

This is the primary entry point for running model scans. It demonstrates
the full workflow: initialize scanner, execute scan, inspect results,
and generate a report.

Usage:
    python scripts/scan_model.py path/to/model.pkl
    python scripts/scan_model.py path/to/models/ --format json --output report.json
    python scripts/scan_model.py model.pt --threshold HIGH --fail-on-issues
    python scripts/scan_model.py --help
"""

import argparse
import logging
import sys
from pathlib import Path

# Add project root to path for imports
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.scanning import ModelScanner
from src.config import SettingsBuilder
from src.reporting import format_console_summary, save_json_report

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
logger = logging.getLogger(__name__)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument(
        "path",
        help="Path to a model file or directory of models to scan.",
    )
    parser.add_argument(
        "--format",
        choices=["console", "json"],
        default="console",
        help="Output format for the scan report (default: console).",
    )
    parser.add_argument(
        "--output", "-o",
        default=None,
        help="File path to save JSON report (only used with --format json).",
    )
    parser.add_argument(
        "--threshold",
        choices=["LOW", "MEDIUM", "HIGH", "CRITICAL"],
        default=None,
        help="Severity threshold for --fail-on-issues. Issues at or above "
             "this level cause a non-zero exit code.",
    )
    parser.add_argument(
        "--fail-on-issues",
        action="store_true",
        help="Exit with code 1 if issues are found at or above --threshold "
             "(default threshold: HIGH).",
    )
    parser.add_argument(
        "--show-skipped",
        action="store_true",
        help="Include skipped files in the output.",
    )
    parser.add_argument(
        "--settings-file",
        default=None,
        help="Path to a TOML settings file for ModelScan configuration.",
    )
    parser.add_argument(
        "-v", "--verbose",
        action="store_true",
        help="Enable debug-level logging.",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()

    if args.verbose:
        logging.getLogger().setLevel(logging.DEBUG)

    # Validate input path
    scan_path = Path(args.path)
    if not scan_path.exists():
        logger.error("Path does not exist: %s", args.path)
        sys.exit(1)

    # Build settings
    if args.settings_file:
        builder = SettingsBuilder.from_toml_file(args.settings_file)
    else:
        builder = SettingsBuilder()

    if args.format == "json":
        builder.set_reporting_format(
            "json",
            output_file=args.output,
            show_skipped=args.show_skipped,
        )
    else:
        builder.set_reporting_format(
            "console",
            show_skipped=args.show_skipped,
        )

    settings = builder.build()

    # Initialize and scan
    logger.info("Initializing ModelScanner...")
    scanner = ModelScanner(settings=settings)

    logger.info("Scanning: %s", args.path)
    results = scanner.scan(args.path)

    # Output results
    if args.format == "json" and args.output:
        filepath = save_json_report(
            results, args.output, include_skipped=args.show_skipped
        )
        print(f"Report saved to: {filepath}")
    else:
        print(format_console_summary(results))

    # Summary
    print(f"\n{scanner.issue_summary()}")

    # Pipeline gate
    if args.fail_on_issues:
        threshold = args.threshold or "HIGH"
        if scanner.has_issues_at_or_above(threshold):
            logger.warning(
                "Issues found at or above %s severity. Exiting with code 1.",
                threshold,
            )
            sys.exit(1)
        else:
            logger.info("No issues at or above %s severity.", threshold)

    logger.info("Scan complete.")


if __name__ == "__main__":
    main()
