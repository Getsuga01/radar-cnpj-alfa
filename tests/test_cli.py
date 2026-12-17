"""Tests for CLI entry point."""

import pytest
from click.testing import CliRunner

from radar_cnpj.cli import main


class TestCLI:
    """Test CLI commands."""

    def test_cli_help(self) -> None:
        """Test that --help exits with code 0."""
        runner = CliRunner()
        result = runner.invoke(main, ["--help"])
        assert result.exit_code == 0
        assert "Radar CNPJ Alfa" in result.output
        assert "scan" in result.output
        assert "validate" in result.output
        assert "evaluate" in result.output

    def test_cli_version(self) -> None:
        """Test that --version works."""
        runner = CliRunner()
        result = runner.invoke(main, ["--version"])
        assert result.exit_code == 0
        assert "radar-cnpj" in result.output

    def test_scan_help(self) -> None:
        """Test scan command help."""
        runner = CliRunner()
        result = runner.invoke(main, ["scan", "--help"])
        assert result.exit_code == 0
        assert "--format" in result.output
        assert "--output" in result.output
        assert "--exclude" in result.output

    def test_validate_help(self) -> None:
        """Test validate command help."""
        runner = CliRunner()
        result = runner.invoke(main, ["validate", "--help"])
        assert result.exit_code == 0
        assert "CNPJ" in result.output

    def test_evaluate_help(self) -> None:
        """Test evaluate command help."""
        runner = CliRunner()
        result = runner.invoke(main, ["evaluate", "--help"])
        assert result.exit_code == 0
        assert "GROUND_TRUTH" in result.output
        assert "SCAN_ROOT" in result.output

    def test_validate_invalid_cnpj_exits_nonzero(self, tmp_path) -> None:
        """Test that invalid CNPJ returns exit code 1."""
        runner = CliRunner()
        result = runner.invoke(main, ["validate", "123"])
        assert result.exit_code == 1
        assert "Invalid CNPJ" in result.output

    def test_scan_nonexistent_path_exits_nonzero(self) -> None:
        """Test that scanning nonexistent path fails."""
        runner = CliRunner()
        result = runner.invoke(main, ["scan", "/nonexistent/path"])
        assert result.exit_code != 0


if __name__ == "__main__":
    pytest.main([__file__, "-v"])