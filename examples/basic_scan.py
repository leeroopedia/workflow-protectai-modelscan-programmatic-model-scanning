#!/usr/bin/env python3
"""
Basic example: scan a single model file and print results.

This example demonstrates the simplest usage of the ModelScan
programmatic API through the ModelScanner wrapper.

Usage:
    python examples/basic_scan.py <path_to_model_file>
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.scanning import ModelScanner
from src.reporting import format_console_summary


def main() -> None:
    if len(sys.argv) < 2:
        print("Usage: python examples/basic_scan.py <path_to_model_file>")
        print("\nExample:")
        print("  python examples/basic_scan.py /path/to/model.pkl")
        sys.exit(1)

    model_path = sys.argv[1]

    # Step 1: Initialize scanner with default settings
    scanner = ModelScanner()

    # Step 2: Execute scan
    results = scanner.scan(model_path)

    # Step 3: Display results
    print(format_console_summary(results))

    # Step 4: Inspect issues programmatically
    issues = scanner.get_issues()
    if issues:
        print(f"\nFound {len(issues)} issue(s):")
        for issue in issues:
            print(f"  - [{issue['severity']}] {issue['description']}")
            print(f"    Source: {issue['source']}")
    else:
        print("\nNo security issues detected.")


if __name__ == "__main__":
    main()
