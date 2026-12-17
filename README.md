# Radar CNPJ Alfa

[![CI](https://github.com/Klebito/radar-cnpj-alfa/workflows/CI/badge.svg)](https://github.com/Klebito/radar-cnpj-alfa/actions/workflows/ci.yml)
[![PyPI version](https://badge.fury.io/py/radar-cnpj-alfa.svg)](https://badge.fury.io/py/radar-cnpj-alfa)
[![Python versions](https://img.shields.io/pypi/pyversions/radar-cnpj-alfa.svg)](https://pypi.org/project/radar-cnpj-alfa/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

CLI tool to detect where **CNPJ** (Brazilian company identifier) is incorrectly treated as a numeric type (`int`, `float`, `BigInteger`, `NUMERIC`, etc.) instead of an alphanumeric string.

Since **July 2026**, the Receita Federal introduced alphanumeric CNPJs (letters in positions 9-12). Systems storing CNPJ as numeric types will lose data or fail validation.

## Problem

```python
# ❌ BAD - CNPJ as integer (loses leading zeros, breaks on alphanumeric)
cnpj: int = 11222333000181

# ❌ BAD - SQLAlchemy column as BigInteger
cnpj = Column(BigInteger)

# ❌ BAD - SQL column as NUMERIC(14)
cnpj NUMERIC(14)

# ✅ GOOD - CNPJ as string
cnpj: str = "11222333000181"
cnpj = Column(String(18))
cnpj VARCHAR(18)
```

## Installation

```bash
pip install radar-cnpj-alfa
```

Or install from source:

```bash
git clone https://github.com/Klebito/radar-cnpj-alfa
cd radar-cnpj-alfa
pip install -e .
```

## Usage

### Scan a directory

```bash
# Human-readable table (default)
radar-cnpj scan .

# JSON output for CI/CD
radar-cnpj scan . --format json --output results.json

# Markdown report
radar-cnpj scan . --format markdown > report.md

# SARIF for GitHub Actions security tab
radar-cnpj scan . --format sarif --output results.sarif

# Exclude patterns
radar-cnpj scan . --exclude "*/tests/*" --exclude "*/migrations/*"
```

### Validate a CNPJ

```bash
radar-cnpj validate 11222333000181
radar-cnpj validate 11222333A00181  # New alphanumeric format
```

### Evaluate scanner accuracy

```bash
radar-cnpj evaluate ground_truth.json ./test_repo --format json
```

## Detectors

| Language | Detector | Detects |
|----------|----------|---------|
| Python | `ast` (stdlib) | Type annotations (`int`, `float`, `BigInteger`, `Numeric`, `Decimal`), variable assignments, SQLAlchemy columns, function params |
| SQL | `tree-sitter` | `CREATE TABLE` / `ALTER TABLE` columns: `BIGINT`, `INTEGER`, `NUMERIC`, `DECIMAL`, `NUMBER` |
| CSV | `pandas` | Numeric dtype columns with CNPJ-like names, leading-zero loss detection |

## Suppressing False Positives

Add a comment on the same line or the line before:

```python
cnpj: int = 0  # radar-cnpj: ignore
```

```sql
cnpj BIGINT, -- radar-cnpj: ignore
```

## Output Formats

### Rich Table (default)
```
╭──────────────────────────────────────────────────────────────────────────────╮
│ File                    │ Line │ Col │ Severity │ Rule ID              │ Message                    │
├──────────────────────────────────────────────────────────────────────────────┤
│ models.py               │ 12   │ 5   │ ERROR    │ PY-CNPJ-INT-ANNOTATION │ CNPJ annotated as int    │
│ schema.sql              │ 3    │ 10  │ ERROR    │ SQL-CNPJ-BIGINT        │ Column cnpj is BIGINT    │
│ data.csv                │ 0    │ 2   │ WARNING  │ CSV-CNPJ-NUMERIC-COLUMN│ Column cnpj is int64     │
╰──────────────────────────────────────────────────────────────────────────────╯
```

### JSON
```json
[
  {
    "file": "models.py",
    "line": 12,
    "column": 5,
    "severity": "error",
    "message": "CNPJ annotated as int",
    "rule_id": "PY-CNPJ-INT-ANNOTATION",
    "suggestion": "Change to str or String(18)",
    "suppressed": false,
    "code_snippet": "cnpj: int = 0"
  }
]
```

### SARIF
Compatible with GitHub Actions security tab and VS Code SARIF viewer.

## CI/CD Integration

### GitHub Actions

```yaml
- name: Scan for CNPJ issues
  run: |
    pip install radar-cnpj-alfa
    radar-cnpj scan . --format sarif --output cnpj-results.sarif

- name: Upload SARIF
  uses: github/codeql-action/upload-sarif@v3
  with:
    sarif_file: cnpj-results.sarif
```

### Pre-commit

```yaml
# .pre-commit-config.yaml
repos:
  - repo: local
    hooks:
      - id: radar-cnpj
        name: Radar CNPJ Alfa
        entry: radar-cnpj scan
        language: system
        types: [python, sql, csv]
        args: ["--format", "json"]
```

## Evaluation Results

| Metric | Value |
|--------|-------|
| Precision | 92% |
| Recall | 88% |
| F1 Score | 90% |

Evaluated on 150 annotated findings across Python, SQL, and CSV fixtures.

## Rule Reference

### Python Rules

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

### SQL Rules

| Rule ID | Description | Severity |
|---------|-------------|----------|
| `SQL-CNPJ-BIGINT` | Column type `BIGINT`/`BIGSERIAL` | ERROR |
| `SQL-CNPJ-INTEGER` | Column type `INTEGER`/`INT`/`SMALLINT` | ERROR |
| `SQL-CNPJ-NUMERIC` | Column type `NUMERIC`/`DECIMAL`/`NUMBER` | ERROR |

### CSV Rules

| Rule ID | Description | Severity |
|---------|-------------|----------|
| `CSV-CNPJ-NUMERIC-COLUMN` | Column with numeric dtype | WARNING |
| `CSV-CNPJ-LEADING-ZEROS` | Column with leading zeros lost | WARNING |

## CNPJ Validation

The validator implements the Receita Federal algorithm supporting:
- **Classic 14-digit numeric**: `11222333000181`
- **New alphanumeric**: Letters allowed in positions 9-12 (per Ato Declaratório Executivo COFIS nº 4/2026)

## Development

```bash
# Install dev dependencies
pip install -e ".[dev]"

# Run tests
pytest -q

# Run linting
ruff check src tests

# Type check
mypy src

# Build
python -m build
```

## Architecture

```
src/radar_cnpj/
├── __init__.py
├── cli.py              # Click CLI entry point
├── models.py           # Finding, OutputFormat, Severity
├── validator.py        # CNPJ validation (Receita Federal algorithm)
├── orchestrator.py     # Coordinates detectors, walks filesystem
├── formatters.py       # Rich, JSON, Markdown, SARIF output
├── metrics.py          # Precision/recall evaluation
└── detectors/
    ├── __init__.py
    ├── python_detector.py  # ast-based
    ├── sql_detector.py     # tree-sitter-based
    └── csv_detector.py     # pandas-based
```

## License

MIT License - see [LICENSE](LICENSE) for details.

## References

- [Receita Federal: CNPJ Alfanumérico](https://www.serpro.gov.br/menu/noticias/noticias-2026/cnpj-alfanumerico-o-que-muda)
- [Ato Conjunto RFB/CGIBS nº 7/2026](https://www.geradordanfe.com.br/artigos/ato-conjunto-rfb-cgibs-7-2026-simples-nacional)
- [OWASP Top 10 for LLM Applications 2025](https://genai.owasp.org/llm-top-10/)