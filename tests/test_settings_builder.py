"""
Tests for the SettingsBuilder configuration utility.
"""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.config.settings_builder import SettingsBuilder


class TestSettingsBuilder:
    """Tests for SettingsBuilder methods."""

    def test_build_returns_default_settings(self) -> None:
        settings = SettingsBuilder().build()
        assert "scanners" in settings
        assert "middlewares" in settings
        assert "unsafe_globals" in settings
        assert "reporting" in settings

    def test_disable_scanner(self) -> None:
        settings = (
            SettingsBuilder()
            .disable_scanner("modelscan.scanners.H5LambdaDetectScan")
            .build()
        )
        assert settings["scanners"]["modelscan.scanners.H5LambdaDetectScan"]["enabled"] is False

    def test_enable_only_scanners(self) -> None:
        target = "modelscan.scanners.PickleUnsafeOpScan"
        settings = (
            SettingsBuilder()
            .enable_only_scanners([target])
            .build()
        )
        for path, cfg in settings["scanners"].items():
            if path == target:
                assert cfg["enabled"] is True
            else:
                assert cfg["enabled"] is False

    def test_set_reporting_format_json(self) -> None:
        settings = (
            SettingsBuilder()
            .set_reporting_format("json", output_file="out.json")
            .build()
        )
        assert settings["reporting"]["module"] == "modelscan.reports.JSONReport"
        assert settings["reporting"]["settings"]["output_file"] == "out.json"

    def test_set_reporting_format_invalid(self) -> None:
        with pytest.raises(ValueError, match="Unsupported format"):
            SettingsBuilder().set_reporting_format("xml")

    def test_add_unsafe_global(self) -> None:
        settings = (
            SettingsBuilder()
            .add_unsafe_global("CRITICAL", "evil_module", "*")
            .build()
        )
        assert settings["unsafe_globals"]["CRITICAL"]["evil_module"] == "*"

    def test_add_unsafe_global_invalid_severity(self) -> None:
        with pytest.raises(ValueError, match="Invalid severity"):
            SettingsBuilder().add_unsafe_global("EXTREME", "mod", "*")

    def test_build_does_not_mutate_defaults(self) -> None:
        builder = SettingsBuilder()
        builder.disable_scanner("modelscan.scanners.H5LambdaDetectScan")
        builder.build()

        # A fresh builder should still have it enabled
        fresh = SettingsBuilder().build()
        assert fresh["scanners"]["modelscan.scanners.H5LambdaDetectScan"]["enabled"] is True

    def test_from_toml_file_not_found(self) -> None:
        with pytest.raises(FileNotFoundError):
            SettingsBuilder.from_toml_file("/nonexistent/settings.toml")
