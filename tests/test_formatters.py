"""Tests for formatters."""

import json
from pathlib import Path

from radar_cnpj.formatters import format_findings, format_metrics
from radar_cnpj.models import Finding, OutputFormat, Severity


class TestFormatters:
    """Test output formatters."""

    def _sample_findings(self) -> list[Finding]:
        return [
            Finding(
                file=Path("test.py"),
                line=10,
                column=5,
                severity=Severity.ERROR,
                message="CNPJ annotated as int",
                rule_id="PY-CNPJ-INT-ANNOTATION",
                suggestion="Change to str",
                suppressed=False,
            ),
            Finding(
                file=Path("schema.sql"),
                line=3,
                column=10,
                severity=Severity.ERROR,
                message="Column cnpj is BIGINT",
                rule_id="SQL-CNPJ-BIGINT",
                suggestion="Use VARCHAR(18)",
                suppressed=False,
            ),
            Finding(
                file=Path("data.csv"),
                line=0,
                column=1,
                severity=Severity.WARNING,
                message="Column cnpj has leading zeros",
                rule_id="CSV-CNPJ-LEADING-ZEROS",
                suggestion="Use dtype=str",
                suppressed=True,  # This one is suppressed
            ),
        ]

    def test_format_rich(self) -> None:
        findings = self._sample_findings()
        output = format_findings(findings, OutputFormat.RICH)
        assert "test.py" in output
        assert "schema.sql" in output
        # Suppressed finding should not appear in rich output
        assert "data.csv" not in output

    def test_format_json(self) -> None:
        findings = self._sample_findings()
        output = format_findings(findings, OutputFormat.JSON)
        data = json.loads(output)
        assert len(data) == 3
        assert data[0]["file"] == "test.py"
        assert data[0]["rule_id"] == "PY-CNPJ-INT-ANNOTATION"
        assert data[2]["suppressed"] is True

    def test_format_markdown(self) -> None:
        findings = self._sample_findings()
        output = format_findings(findings, OutputFormat.MARKDOWN)
        assert "## test.py" in output
        assert "## schema.sql" in output
        # Suppressed finding should not appear
        assert "data.csv" not in output
        assert "PY-CNPJ-INT-ANNOTATION" in output

    def test_format_sarif(self) -> None:
        findings = self._sample_findings()
        output = format_findings(findings, OutputFormat.SARIF)
        data = json.loads(output)
        assert data["version"] == "2.1.0"
        assert len(data["runs"][0]["results"]) == 2  # Suppressed excluded
        assert data["runs"][0]["tool"]["driver"]["name"] == "radar-cnpj-alfa"

    def test_format_metrics_rich(self) -> None:
        metrics = {
            "precision": 0.92,
            "recall": 0.88,
            "f1": 0.90,
            "tp": 46,
            "fp": 4,
            "fn": 6,
            "total_findings": 50,
            "ground_truth_count": 52,
        }
        output = format_metrics(metrics, OutputFormat.RICH)
        assert "92.00%" in output
        assert "88.00%" in output
        assert "90.00%" in output

    def test_format_metrics_json(self) -> None:
        metrics = {"precision": 0.92, "recall": 0.88, "f1": 0.90}
        output = format_metrics(metrics, OutputFormat.JSON)
        data = json.loads(output)
        assert data["precision"] == 0.92

    def test_format_metrics_markdown(self) -> None:
        metrics = {"precision": 0.92, "recall": 0.88, "f1": 0.90}
        output = format_metrics(metrics, OutputFormat.MARKDOWN)
        assert "| Precision | 92.00% |" in output


if __name__ == "__main__":
    import pytest
    pytest.main([__file__, "-v"])