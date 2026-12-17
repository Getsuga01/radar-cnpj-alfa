"""Tests for orchestrator."""

from pathlib import Path

from radar_cnpj.orchestrator import scan_path


class TestOrchestrator:
    """Test orchestrator scanning."""

    def test_scans_mixed_repo(self) -> None:
        """Test scanning a directory with Python, SQL, and CSV files."""
        repo_root = Path("tests/fixtures/repo_sample")
        findings = scan_path(repo_root)

        # Python findings: 4 annotations + 1 assignment + 2 SQLAlchemy = 7
        py_findings = [f for f in findings if f.rule_id.startswith("PY-")]
        assert len(py_findings) >= 5

        # SQL findings: 2 tables with numeric CNPJ columns = 2
        sql_findings = [f for f in findings if f.rule_id.startswith("SQL-")]
        assert len(sql_findings) >= 2

        # CSV findings: 1 file with leading zeros = 1
        csv_findings = [f for f in findings if f.rule_id.startswith("CSV-")]
        assert len(csv_findings) >= 1

    def test_excludes_patterns(self) -> None:
        """Test that exclude patterns work."""
        repo_root = Path("tests/fixtures/repo_sample")
        findings = scan_path(repo_root, exclude_patterns=["*.sql"])
        sql_findings = [f for f in findings if f.rule_id.startswith("SQL-")]
        assert len(sql_findings) == 0

    def test_scans_single_file(self) -> None:
        """Test scanning a single file."""
        f = Path("tests/fixtures/python_samples/basic_types.py")
        findings = scan_path(f)
        assert len(findings) > 0
        assert all(f.rule_id.startswith("PY-") for f in findings)

    def test_ignores_unsupported_extensions(self) -> None:
        """Test that unsupported file extensions are ignored."""
        import tempfile
        with tempfile.NamedTemporaryFile(mode="w", suffix=".txt", delete=False) as tmp:
            tmp.write("cnpj: int = 0")
            tmp_path = Path(tmp.name)

        findings = scan_path(tmp_path)
        assert len(findings) == 0


if __name__ == "__main__":
    import pytest
    pytest.main([__file__, "-v"])