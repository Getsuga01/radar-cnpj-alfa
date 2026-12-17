"""CSV detector using pandas to find CNPJ columns with numeric dtypes."""

import linecache
from pathlib import Path

import pandas as pd

from radar_cnpj.models import Finding, Severity

# CNPJ-related column name patterns
CNPJ_COLUMN_PATTERNS = {
    "cnpj",
    "cpf_cnpj",
    "cnpj_cpf",
    "doc",
    "documento",
    "document",
    "cpf",
    "cpfcnpj",
    "nr_cnpj",
    "num_cnpj",
    "numero_cnpj",
}

# Numeric dtypes that are problematic for CNPJ
NUMERIC_DTYPES = {
    "int64", "int32", "int16", "int8",
    "float64", "float32",
    "Int64", "Int32", "Int16", "Int8",
    "Float64", "Float32",
    "uint64", "uint32", "uint16", "uint8",
}


def _is_cnpj_column_name(name: str) -> bool:
    """Check if a column name is CNPJ-related."""
    name_lower = str(name).lower()
    return any(pattern in name_lower for pattern in CNPJ_COLUMN_PATTERNS)


def _is_numeric_dtype(dtype: pd.api.extensions.ExtensionDtype | type) -> bool:
    """Check if a pandas dtype is a problematic numeric type."""
    dtype_str = str(dtype)
    return dtype_str in NUMERIC_DTYPES


def _has_leading_zeros(series: pd.Series) -> bool:
    """Check if a string series has values with leading zeros (14+ digits)."""
    if len(series) == 0:
        return False
    non_null = series.dropna()
    if len(non_null) == 0:
        return False
    sample = non_null.head(100)
    for val in sample:
        val_str = str(val).strip()
        # Check if it looks like a CNPJ with leading zeros (14+ chars, starts with 0, all digits)
        if len(val_str) >= 14 and val_str[0] == "0" and val_str.isdigit():
            return True
    return False


def _looks_like_cnpj(val: str) -> bool:
    """Check if a string value looks like a CNPJ (14+ digits, possibly with .0)."""
    val_str = str(val).strip()
    # Remove trailing .0 if present
    if val_str.endswith(".0"):
        val_str = val_str[:-2]
    return len(val_str) >= 14 and val_str.isdigit()


def _get_code_snippet(file_path: Path, line_num: int, context: int = 1) -> str:
    """Get code snippet around a line number."""
    lines = linecache.getlines(str(file_path))
    if not lines:
        return ""
    start = max(0, line_num - 1 - context)
    end = min(len(lines), line_num + context)
    snippet_lines = []
    for i in range(start, end):
        prefix = ">>> " if i == line_num - 1 else "    "
        snippet_lines.append(f"{prefix}{i+1:4d}: {lines[i].rstrip()}")
    return "\n".join(snippet_lines)


class CSVDetector:
    """Pandas-based detector for CSV files."""

    def __init__(
        self,
        file_path: Path,
        respect_suppression: bool = True,
        sample_rows: int = 1000,
    ):
        self.file_path = file_path
        self.respect_suppression = respect_suppression
        self.sample_rows = sample_rows
        self.findings: list[Finding] = []
        self._source_lines: list[str] = []

    def scan(self) -> list[Finding]:
        """Scan the CSV file and return findings."""
        try:
            # Read header first to get column names
            self._source_lines = self.file_path.read_text(encoding="utf-8").splitlines()

            # Read with dtype=str to get raw string values (preserves leading zeros)
            df_raw = pd.read_csv(
                self.file_path,
                nrows=self.sample_rows,
                dtype=str,
                keep_default_na=False,
            )

            # Also read with type inference to see what pandas would infer
            df_inferred = pd.read_csv(
                self.file_path,
                nrows=self.sample_rows,
                dtype_backend="numpy_nullable",
            )
        except (UnicodeDecodeError, pd.errors.EmptyDataError, pd.errors.ParserError):
            return []

        # Check each column
        for col_idx, col_name in enumerate(df_raw.columns):
            if not _is_cnpj_column_name(col_name):
                continue

            raw_series = df_raw[col_name]
            inferred_series = df_inferred[col_name]

            # Check if pandas inferred a numeric dtype
            if _is_numeric_dtype(inferred_series.dtype):
                # Check if raw values have leading zeros (data loss would occur)
                if _has_leading_zeros(raw_series):
                    self._add_finding(
                        col_name=col_name,
                        col_idx=col_idx,
                        rule_id="CSV-CNPJ-LEADING-ZEROS",
                        message=f"Column '{col_name}' has values with leading zeros that would be lost as numeric",
                        suggestion="Ensure column is read as string (dtype=str) to preserve leading zeros",
                        severity=Severity.WARNING,
                    )
                else:
                    # Check if all raw values look like CNPJ (14+ digits) - likely intentional numeric
                    raw_vals = raw_series.dropna()
                    if len(raw_vals) > 0:
                        all_cnpj_like = all(_looks_like_cnpj(v) for v in raw_vals.head(100))
                        if not all_cnpj_like:
                            self._add_finding(
                                col_name=col_name,
                                col_idx=col_idx,
                                rule_id="CSV-CNPJ-NUMERIC-COLUMN",
                                message=f"Column '{col_name}' has numeric dtype ({inferred_series.dtype})",
                                suggestion="Convert to string type in CSV or specify dtype=str when reading",
                                severity=Severity.WARNING,
                            )

            # Check for leading zeros in raw string values (even if not inferred as numeric)
            elif _has_leading_zeros(raw_series):
                self._add_finding(
                    col_name=col_name,
                    col_idx=col_idx,
                    rule_id="CSV-CNPJ-LEADING-ZEROS",
                    message=f"Column '{col_name}' has values with leading zeros that would be lost as numeric",
                    suggestion="Ensure column is read as string (dtype=str) to preserve leading zeros",
                    severity=Severity.WARNING,
                )

        return self.findings

    def _add_finding(
        self,
        col_name: str,
        col_idx: int,
        rule_id: str,
        message: str,
        suggestion: str,
        severity: Severity,
    ) -> None:
        """Add a finding for a column."""
        # CSV findings are at line 0 (header), column = col_idx
        line = 0
        column = col_idx + 1  # 1-based

        snippet = _get_code_snippet(self.file_path, 1)  # Header line
        finding = Finding(
            file=self.file_path,
            line=line,
            column=column,
            severity=severity,
            message=message,
            rule_id=rule_id,
            suggestion=suggestion,
            suppressed=False,
            code_snippet=snippet,
        )
        self.findings.append(finding)


def scan_csv_file(
    file_path: Path,
    respect_suppression: bool = True,
    sample_rows: int = 1000,
) -> list[Finding]:
    """Scan a CSV file for CNPJ-as-numeric issues.

    Args:
        file_path: Path to the CSV file
        respect_suppression: Whether to respect suppression (not applicable for CSV, kept for API consistency)
        sample_rows: Number of rows to sample for dtype inference

    Returns:
        List of findings
    """
    detector = CSVDetector(file_path, respect_suppression=respect_suppression, sample_rows=sample_rows)
    return detector.scan()