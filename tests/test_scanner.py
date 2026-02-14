"""
Tests for the ModelScanner wrapper class.

These tests verify that the scanner wrapper correctly initializes,
handles edge cases, and provides the expected result-access API.
"""

import sys
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.scanning.scanner import ModelScanner


class TestModelScannerInit:
    """Tests for scanner initialization."""

    @patch("src.scanning.scanner.ModelScan")
    def test_default_init(self, mock_modelscan_cls: MagicMock) -> None:
        mock_instance = MagicMock()
        mock_instance.errors = []
        mock_modelscan_cls.return_value = mock_instance

        scanner = ModelScanner()
        mock_modelscan_cls.assert_called_once()
        assert scanner._last_results is None

    @patch("src.scanning.scanner.ModelScan")
    def test_custom_settings(self, mock_modelscan_cls: MagicMock) -> None:
        mock_instance = MagicMock()
        mock_instance.errors = []
        mock_modelscan_cls.return_value = mock_instance

        custom = {"scanners": {}, "middlewares": {}, "unsafe_globals": {},
                  "reporting": {"module": "test", "settings": {}}}
        scanner = ModelScanner(settings=custom)
        mock_modelscan_cls.assert_called_once_with(settings=custom)


class TestModelScannerResults:
    """Tests for result access methods."""

    @patch("src.scanning.scanner.ModelScan")
    def test_get_issues_before_scan(self, mock_modelscan_cls: MagicMock) -> None:
        mock_instance = MagicMock()
        mock_instance.errors = []
        mock_modelscan_cls.return_value = mock_instance

        scanner = ModelScanner()
        assert scanner.get_issues() == []

    @patch("src.scanning.scanner.ModelScan")
    def test_has_critical_issues_false(self, mock_modelscan_cls: MagicMock) -> None:
        mock_instance = MagicMock()
        mock_instance.errors = []
        mock_modelscan_cls.return_value = mock_instance

        scanner = ModelScanner()
        assert scanner.has_critical_issues() is False

    @patch("src.scanning.scanner.ModelScan")
    def test_issue_summary_before_scan(self, mock_modelscan_cls: MagicMock) -> None:
        mock_instance = MagicMock()
        mock_instance.errors = []
        mock_modelscan_cls.return_value = mock_instance

        scanner = ModelScanner()
        assert "No scan has been performed" in scanner.issue_summary()


class TestIssueSeverityThreshold:
    """Tests for severity threshold checking."""

    @patch("src.scanning.scanner.ModelScan")
    def test_has_issues_at_or_above_invalid_threshold(
        self, mock_modelscan_cls: MagicMock
    ) -> None:
        mock_instance = MagicMock()
        mock_instance.errors = []
        mock_modelscan_cls.return_value = mock_instance

        scanner = ModelScanner()
        with pytest.raises(ValueError, match="Invalid threshold"):
            scanner.has_issues_at_or_above("INVALID")

    @patch("src.scanning.scanner.ModelScan")
    def test_has_issues_at_or_above_no_scan(
        self, mock_modelscan_cls: MagicMock
    ) -> None:
        mock_instance = MagicMock()
        mock_instance.errors = []
        mock_modelscan_cls.return_value = mock_instance

        scanner = ModelScanner()
        assert scanner.has_issues_at_or_above("HIGH") is False
