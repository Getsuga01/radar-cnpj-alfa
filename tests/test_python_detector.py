"""Tests for Python detector."""

from pathlib import Path

import pytest

from radar_cnpj.detectors.python_detector import scan_python_file
from radar_cnpj.models import Severity


class TestPythonDetector:
    """Test Python AST-based detector."""

    def test_detects_int_annotation(self, tmp_path: Path) -> None:
        code = "cnpj: int = 0"
        f = tmp_path / "test.py"
        f.write_text(code)
        findings = scan_python_file(f)
        assert len(findings) == 1
        assert findings[0].rule_id == "PY-CNPJ-INT-ANNOTATION"
        assert findings[0].line == 1
        assert findings[0].severity == Severity.ERROR

    def test_detects_float_annotation(self, tmp_path: Path) -> None:
        code = "cnpj: float = 0.0"
        f = tmp_path / "test.py"
        f.write_text(code)
        findings = scan_python_file(f)
        assert len(findings) == 1
        assert findings[0].rule_id == "PY-CNPJ-FLOAT-ANNOTATION"
        assert findings[0].severity == Severity.ERROR

    def test_detects_biginteger_annotation(self, tmp_path: Path) -> None:
        code = "from sqlalchemy import BigInteger\ncnpj: BigInteger = 0"
        f = tmp_path / "test.py"
        f.write_text(code)
        findings = scan_python_file(f)
        assert len(findings) == 1
        assert findings[0].rule_id == "PY-CNPJ-BIGINTEGER-ANNOTATION"
        assert findings[0].severity == Severity.ERROR

    def test_detects_numeric_annotation(self, tmp_path: Path) -> None:
        code = "from sqlalchemy import Numeric\ncnpj: Numeric = 0"
        f = tmp_path / "test.py"
        f.write_text(code)
        findings = scan_python_file(f)
        assert len(findings) == 1
        assert findings[0].rule_id == "PY-CNPJ-NUMERIC-ANNOTATION"
        assert findings[0].severity == Severity.ERROR

    def test_detects_decimal_annotation(self, tmp_path: Path) -> None:
        code = "from decimal import Decimal\ncnpj: Decimal = Decimal('0')"
        f = tmp_path / "test.py"
        f.write_text(code)
        findings = scan_python_file(f)
        assert len(findings) == 1
        assert findings[0].rule_id == "PY-CNPJ-DECIMAL-ANNOTATION"
        assert findings[0].severity == Severity.ERROR

    def test_does_not_flag_string_annotation(self, tmp_path: Path) -> None:
        code = "cnpj: str = ''"
        f = tmp_path / "test.py"
        f.write_text(code)
        findings = scan_python_file(f)
        assert len(findings) == 0

    def test_detects_int_assignment(self, tmp_path: Path) -> None:
        code = "cnpj = 11222333000181"
        f = tmp_path / "test.py"
        f.write_text(code)
        findings = scan_python_file(f)
        assert len(findings) == 1
        assert findings[0].rule_id == "PY-CNPJ-INT-ASSIGNMENT"
        assert findings[0].severity == Severity.WARNING

    def test_detects_float_assignment(self, tmp_path: Path) -> None:
        code = "cnpj = 11222333000181.0"
        f = tmp_path / "test.py"
        f.write_text(code)
        findings = scan_python_file(f)
        assert len(findings) == 1
        assert findings[0].rule_id == "PY-CNPJ-FLOAT-ASSIGNMENT"
        assert findings[0].severity == Severity.WARNING

    def test_does_not_flag_string_assignment(self, tmp_path: Path) -> None:
        code = 'cnpj = "11222333000181"'
        f = tmp_path / "test.py"
        f.write_text(code)
        findings = scan_python_file(f)
        assert len(findings) == 0

    def test_detects_function_param_annotation(self, tmp_path: Path) -> None:
        code = "def process(cnpj: int) -> None:\n    pass"
        f = tmp_path / "test.py"
        f.write_text(code)
        findings = scan_python_file(f)
        assert len(findings) == 1
        assert findings[0].rule_id == "PY-CNPJ-INT-ANNOTATION"

    def test_does_not_flag_function_param_string(self, tmp_path: Path) -> None:
        code = "def process(cnpj: str) -> None:\n    pass"
        f = tmp_path / "test.py"
        f.write_text(code)
        findings = scan_python_file(f)
        assert len(findings) == 0

    def test_suppression_same_line(self, tmp_path: Path) -> None:
        code = "cnpj: int = 0  # radar-cnpj: ignore"
        f = tmp_path / "test.py"
        f.write_text(code)
        findings = scan_python_file(f)
        assert len(findings) == 0

    def test_suppression_previous_line_does_not_apply(self, tmp_path: Path) -> None:
        code = "# radar-cnpj: ignore\ncnpj: int = 0"
        f = tmp_path / "test.py"
        f.write_text(code)
        findings = scan_python_file(f)
        assert len(findings) == 1
        assert findings[0].rule_id == "PY-CNPJ-INT-ANNOTATION"

    def test_no_suppression_when_disabled(self, tmp_path: Path) -> None:
        code = "cnpj: int = 0  # radar-cnpj: ignore"
        f = tmp_path / "test.py"
        f.write_text(code)
        findings = scan_python_file(f, respect_suppression=False)
        assert len(findings) == 1

    def test_sqlalchemy_column_biginteger(self, tmp_path: Path) -> None:
        code = "from sqlalchemy import Column, BigInteger\ncnpj = Column(BigInteger)"
        f = tmp_path / "test.py"
        f.write_text(code)
        findings = scan_python_file(f)
        assert len(findings) == 1
        assert findings[0].rule_id == "PY-CNPJ-SQLALCHEMY-BIGINTEGER"
        assert findings[0].severity == Severity.ERROR

    def test_sqlalchemy_column_numeric(self, tmp_path: Path) -> None:
        code = "from sqlalchemy import Column, Numeric\ncnpj = Column(Numeric(14))"
        f = tmp_path / "test.py"
        f.write_text(code)
        findings = scan_python_file(f)
        assert len(findings) == 1
        assert findings[0].rule_id == "PY-CNPJ-SQLALCHEMY-NUMERIC"

    def test_sqlalchemy_column_decimal(self, tmp_path: Path) -> None:
        code = "from sqlalchemy import Column, DECIMAL\ncnpj = Column(DECIMAL(14))"
        f = tmp_path / "test.py"
        f.write_text(code)
        findings = scan_python_file(f)
        assert len(findings) == 1
        assert findings[0].rule_id == "PY-CNPJ-SQLALCHEMY-DECIMAL"

    def test_sqlalchemy_column_integer(self, tmp_path: Path) -> None:
        code = "from sqlalchemy import Column, Integer\ncnpj_cpf = Column(Integer)"
        f = tmp_path / "test.py"
        f.write_text(code)
        findings = scan_python_file(f)
        assert len(findings) == 1
        assert findings[0].rule_id == "PY-CNPJ-SQLALCHEMY-INTEGER"

    def test_does_not_flag_sqlalchemy_string(self, tmp_path: Path) -> None:
        code = "from sqlalchemy import Column, String\ncnpj = Column(String(18))"
        f = tmp_path / "test.py"
        f.write_text(code)
        findings = scan_python_file(f)
        assert len(findings) == 0

    def test_does_not_flag_non_cnpj_column(self, tmp_path: Path) -> None:
        code = "from sqlalchemy import Column, BigInteger\nuser_id = Column(BigInteger)"
        f = tmp_path / "test.py"
        f.write_text(code)
        findings = scan_python_file(f)
        assert len(findings) == 0

    def test_fixture_basic_types(self) -> None:
        f = Path("tests/fixtures/python_samples/basic_types.py")
        findings = scan_python_file(f)
        # int, float, BigInteger, Numeric, Decimal annotations = 5
        # int assignment = 1
        # function param = 1 (line 34)
        # Total = 7
        rule_ids = [f.rule_id for f in findings]
        assert "PY-CNPJ-INT-ANNOTATION" in rule_ids
        assert "PY-CNPJ-FLOAT-ANNOTATION" in rule_ids
        assert "PY-CNPJ-BIGINTEGER-ANNOTATION" in rule_ids
        assert "PY-CNPJ-NUMERIC-ANNOTATION" in rule_ids
        assert "PY-CNPJ-DECIMAL-ANNOTATION" in rule_ids
        assert "PY-CNPJ-INT-ASSIGNMENT" in rule_ids
        # function param on line 37 (ruff moved imports to top)
        param_findings = [f for f in findings if f.line == 37]
        assert len(param_findings) >= 1

    def test_fixture_sqlalchemy_columns(self) -> None:
        f = Path("tests/fixtures/python_samples/sqlalchemy_columns.py")
        findings = scan_python_file(f)
        rule_ids = [f.rule_id for f in findings]
        # Model1: BigInteger, Model2: Numeric, Model3: Numeric, Model4: DECIMAL, Model5: Integer
        assert rule_ids.count("PY-CNPJ-SQLALCHEMY-BIGINTEGER") == 1
        assert rule_ids.count("PY-CNPJ-SQLALCHEMY-NUMERIC") == 2
        assert rule_ids.count("PY-CNPJ-SQLALCHEMY-DECIMAL") == 1
        assert rule_ids.count("PY-CNPJ-SQLALCHEMY-INTEGER") == 1
        # Should not flag String columns
        assert "PY-CNPJ-SQLALCHEMY-STRING" not in rule_ids

    def test_fixture_suppressed(self) -> None:
        f = Path("tests/fixtures/python_samples/suppressed.py")
        findings = scan_python_file(f)
        # Line 4 (no suppression), line 11 (prev line suppression doesn't apply), line 15 (prev line suppression doesn't apply)
        # Line 7 and 19 have same-line suppression
        assert len(findings) == 3
        rule_ids = [f.rule_id for f in findings]
        assert rule_ids.count("PY-CNPJ-INT-ANNOTATION") == 2  # lines 4 and 11
        assert "PY-CNPJ-FLOAT-ANNOTATION" in rule_ids  # line 15

    def test_fixture_valid_cnpj(self) -> None:
        f = Path("tests/fixtures/python_samples/valid_cnpj.py")
        findings = scan_python_file(f)
        # Should not flag any
        assert len(findings) == 0


if __name__ == "__main__":
    pytest.main([__file__, "-v"])