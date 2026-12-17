"""Orchestrator to coordinate detectors and scan files/directories."""

import fnmatch
from pathlib import Path

from radar_cnpj.detectors.csv_detector import scan_csv_file
from radar_cnpj.detectors.python_detector import scan_python_file
from radar_cnpj.detectors.sql_detector import scan_sql_file
from radar_cnpj.models import Finding

# File extension to detector mapping
DETECTORS = {
    ".py": scan_python_file,
    ".sql": scan_sql_file,
    ".csv": scan_csv_file,
}


def _should_exclude(file_path: Path, exclude_patterns: list[str]) -> bool:
    """Check if a file should be excluded based on patterns."""
    path_str = str(file_path)
    for pattern in exclude_patterns:
        if fnmatch.fnmatch(path_str, pattern) or fnmatch.fnmatch(file_path.name, pattern):
            return True
    return False


def scan_path(
    path: Path,
    exclude_patterns: list[str] | None = None,
    respect_suppression: bool = True,
) -> list[Finding]:
    """Scan a file or directory for CNPJ-as-numeric issues.

    Args:
        path: Path to file or directory
        exclude_patterns: List of glob patterns to exclude
        respect_suppression: Whether to respect suppression comments

    Returns:
        List of findings from all applicable detectors
    """
    if exclude_patterns is None:
        exclude_patterns = []

    all_findings: list[Finding] = []

    if path.is_file():
        # Single file - detect by extension
        detector = DETECTORS.get(path.suffix.lower())
        if detector:
            findings = detector(path, respect_suppression=respect_suppression)
            all_findings.extend(findings)
    elif path.is_dir():
        # Directory - walk and scan matching files
        for file_path in path.rglob("*"):
            if not file_path.is_file():
                continue

            if _should_exclude(file_path, exclude_patterns):
                continue

            detector = DETECTORS.get(file_path.suffix.lower())
            if detector:
                findings = detector(file_path, respect_suppression=respect_suppression)
                all_findings.extend(findings)

    # Sort findings by file, line, column
    all_findings.sort(key=lambda f: (str(f.file), f.line, f.column))
    return all_findings


def get_supported_extensions() -> list[str]:
    """Get list of supported file extensions."""
    return list(DETECTORS.keys())