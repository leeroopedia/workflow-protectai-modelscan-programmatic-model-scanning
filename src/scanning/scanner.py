"""
Core scanner wrapper around the ModelScan programmatic API.

Provides a high-level interface for initializing ModelScan, executing scans
on model files or directories, and accessing structured results.

Usage:
    from src.scanning import ModelScanner

    scanner = ModelScanner()
    results = scanner.scan("path/to/model.pkl")
    print(scanner.issue_summary())
"""

import logging
from pathlib import Path
from typing import Any, Dict, List, Optional, Union

from modelscan.modelscan import ModelScan
from modelscan.settings import DEFAULT_SETTINGS

logger = logging.getLogger(__name__)


class ModelScanner:
    """High-level wrapper for programmatic model scanning with ModelScan.

    Encapsulates the ModelScan initialization, scan execution, and result
    access patterns into a single reusable class. Supports custom settings,
    multiple scans on the same instance, and structured result inspection.

    Args:
        settings: Optional custom settings dictionary. If not provided,
            uses ModelScan's DEFAULT_SETTINGS which enables all built-in
            scanners (Pickle, PyTorch, NumPy, Keras, TensorFlow, H5).

    Example:
        >>> scanner = ModelScanner()
        >>> results = scanner.scan("/path/to/model.pkl")
        >>> print(results["summary"]["total_issues"])
        >>> for issue in scanner.get_issues():
        ...     print(issue)
    """

    def __init__(self, settings: Optional[Dict[str, Any]] = None) -> None:
        self._settings = settings if settings is not None else DEFAULT_SETTINGS
        logger.info("Initializing ModelScanner with %s settings",
                     "custom" if settings is not None else "default")
        self._scanner = ModelScan(settings=self._settings)
        self._last_results: Optional[Dict[str, Any]] = None

        if self._scanner.errors:
            for error in self._scanner.errors:
                logger.warning("Initialization error: %s", error)

    def scan(self, path: Union[str, Path]) -> Dict[str, Any]:
        """Scan a model file or directory for security issues.

        Resets internal state and scans the provided path. For directories,
        all files are scanned recursively. Zip archives (including .npz) are
        automatically extracted and their contents scanned.

        Args:
            path: Path to a model file or directory to scan.

        Returns:
            Dictionary with keys:
                - summary: Severity counts, scanned/skipped files, metadata
                - issues: List of issue detail dictionaries
                - errors: List of error dictionaries
        """
        path_str = str(path)
        logger.info("Starting scan on: %s", path_str)

        self._last_results = self._scanner.scan(path_str)

        total_issues = self._last_results["summary"]["total_issues"]
        total_scanned = self._last_results["summary"]["scanned"]["total_scanned"]
        logger.info("Scan complete: %d issues found across %d scanned files",
                     total_issues, total_scanned)

        return self._last_results

    def get_issues(self) -> List[Dict[str, str]]:
        """Return the list of issues from the last scan as dictionaries.

        Each dictionary contains: description, operator, module, source,
        scanner, and severity.

        Returns:
            List of issue dictionaries, or empty list if no scan has run.
        """
        if self._last_results is None:
            return []
        return self._last_results.get("issues", [])

    def get_issues_by_severity(self) -> Dict[str, List[Dict[str, str]]]:
        """Group issues from the last scan by severity level.

        Returns:
            Dictionary mapping severity names (CRITICAL, HIGH, MEDIUM, LOW)
            to lists of issue dictionaries.
        """
        grouped: Dict[str, List[Dict[str, str]]] = {
            "CRITICAL": [],
            "HIGH": [],
            "MEDIUM": [],
            "LOW": [],
        }
        for issue in self.get_issues():
            severity = issue.get("severity", "LOW")
            if severity in grouped:
                grouped[severity].append(issue)
        return grouped

    def issue_summary(self) -> str:
        """Return a human-readable summary of issues from the last scan.

        Returns:
            Formatted string with issue counts by severity.
        """
        if self._last_results is None:
            return "No scan has been performed yet."

        summary = self._last_results["summary"]
        total = summary["total_issues"]
        by_severity = summary["total_issues_by_severity"]

        lines = [f"Total issues: {total}"]
        for sev in ["CRITICAL", "HIGH", "MEDIUM", "LOW"]:
            count = by_severity.get(sev, 0)
            lines.append(f"  {sev}: {count}")
        return "\n".join(lines)

    def has_critical_issues(self) -> bool:
        """Check whether the last scan found any CRITICAL-severity issues.

        Useful for pipeline gates that should block on critical findings.

        Returns:
            True if CRITICAL issues were found, False otherwise.
        """
        if self._last_results is None:
            return False
        return (
            self._last_results["summary"]["total_issues_by_severity"].get("CRITICAL", 0) > 0
        )

    def has_issues_at_or_above(self, threshold: str = "HIGH") -> bool:
        """Check whether issues exist at or above a severity threshold.

        Args:
            threshold: Minimum severity to check. One of CRITICAL, HIGH,
                MEDIUM, or LOW.

        Returns:
            True if issues at or above the threshold were found.
        """
        severity_order = ["LOW", "MEDIUM", "HIGH", "CRITICAL"]
        if threshold not in severity_order:
            raise ValueError(
                f"Invalid threshold '{threshold}'. "
                f"Must be one of: {', '.join(severity_order)}"
            )

        threshold_idx = severity_order.index(threshold)
        if self._last_results is None:
            return False

        by_severity = self._last_results["summary"]["total_issues_by_severity"]
        for sev in severity_order[threshold_idx:]:
            if by_severity.get(sev, 0) > 0:
                return True
        return False

    def get_errors(self) -> List[Dict[str, Any]]:
        """Return errors from the last scan.

        Returns:
            List of error dictionaries.
        """
        if self._last_results is None:
            return []
        return self._last_results.get("errors", [])

    def get_skipped(self) -> List[Dict[str, Any]]:
        """Return skipped files from the last scan.

        Returns:
            List of skipped file dictionaries with category, description,
            and source.
        """
        if self._last_results is None:
            return []
        return (
            self._last_results
            .get("summary", {})
            .get("skipped", {})
            .get("skipped_files", [])
        )

    @property
    def last_results(self) -> Optional[Dict[str, Any]]:
        """The full results dictionary from the most recent scan."""
        return self._last_results
