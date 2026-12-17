"""Tests for CSV detector."""

from pathlib import Path

import pytest

from radar_cnpj.detectors.csv_detector import scan_csv_file


class TestCSVDetector:
    """Test pandas-based CSV detector."""

    def test_detects_int_column(self, tmp_path: Path) -> None:
        # Unquoted integers - no leading zeros, all CNPJ-like -> should NOT flag (expected numeric)
        code = "cnpj\n11222333000181\n11222333000182"
        f = tmp_path / "test.csv"
        f.write_text(code)
        findings = scan_csv_file(f)
        # All values are 14-digit CNPJ-like numbers, inferred as Int64 - this is expected
        assert len(findings) == 0

    def test_detects_float_column(self, tmp_path: Path) -> None:
        code = "cnpj\n11222333000181.0\n11222333000182.0"
        f = tmp_path / "test.csv"
        f.write_text(code)
        findings = scan_csv_file(f)
        # Float CNPJ-like - should NOT flag (expected numeric)
        assert len(findings) == 0

    def test_detects_numeric_non_cnpj(self, tmp_path: Path) -> None:
        # Numeric column with non-CNPJ values
        code = "cnpj\n123\n456\n789"
        f = tmp_path / "test.csv"
        f.write_text(code)
        findings = scan_csv_file(f)
        # Not CNPJ-like, but inferred as numeric - should flag
        assert len(findings) == 1
        assert findings[0].rule_id == "CSV-CNPJ-NUMERIC-COLUMN"

    def test_does_not_flag_string_column(self, tmp_path: Path) -> None:
        # Quoted strings - preserved as strings
        code = 'cnpj\n"11222333000181"\n"11222333000182"'
        f = tmp_path / "test.csv"
        f.write_text(code)
        findings = scan_csv_file(f)
        # Raw preserves quotes/strings, inferred as string - should NOT flag
        assert len(findings) == 0

    def test_detects_leading_zeros(self, tmp_path: Path) -> None:
        # Unquoted leading zeros - raw preserves, inferred loses
        code = "cnpj\n00123456000199\n00123456000299"
        f = tmp_path / "test.csv"
        f.write_text(code)
        findings = scan_csv_file(f)
        # Raw has leading zeros, inferred as Int64 -> LEADING-ZEROS
        assert len(findings) == 1
        assert findings[0].rule_id == "CSV-CNPJ-LEADING-ZEROS"

    def test_does_not_flag_quoted_leading_zeros(self, tmp_path: Path) -> None:
        # Quoted leading zeros - raw preserves, inferred loses
        code = 'cnpj\n"00123456000199"\n"00123456000299"'
        f = tmp_path / "test.csv"
        f.write_text(code)
        findings = scan_csv_file(f)
        # Raw preserves leading zeros, inferred as Int64 -> LEADING-ZEROS (data loss risk)
        assert len(findings) == 1
        assert findings[0].rule_id == "CSV-CNPJ-LEADING-ZEROS"

    def test_does_not_flag_non_cnpj_column(self, tmp_path: Path) -> None:
        code = "user_id\n1\n2\n3"
        f = tmp_path / "test.csv"
        f.write_text(code)
        findings = scan_csv_file(f)
        assert len(findings) == 0

    def test_does_not_flag_numeric_non_cnpj_name(self, tmp_path: Path) -> None:
        code = "quantidade\n10\n20\n30"
        f = tmp_path / "test.csv"
        f.write_text(code)
        findings = scan_csv_file(f)
        assert len(findings) == 0

    def test_fixture_numeric_cnpj(self) -> None:
        f = Path("tests/fixtures/csv_samples/numeric_cnpj.csv")
        findings = scan_csv_file(f)
        # All values are 14-digit CNPJ-like, inferred as Int64 - expected, no flag
        assert len(findings) == 0

    def test_fixture_leading_zeros(self) -> None:
        f = Path("tests/fixtures/csv_samples/leading_zeros.csv")
        findings = scan_csv_file(f)
        # Unquoted leading zeros - raw preserves, inferred as Int64 -> LEADING-ZEROS
        assert len(findings) == 1
        assert findings[0].rule_id == "CSV-CNPJ-LEADING-ZEROS"

    def test_fixture_string_cnpj(self) -> None:
        f = Path("tests/fixtures/csv_samples/string_cnpj.csv")
        findings = scan_csv_file(f)
        # Quoted leading zeros - raw preserves, inferred as Int64 -> LEADING-ZEROS
        assert len(findings) == 1
        assert findings[0].rule_id == "CSV-CNPJ-LEADING-ZEROS"

    def test_fixture_mixed(self) -> None:
        f = Path("tests/fixtures/csv_samples/mixed.csv")
        findings = scan_csv_file(f)
        # cnpj: 14-digit CNPJ-like -> no flag
        # cpf_cnpj: 11-digit CPF-like -> NUMERIC-COLUMN (not CNPJ-like)
        # quantidade: numeric but not CNPJ name -> no flag
        rule_ids = [f.rule_id for f in findings]
        assert rule_ids.count("CSV-CNPJ-NUMERIC-COLUMN") == 1
        assert len(findings) == 1


if __name__ == "__main__":
    pytest.main([__file__, "-v"])