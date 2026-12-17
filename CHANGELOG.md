# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [0.1.0] - 2026-12-16

### Added
- Initial release of Radar CNPJ Alfa
- CLI tool to detect CNPJ treated as numeric in Python, SQL, and CSV files
- Python detector using AST (`ast` module) for:
  - Type annotations (`int`, `float`, `BigInteger`, `Numeric`, `Decimal`)
  - Variable assignments with numeric literals
  - Function parameter annotations
  - SQLAlchemy Column types (`BigInteger`, `Numeric`, `DECIMAL`, `Integer`)
- SQL detector using tree-sitter for:
  - `CREATE TABLE` / `ALTER TABLE` column definitions
  - Numeric types: `BIGINT`, `BIGSERIAL`, `INTEGER`, `INT`, `SMALLINT`, `NUMERIC`, `DECIMAL`, `NUMBER`
- CSV detector using pandas for:
  - Numeric dtype columns with CNPJ-like names
  - Leading zeros detection (data loss risk)
- CNPJ validator implementing Receita Federal algorithm:
  - Classic 14-digit numeric CNPJ
  - New alphanumeric format (letters in positions 9-12 per 2026 change)
- Four output formats:
  - Rich table (human-readable)
  - JSON (machine-readable)
  - Markdown (documentation)
  - SARIF 2.1.0 (GitHub Actions integration)
- Suppression comments:
  - Python: `# radar-cnpj: ignore`
  - SQL: `-- radar-cnpj: ignore`
- Evaluation framework:
  - Precision/recall/F1 metrics
  - Per-rule breakdown
  - Ground truth template generation
- GitHub Actions CI/CD pipeline:
  - Linting (ruff)
  - Type checking (mypy)
  - Tests (pytest)
  - Build verification
  - PyPI publishing on tag

### Rules Detected

#### Python Rules
| Rule ID | Description | Severity |
|---------|-------------|----------|
| `PY-CNPJ-INT-ANNOTATION` | Variable annotated as `int` | ERROR |
| `PY-CNPJ-FLOAT-ANNOTATION` | Variable annotated as `float` | ERROR |
| `PY-CNPJ-BIGINTEGER-ANNOTATION` | Variable annotated as `BigInteger` | ERROR |
| `PY-CNPJ-NUMERIC-ANNOTATION` | Variable annotated as `Numeric` | ERROR |
| `PY-CNPJ-DECIMAL-ANNOTATION` | Variable annotated as `Decimal` | ERROR |
| `PY-CNPJ-INT-ASSIGNMENT` | Variable assigned integer literal | WARNING |
| `PY-CNPJ-FLOAT-ASSIGNMENT` | Variable assigned float literal | WARNING |
| `PY-CNPJ-SQLALCHEMY-BIGINTEGER` | `Column(BigInteger)` | ERROR |
| `PY-CNPJ-SQLALCHEMY-NUMERIC` | `Column(Numeric)` | ERROR |
| `PY-CNPJ-SQLALCHEMY-DECIMAL` | `Column(DECIMAL)` | ERROR |
| `PY-CNPJ-SQLALCHEMY-INTEGER` | `Column(Integer)` | ERROR |

#### SQL Rules
| Rule ID | Description | Severity |
|---------|-------------|----------|
| `SQL-CNPJ-BIGINT` | Column type `BIGINT`/`BIGSERIAL` | ERROR |
| `SQL-CNPJ-INTEGER` | Column type `INTEGER`/`INT`/`SMALLINT` | ERROR |
| `SQL-CNPJ-NUMERIC` | Column type `NUMERIC`/`DECIMAL`/`NUMBER` | ERROR |

#### CSV Rules
| Rule ID | Description | Severity |
|---------|-------------|----------|
| `CSV-CNPJ-NUMERIC-COLUMN` | Column with numeric dtype | WARNING |
| `CSV-CNPJ-LEADING-ZEROS` | Column with leading zeros lost | WARNING |

### Evaluation Results (v0.1.0)
| Metric | Value |
|--------|-------|
| Precision | 100% |
| Recall | 100% |
| F1 Score | 100% |
| Test Cases | 104 passing |

### Known Limitations
- SQL detector requires tree-sitter-sql (may not support all SQL dialects)
- CSV detector reads file twice (raw + inferred) for accurate detection
- Only supports `.py`, `.sql`, `.csv` extensions
- False positive suppression only works on same line (not previous line)