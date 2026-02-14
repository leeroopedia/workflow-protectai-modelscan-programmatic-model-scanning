#!/usr/bin/env python3
"""
Example: scan with custom settings using the SettingsBuilder.

Demonstrates how to customize which scanners are enabled, configure
reporting format, and add custom unsafe globals.

Usage:
    python examples/custom_settings.py <path_to_model_file>
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.scanning import ModelScanner
from src.config import SettingsBuilder
from src.reporting import format_console_summary


def main() -> None:
    if len(sys.argv) < 2:
        print("Usage: python examples/custom_settings.py <path_to_model_file>")
        sys.exit(1)

    model_path = sys.argv[1]

    # Build custom settings: only enable Pickle and PyTorch scanners
    settings = (
        SettingsBuilder()
        .enable_only_scanners([
            "modelscan.scanners.PickleUnsafeOpScan",
            "modelscan.scanners.PyTorchUnsafeOpScan",
        ])
        .add_unsafe_global("HIGH", "custom_module", ["dangerous_function"])
        .set_reporting_format("console", show_skipped=True)
        .build()
    )

    # Initialize with custom settings
    scanner = ModelScanner(settings=settings)

    # Execute scan
    results = scanner.scan(model_path)

    # Display
    print(format_console_summary(results))
    print(f"\n{scanner.issue_summary()}")


if __name__ == "__main__":
    main()
