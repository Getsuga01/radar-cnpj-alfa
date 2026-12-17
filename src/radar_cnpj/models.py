"""Data models for Radar CNPJ Alfa findings and output formats."""

from dataclasses import dataclass
from enum import Enum
from pathlib import Path


class OutputFormat(str, Enum):
    """Supported output formats for scan results."""

    RICH = "rich"
    JSON = "json"
    MARKDOWN = "markdown"
    SARIF = "sarif"


class Severity(str, Enum):
    """Finding severity levels."""

    ERROR = "error"
    WARNING = "warning"
    INFO = "info"


@dataclass(frozen=True)
class Finding:
    """Represents a single CNPJ-as-numeric finding."""

    file: Path
    line: int
    column: int
    severity: Severity
    message: str
    rule_id: str
    suggestion: str
    suppressed: bool = False
    code_snippet: str | None = None

    def to_dict(self) -> dict:
        """Convert to dictionary for JSON/SARIF serialization."""
        return {
            "file": str(self.file),
            "line": self.line,
            "column": self.column,
            "severity": self.severity.value,
            "message": self.message,
            "rule_id": self.rule_id,
            "suggestion": self.suggestion,
            "suppressed": self.suppressed,
            "code_snippet": self.code_snippet,
        }

    def to_sarif_result(self) -> dict:
        """Convert to SARIF result object."""
        return {
            "ruleId": self.rule_id,
            "level": self.severity.value,
            "message": {"text": self.message},
            "locations": [
                {
                    "physicalLocation": {
                        "artifactLocation": {"uri": str(self.file)},
                        "region": {
                            "startLine": self.line,
                            "startColumn": self.column,
                        },
                    }
                }
            ],
            "suppressions": (
                [{"kind": "external", "justification": "User suppressed via comment"}]
                if self.suppressed
                else []
            ),
        }