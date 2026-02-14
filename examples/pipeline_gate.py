#!/usr/bin/env python3
"""
Example: use ModelScan as a pipeline gate in CI/CD.

Demonstrates how to use the scanner programmatically to enforce
security policies by failing the pipeline when issues exceed a
severity threshold.

Usage:
    python examples/pipeline_gate.py <path_to_model_file> [--threshold HIGH]
"""

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.scanning import ModelScanner
from src.reporting import save_json_report


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path", help="Path to model file to scan.")
    parser.add_argument(
        "--threshold",
        choices=["LOW", "MEDIUM", "HIGH", "CRITICAL"],
        default="HIGH",
        help="Minimum severity to trigger failure (default: HIGH).",
    )
    parser.add_argument(
        "--output", "-o",
        default=None,
        help="Optional path to save JSON report.",
    )
    args = parser.parse_args()

    scanner = ModelScanner()
    results = scanner.scan(args.path)

    # Save report if requested
    if args.output:
        save_json_report(results, args.output)
        print(f"Report saved to: {args.output}")

    # Print summary
    print(scanner.issue_summary())

    # Gate decision
    if scanner.has_issues_at_or_above(args.threshold):
        print(
            f"\nFAILED: Issues found at or above {args.threshold} severity."
        )
        print("The model does not pass the security gate.")
        sys.exit(1)
    else:
        print(f"\nPASSED: No issues at or above {args.threshold} severity.")
        sys.exit(0)


if __name__ == "__main__":
    main()
