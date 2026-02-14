#!/usr/bin/env python3
"""
Batch scan multiple model files and produce an aggregated report.

Scans each model file or directory provided as an argument and outputs a
combined summary. Useful for CI/CD pipelines that need to validate multiple
model artifacts in one pass.

Usage:
    python scripts/batch_scan.py model1.pkl model2.pt models_dir/
    python scripts/batch_scan.py *.pkl --output batch_results.json
    python scripts/batch_scan.py --help
"""

import argparse
import json
import logging
import sys
from pathlib import Path
from typing import Any, Dict, List

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.scanning import ModelScanner
from src.reporting import format_console_summary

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
        "paths",
        nargs="+",
        help="Paths to model files or directories to scan.",
    )
    parser.add_argument(
        "--output", "-o",
        default=None,
        help="File path to save aggregated JSON results.",
    )
    parser.add_argument(
        "--fail-on-issues",
        action="store_true",
        help="Exit with code 1 if any scan finds CRITICAL or HIGH issues.",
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

    scanner = ModelScanner()
    all_results: List[Dict[str, Any]] = []
    total_issues = 0
    has_high_or_critical = False

    for path_str in args.paths:
        path = Path(path_str)
        if not path.exists():
            logger.warning("Skipping non-existent path: %s", path_str)
            continue

        logger.info("Scanning: %s", path_str)
        results = scanner.scan(path_str)
        results["_input"] = path_str
        all_results.append(results)

        n_issues = results["summary"]["total_issues"]
        total_issues += n_issues
        logger.info("  -> %d issues found", n_issues)

        if scanner.has_issues_at_or_above("HIGH"):
            has_high_or_critical = True

    # Print per-model summaries
    print("\n" + "=" * 60)
    print("  Batch Scan Summary")
    print("=" * 60)
    print(f"\nModels scanned: {len(all_results)}")
    print(f"Total issues:   {total_issues}\n")

    for result in all_results:
        input_path = result.pop("_input", "unknown")
        n = result["summary"]["total_issues"]
        status = "CLEAN" if n == 0 else f"{n} ISSUES"
        print(f"  [{status:>12}]  {input_path}")

    # Save aggregated JSON
    if args.output:
        output_path = Path(args.output)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        with open(output_path, "w") as f:
            json.dump(all_results, f, indent=2, default=str)
        print(f"\nAggregated results saved to: {output_path.absolute()}")

    # Pipeline gate
    if args.fail_on_issues and has_high_or_critical:
        logger.warning("HIGH or CRITICAL issues detected. Exiting with code 1.")
        sys.exit(1)

    logger.info("Batch scan complete.")


if __name__ == "__main__":
    main()
