"""
Result formatting utilities for scan output.

Provides functions to format scan results for console display, JSON export,
and file persistence. These complement ModelScan's built-in reporting by
offering standalone formatting that works with the raw results dictionary.

Usage:
    from src.reporting import format_console_summary, save_json_report

    results = scanner.scan("model.pkl")
    print(format_console_summary(results))
    save_json_report(results, "output/report.json")
"""

import json
import logging
from pathlib import Path
from typing import Any, Dict, List

logger = logging.getLogger(__name__)


def format_console_summary(results: Dict[str, Any]) -> str:
    """Format scan results as a human-readable console summary.

    Args:
        results: The results dictionary returned by ModelScanner.scan().

    Returns:
        Multi-line string with formatted summary, issues, and errors.
    """
    lines: List[str] = []
    summary = results.get("summary", {})

    lines.append("=" * 60)
    lines.append("  ModelScan Results")
    lines.append("=" * 60)

    # Issue counts
    total = summary.get("total_issues", 0)
    lines.append(f"\nTotal issues found: {total}")

    by_severity = summary.get("total_issues_by_severity", {})
    for sev in ["CRITICAL", "HIGH", "MEDIUM", "LOW"]:
        count = by_severity.get(sev, 0)
        marker = "!!" if count > 0 and sev in ("CRITICAL", "HIGH") else "  "
        lines.append(f"  {marker} {sev}: {count}")

    # Scanned files
    scanned = summary.get("scanned", {})
    lines.append(f"\nFiles scanned: {scanned.get('total_scanned', 0)}")

    # Skipped files
    skipped = summary.get("skipped", {})
    lines.append(f"Files skipped: {skipped.get('total_skipped', 0)}")

    # Issue details
    issues = results.get("issues", [])
    if issues:
        lines.append("\n" + "-" * 60)
        lines.append("  Issue Details")
        lines.append("-" * 60)
        for i, issue in enumerate(issues, 1):
            lines.append(f"\n  [{i}] {issue.get('severity', 'UNKNOWN')} - "
                         f"{issue.get('description', 'N/A')}")
            lines.append(f"      Source:   {issue.get('source', 'N/A')}")
            lines.append(f"      Scanner:  {issue.get('scanner', 'N/A')}")

    # Errors
    errors = results.get("errors", [])
    if errors:
        lines.append("\n" + "-" * 60)
        lines.append("  Errors")
        lines.append("-" * 60)
        for error in errors:
            lines.append(f"  - {error}")

    lines.append("\n" + "=" * 60)
    return "\n".join(lines)


def format_json_results(
    results: Dict[str, Any],
    indent: int = 2,
    include_skipped: bool = True,
) -> str:
    """Serialize scan results to a formatted JSON string.

    Args:
        results: The results dictionary returned by ModelScanner.scan().
        indent: JSON indentation level.
        include_skipped: Whether to include skipped file information.

    Returns:
        JSON string of the results.
    """
    output = dict(results)
    if not include_skipped and "summary" in output:
        output["summary"] = {
            k: v for k, v in output["summary"].items() if k != "skipped"
        }
    return json.dumps(output, indent=indent, default=str)


def save_json_report(
    results: Dict[str, Any],
    output_path: str,
    include_skipped: bool = True,
) -> str:
    """Save scan results as a JSON file.

    Args:
        results: The results dictionary returned by ModelScanner.scan().
        output_path: File path to write the JSON report.
        include_skipped: Whether to include skipped file information.

    Returns:
        The absolute path of the written file.
    """
    path = Path(output_path)
    path.parent.mkdir(parents=True, exist_ok=True)

    json_str = format_json_results(
        results, include_skipped=include_skipped
    )
    path.write_text(json_str)
    logger.info("JSON report saved to: %s", path.absolute())
    return str(path.absolute())
