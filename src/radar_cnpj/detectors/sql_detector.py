"""SQL detector using tree-sitter to find CNPJ columns with numeric types."""

import linecache
from pathlib import Path

from radar_cnpj.models import Finding, Severity

try:
    import tree_sitter_sql as tssql
    from tree_sitter import Language, Node, Parser
except ImportError:
    Language = None
    Parser = None
    Node = None
    tssql = None

# SQL numeric types that are problematic for CNPJ
SQL_NUMERIC_TYPES = {
    "bigint",
    "bigserial",
    "integer",
    "int",
    "smallint",
    "numeric",
    "decimal",
    "number",
    "float",
    "double precision",
    "real",
}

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


def _is_cnpj_column_name(name: str) -> bool:
    """Check if a column name is CNPJ-related."""
    name_lower = name.lower()
    return any(pattern in name_lower for pattern in CNPJ_COLUMN_PATTERNS)


def _is_numeric_sql_type(type_name: str) -> bool:
    """Check if a SQL type is a problematic numeric type."""
    # Extract base type name (before parentheses)
    base_type = type_name.lower().split('(')[0].strip()
    return base_type in SQL_NUMERIC_TYPES


def _get_suppression_comment(lines: list[str], line_idx: int) -> bool:
    """Check if line has suppression comment (SQL uses --)."""
    if line_idx < len(lines):
        line = lines[line_idx]
        if "-- radar-cnpj: ignore" in line:
            return True
    return False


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


def _extract_column_info(node: Node, source: bytes) -> dict | None:
    """Extract column name and type from a column_definition node."""
    column_name = None
    column_type = None

    for child in node.children:
        if child.type == "identifier":
            # Column name is typically the first identifier
            if column_name is None:
                column_name = source[child.start_byte:child.end_byte].decode("utf-8")
        elif child.type in (
            "bigint", "bigserial", "integer", "int", "smallint",
            "numeric", "decimal", "number", "float", "double_precision", "real",
            "data_type", "type_name", "predefined_type",
            "keyword_bigint", "keyword_bigserial", "keyword_integer",
            "keyword_int", "keyword_smallint", "keyword_numeric",
            "keyword_decimal", "keyword_number", "keyword_float",
            "keyword_double_precision", "keyword_real"
        ):
            column_type = source[child.start_byte:child.end_byte].decode("utf-8")

    if column_name and column_type:
        return {"name": column_name, "type": column_type}
    return None


class SQLDetector:
    """Tree-sitter based detector for SQL files."""

    def __init__(self, file_path: Path, respect_suppression: bool = True):
        self.file_path = file_path
        self.respect_suppression = respect_suppression
        self.findings: list[Finding] = []
        self._source_lines: list[str] = []
        self._source_bytes: bytes = b""
        self._parser: Parser | None = None

        if Parser is not None and tssql is not None:
            self._parser = Parser()
            self._parser.language = Language(tssql.language())

    def scan(self) -> list[Finding]:
        """Scan the SQL file and return findings."""
        if self._parser is None:
            return []

        try:
            source = self.file_path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            return []

        self._source_lines = source.splitlines()
        self._source_bytes = source.encode("utf-8")
        tree = self._parser.parse(self._source_bytes)
        self._visit_tree(tree.root_node)
        return self.findings

    def _visit_tree(self, node: Node) -> None:
        """Recursively visit the AST."""
        # Check for column definitions in CREATE TABLE
        if node.type == "column_definition":
            self._check_column_definition(node)

        # Check for ALTER TABLE ADD COLUMN
        elif node.type == "alter_table_statement":
            self._check_alter_table(node)

        for child in node.children:
            self._visit_tree(child)

    def _check_column_definition(self, node: Node) -> None:
        """Check a column_definition node for CNPJ numeric type."""
        info = _extract_column_info(node, self._source_bytes)
        if not info:
            return

        column_name = info["name"]
        column_type = info["type"]

        if _is_cnpj_column_name(column_name) and _is_numeric_sql_type(column_type):
            line = node.start_point[0] + 1  # Convert to 1-based
            column = node.start_point[1] + 1

            if self.respect_suppression:
                if _get_suppression_comment(self._source_lines, line - 1):
                    return

            # Determine rule ID based on type
            type_lower = column_type.lower()
            if type_lower in ("bigint", "bigserial"):
                rule_id = "SQL-CNPJ-BIGINT"
            elif type_lower in ("integer", "int", "smallint"):
                rule_id = "SQL-CNPJ-INTEGER"
            elif type_lower in ("numeric", "decimal", "number"):
                rule_id = "SQL-CNPJ-NUMERIC"
            else:
                rule_id = "SQL-CNPJ-NUMERIC"

            snippet = _get_code_snippet(self.file_path, line)
            finding = Finding(
                file=self.file_path,
                line=line,
                column=column,
                severity=Severity.ERROR,
                message=f"Column '{column_name}' uses numeric type {column_type}",
                rule_id=rule_id,
                suggestion="Use VARCHAR(18) or CHAR(14) instead",
                suppressed=False,
                code_snippet=snippet,
            )
            self.findings.append(finding)

    def _check_alter_table(self, node: Node) -> None:
        """Check ALTER TABLE ADD COLUMN statements."""
        # Look for ADD COLUMN clauses
        for child in node.children:
            if child.type == "add_column_clause":
                # The column definition should be a child
                for grandchild in child.children:
                    if grandchild.type == "column_definition":
                        self._check_column_definition(grandchild)


def scan_sql_file(file_path: Path, respect_suppression: bool = True) -> list[Finding]:
    """Scan a SQL file for CNPJ-as-numeric issues.

    Args:
        file_path: Path to the SQL file
        respect_suppression: Whether to respect -- radar-cnpj: ignore comments

    Returns:
        List of findings
    """
    detector = SQLDetector(file_path, respect_suppression=respect_suppression)
    return detector.scan()