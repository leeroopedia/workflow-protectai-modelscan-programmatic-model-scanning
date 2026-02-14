"""
Settings builder for customizing ModelScan configuration.

Provides a fluent API to build custom settings dictionaries for ModelScan,
including scanner toggles, severity thresholds, and reporting options.

Usage:
    from src.config import SettingsBuilder

    settings = (
        SettingsBuilder()
        .disable_scanner("modelscan.scanners.H5LambdaDetectScan")
        .set_reporting_format("json")
        .build()
    )
"""

import copy
import logging
from pathlib import Path
from typing import Any, Dict, List, Optional

import tomlkit
from modelscan.settings import DEFAULT_SETTINGS

logger = logging.getLogger(__name__)


class SettingsBuilder:
    """Fluent builder for constructing ModelScan settings dictionaries.

    Always starts from a deep copy of DEFAULT_SETTINGS to avoid mutating
    the library defaults.

    Example:
        >>> settings = (
        ...     SettingsBuilder()
        ...     .disable_scanner("modelscan.scanners.H5LambdaDetectScan")
        ...     .set_reporting_format("json", output_file="results.json")
        ...     .build()
        ... )
    """

    def __init__(self) -> None:
        self._settings: Dict[str, Any] = copy.deepcopy(DEFAULT_SETTINGS)

    def disable_scanner(self, scanner_path: str) -> "SettingsBuilder":
        """Disable a specific scanner by its dotted module path.

        Args:
            scanner_path: Fully-qualified scanner class path, e.g.
                'modelscan.scanners.H5LambdaDetectScan'.

        Returns:
            self, for chaining.
        """
        if scanner_path in self._settings["scanners"]:
            self._settings["scanners"][scanner_path]["enabled"] = False
            logger.info("Disabled scanner: %s", scanner_path)
        else:
            logger.warning("Scanner not found in settings: %s", scanner_path)
        return self

    def enable_scanner(self, scanner_path: str) -> "SettingsBuilder":
        """Enable a specific scanner by its dotted module path.

        Args:
            scanner_path: Fully-qualified scanner class path.

        Returns:
            self, for chaining.
        """
        if scanner_path in self._settings["scanners"]:
            self._settings["scanners"][scanner_path]["enabled"] = True
            logger.info("Enabled scanner: %s", scanner_path)
        else:
            logger.warning("Scanner not found in settings: %s", scanner_path)
        return self

    def enable_only_scanners(self, scanner_paths: List[str]) -> "SettingsBuilder":
        """Enable only the specified scanners, disabling all others.

        Args:
            scanner_paths: List of scanner class paths to keep enabled.

        Returns:
            self, for chaining.
        """
        for path in self._settings["scanners"]:
            self._settings["scanners"][path]["enabled"] = path in scanner_paths
        return self

    def set_reporting_format(
        self,
        format_name: str,
        output_file: Optional[str] = None,
        show_skipped: bool = False,
    ) -> "SettingsBuilder":
        """Configure the reporting module.

        Args:
            format_name: One of 'console' or 'json'.
            output_file: For JSON format, optional path to write output.
            show_skipped: Whether to include skipped files in the report.

        Returns:
            self, for chaining.
        """
        module_map = {
            "console": "modelscan.reports.ConsoleReport",
            "json": "modelscan.reports.JSONReport",
        }
        if format_name not in module_map:
            raise ValueError(
                f"Unsupported format '{format_name}'. Use 'console' or 'json'."
            )

        self._settings["reporting"]["module"] = module_map[format_name]
        self._settings["reporting"]["settings"] = {
            "show_skipped": show_skipped,
        }
        if output_file is not None:
            self._settings["reporting"]["settings"]["output_file"] = output_file

        logger.info("Set reporting format to: %s", format_name)
        return self

    def add_unsafe_global(
        self,
        severity: str,
        module: str,
        operators: Any,
    ) -> "SettingsBuilder":
        """Add an unsafe global entry to the detection list.

        Args:
            severity: One of CRITICAL, HIGH, MEDIUM, LOW.
            module: Python module name (e.g. 'os', 'subprocess').
            operators: Either '*' for all operators or a list of operator
                names.

        Returns:
            self, for chaining.
        """
        valid_severities = ["CRITICAL", "HIGH", "MEDIUM", "LOW"]
        if severity not in valid_severities:
            raise ValueError(
                f"Invalid severity '{severity}'. "
                f"Must be one of: {', '.join(valid_severities)}"
            )
        self._settings["unsafe_globals"][severity][module] = operators
        logger.info("Added unsafe global: %s.%s at %s severity",
                     module, operators, severity)
        return self

    @staticmethod
    def from_toml_file(toml_path: str) -> "SettingsBuilder":
        """Create a SettingsBuilder initialized from a TOML settings file.

        Args:
            toml_path: Path to a ModelScan TOML settings file.

        Returns:
            SettingsBuilder with settings loaded from the file.
        """
        path = Path(toml_path)
        if not path.exists():
            raise FileNotFoundError(f"Settings file not found: {toml_path}")

        with open(path, "r") as f:
            parsed = tomlkit.parse(f.read()).unwrap()

        builder = SettingsBuilder()
        builder._settings.update(parsed)
        logger.info("Loaded settings from TOML file: %s", toml_path)
        return builder

    def build(self) -> Dict[str, Any]:
        """Build and return the final settings dictionary.

        Returns:
            A settings dictionary suitable for passing to ModelScan().
        """
        return copy.deepcopy(self._settings)
