"""Tests for SQL detector."""

from pathlib import Path

import pytest

from radar_cnpj.detectors.sql_detector import scan_sql_file
from radar_cnpj.models import Severity


class TestSQLDetector:
    """Test tree-sitter based SQL detector."""

    def test_detects_bigint_column(self, tmp_path: Path) -> None:
        code = "CREATE TABLE t (cnpj BIGINT);"
        f = tmp_path / "test.sql"
        f.write_text(code)
        findings = scan_sql_file(f)
        assert len(findings) == 1
        assert findings[0].rule_id == "SQL-CNPJ-BIGINT"
        assert findings[0].line == 1
        assert findings[0].severity == Severity.ERROR

    def test_detects_bigserial_column(self, tmp_path: Path) -> None:
        code = "CREATE TABLE t (cnpj BIGSERIAL);"
        f = tmp_path / "test.sql"
        f.write_text(code)
        findings = scan_sql_file(f)
        assert len(findings) == 1
        assert findings[0].rule_id == "SQL-CNPJ-BIGINT"

    def test_detects_integer_column(self, tmp_path: Path) -> None:
        code = "CREATE TABLE t (cnpj INTEGER);"
        f = tmp_path / "test.sql"
        f.write_text(code)
        findings = scan_sql_file(f)
        assert len(findings) == 1
        assert findings[0].rule_id == "SQL-CNPJ-INTEGER"

    def test_detects_int_column(self, tmp_path: Path) -> None:
        code = "CREATE TABLE t (cnpj INT);"
        f = tmp_path / "test.sql"
        f.write_text(code)
        findings = scan_sql_file(f)
        assert len(findings) == 1
        assert findings[0].rule_id == "SQL-CNPJ-INTEGER"

    def test_detects_smallint_column(self, tmp_path: Path) -> None:
        code = "CREATE TABLE t (cnpj SMALLINT);"
        f = tmp_path / "test.sql"
        f.write_text(code)
        findings = scan_sql_file(f)
        assert len(findings) == 1
        assert findings[0].rule_id == "SQL-CNPJ-INTEGER"

    def test_detects_numeric_column(self, tmp_path: Path) -> None:
        code = "CREATE TABLE t (cnpj NUMERIC(14));"
        f = tmp_path / "test.sql"
        f.write_text(code)
        findings = scan_sql_file(f)
        assert len(findings) == 1
        assert findings[0].rule_id == "SQL-CNPJ-NUMERIC"

    def test_detects_numeric_with_scale(self, tmp_path: Path) -> None:
        code = "CREATE TABLE t (cnpj NUMERIC(14, 2));"
        f = tmp_path / "test.sql"
        f.write_text(code)
        findings = scan_sql_file(f)
        assert len(findings) == 1
        assert findings[0].rule_id == "SQL-CNPJ-NUMERIC"

    def test_detects_decimal_column(self, tmp_path: Path) -> None:
        code = "CREATE TABLE t (cnpj DECIMAL(14));"
        f = tmp_path / "test.sql"
        f.write_text(code)
        findings = scan_sql_file(f)
        assert len(findings) == 1
        assert findings[0].rule_id == "SQL-CNPJ-NUMERIC"

    def test_detects_number_column(self, tmp_path: Path) -> None:
        code = "CREATE TABLE t (cnpj NUMBER);"
        f = tmp_path / "test.sql"
        f.write_text(code)
        findings = scan_sql_file(f)
        assert len(findings) == 1
        assert findings[0].rule_id == "SQL-CNPJ-NUMERIC"

    def test_does_not_flag_varchar(self, tmp_path: Path) -> None:
        code = "CREATE TABLE t (cnpj VARCHAR(18));"
        f = tmp_path / "test.sql"
        f.write_text(code)
        findings = scan_sql_file(f)
        assert len(findings) == 0

    def test_does_not_flag_char(self, tmp_path: Path) -> None:
        code = "CREATE TABLE t (cnpj CHAR(14));"
        f = tmp_path / "test.sql"
        f.write_text(code)
        findings = scan_sql_file(f)
        assert len(findings) == 0

    def test_does_not_flag_text(self, tmp_path: Path) -> None:
        code = "CREATE TABLE t (cnpj TEXT);"
        f = tmp_path / "test.sql"
        f.write_text(code)
        findings = scan_sql_file(f)
        assert len(findings) == 0

    def test_does_not_flag_non_cnpj_column(self, tmp_path: Path) -> None:
        code = "CREATE TABLE t (user_id BIGINT);"
        f = tmp_path / "test.sql"
        f.write_text(code)
        findings = scan_sql_file(f)
        assert len(findings) == 0

    def test_detects_alter_table_add_column(self, tmp_path: Path) -> None:
        code = "ALTER TABLE t ADD COLUMN cnpj BIGINT;"
        f = tmp_path / "test.sql"
        f.write_text(code)
        findings = scan_sql_file(f)
        assert len(findings) == 1
        assert findings[0].rule_id == "SQL-CNPJ-BIGINT"

    def test_suppression_same_line(self, tmp_path: Path) -> None:
        code = "CREATE TABLE t (cnpj BIGINT -- radar-cnpj: ignore);"
        f = tmp_path / "test.sql"
        f.write_text(code)
        findings = scan_sql_file(f)
        assert len(findings) == 0

    def test_suppression_previous_line_does_not_apply(self, tmp_path: Path) -> None:
        code = "-- radar-cnpj: ignore\nCREATE TABLE t (cnpj BIGINT);"
        f = tmp_path / "test.sql"
        f.write_text(code)
        findings = scan_sql_file(f)
        assert len(findings) == 1
        assert findings[0].rule_id == "SQL-CNPJ-BIGINT"

    def test_no_suppression_when_disabled(self, tmp_path: Path) -> None:
        code = "CREATE TABLE t (cnpj BIGINT -- radar-cnpj: ignore);"
        f = tmp_path / "test.sql"
        f.write_text(code)
        findings = scan_sql_file(f, respect_suppression=False)
        assert len(findings) == 1

    def test_fixture_create_table(self) -> None:
        f = Path("tests/fixtures/sql_samples/create_table.sql")
        findings = scan_sql_file(f)
        rule_ids = [f.rule_id for f in findings]
        # empresas: cnpj BIGINT
        # fornecedores: cnpj NUMERIC(14)
        # clientes: cnpj_cpf NUMERIC(14, 2)
        # parceiros: cnpj INTEGER
        # usuarios: cnpj VARCHAR(18) - not flagged
        # produtos: quantidade INTEGER, preco NUMERIC - not flagged (non-CNPJ names)
        assert rule_ids.count("SQL-CNPJ-BIGINT") == 1
        assert rule_ids.count("SQL-CNPJ-NUMERIC") == 2
        assert rule_ids.count("SQL-CNPJ-INTEGER") == 1
        assert len(findings) == 4

    def test_fixture_alter_table(self) -> None:
        f = Path("tests/fixtures/sql_samples/alter_table.sql")
        findings = scan_sql_file(f)
        rule_ids = [f.rule_id for f in findings]
        # ADD COLUMN cnpj BIGINT
        # ADD COLUMN cnpj_cpf DECIMAL(14, 2)
        # ADD COLUMN cnpj VARCHAR(18) - not flagged
        assert rule_ids.count("SQL-CNPJ-BIGINT") == 1
        assert rule_ids.count("SQL-CNPJ-NUMERIC") == 1
        assert len(findings) == 2

    def test_fixture_suppressed(self) -> None:
        f = Path("tests/fixtures/sql_samples/suppressed.sql")
        findings = scan_sql_file(f)
        # t1: cnpj BIGINT (flagged)
        # t2: cnpj BIGINT -- radar-cnpj: ignore (not flagged)
        # t3: -- radar-cnpj: ignore then cnpj BIGINT (flagged, prev line doesn't apply)
        # t4: cnpj NUMERIC(14) -- radar-cnpj: ignore (not flagged)
        assert len(findings) == 2
        rule_ids = [f.rule_id for f in findings]
        assert rule_ids.count("SQL-CNPJ-BIGINT") == 2

    def test_fixture_valid_string(self) -> None:
        f = Path("tests/fixtures/sql_samples/valid_string.sql")
        findings = scan_sql_file(f)
        # All columns are VARCHAR/CHAR/TEXT - should not flag any
        assert len(findings) == 0


if __name__ == "__main__":
    pytest.main([__file__, "-v"])