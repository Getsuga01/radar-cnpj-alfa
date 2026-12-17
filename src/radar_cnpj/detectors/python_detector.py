"""Python detector using AST to find CNPJ treated as numeric."""

import ast
import linecache
from pathlib import Path

from radar_cnpj.models import Finding, Severity

# CNPJ-related variable name patterns
CNPJ_NAME_PATTERNS = {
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

# Numeric type names that are problematic for CNPJ
NUMERIC_TYPE_NAMES = {
    "int",
    "float",
    "BigInteger",
    "Numeric",
    "Decimal",
    "BIGINT",
    "INTEGER",
    "SMALLINT",
    "DECIMAL",
    "NUMERIC",
    "NUMBER",
}

# SQLAlchemy column types that are problematic
SQLALCHEMY_NUMERIC_TYPES = {
    "BigInteger",
    "Numeric",
    "DECIMAL",
    "Integer",
    "SmallInteger",
}


def _is_cnpj_name(name: str) -> bool:
    """Check if a variable/parameter name is CNPJ-related."""
    name_lower = name.lower()
    return any(pattern in name_lower for pattern in CNPJ_NAME_PATTERNS)


def _is_numeric_type(annotation: ast.AST) -> str | None:
    """Check if an annotation is a problematic numeric type.

    Returns the matched type name if found, None otherwise.
    """
    if isinstance(annotation, ast.Name):
        if annotation.id in NUMERIC_TYPE_NAMES:
            return annotation.id
    elif isinstance(annotation, ast.Attribute):
        # Handle things like sqlalchemy.BigInteger
        if annotation.attr in NUMERIC_TYPE_NAMES:
            return annotation.attr
    elif isinstance(annotation, ast.Subscript):
        # Handle things like Numeric(14, 2) or Decimal(14)
        return _is_numeric_type(annotation.value)
    return None


def _is_sqlalchemy_column_call(node: ast.Call) -> str | None:
    """Check if a call is a SQLAlchemy Column with numeric type.

    Returns the matched numeric type name if found, None otherwise.
    """
    # Check if it's Column(...)
    if not isinstance(node.func, ast.Name) or node.func.id != "Column":
        return None

    # Check positional args
    for arg in node.args:
        if isinstance(arg, ast.Name) and arg.id in SQLALCHEMY_NUMERIC_TYPES:
            return arg.id
        if isinstance(arg, ast.Call) and isinstance(arg.func, ast.Name):
            if arg.func.id in SQLALCHEMY_NUMERIC_TYPES:
                return arg.func.id

    # Check keyword args
    for kw in node.keywords:
        if kw.arg == "type_" and isinstance(kw.value, ast.Name):
            if kw.value.id in SQLALCHEMY_NUMERIC_TYPES:
                return kw.value.id

    return None


def _get_suppression_comment(lines: list[str], line_idx: int) -> bool:
    """Check if line has suppression comment."""
    # Check current line only
    if line_idx < len(lines):
        line = lines[line_idx]
        if "# radar-cnpj: ignore" in line:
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


class ParentTrackingVisitor(ast.NodeVisitor):
    """AST visitor that tracks parent nodes."""

    def __init__(self):
        self.parent_map: dict[ast.AST, ast.AST] = {}

    def visit(self, node: ast.AST) -> None:
        for child in ast.iter_child_nodes(node):
            self.parent_map[child] = node
            self.visit(child)


class PythonDetector(ast.NodeVisitor):
    """AST visitor to detect CNPJ-as-numeric issues in Python files."""

    def __init__(self, file_path: Path, respect_suppression: bool = True):
        self.file_path = file_path
        self.respect_suppression = respect_suppression
        self.findings: list[Finding] = []
        self._source_lines: list[str] = []
        self._current_class: str | None = None
        self._parent_map: dict[ast.AST, ast.AST] = {}

    def scan(self) -> list[Finding]:
        """Scan the file and return findings."""
        try:
            source = self.file_path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            return []

        self._source_lines = source.splitlines()
        tree = ast.parse(source, filename=str(self.file_path))

        # Build parent map
        parent_visitor = ParentTrackingVisitor()
        parent_visitor.visit(tree)
        self._parent_map = parent_visitor.parent_map

        self.visit(tree)
        return self.findings

    def _get_parent(self, node: ast.AST) -> ast.AST | None:
        """Get parent of a node."""
        return self._parent_map.get(node)

    def visit_ClassDef(self, node: ast.ClassDef) -> None:
        old_class = self._current_class
        self._current_class = node.name
        self.generic_visit(node)
        self._current_class = old_class

    def visit_FunctionDef(self, node: ast.FunctionDef) -> None:
        # Check function parameters
        for arg in node.args.args:
            if _is_cnpj_name(arg.arg):
                type_name = _is_numeric_type(arg.annotation) if arg.annotation else None
                if type_name:
                    self._add_finding(
                        line=arg.lineno,
                        column=arg.col_offset,
                        rule_id=f"PY-CNPJ-{type_name.upper()}-ANNOTATION",
                        message=f"CNPJ parameter annotated as {type_name}",
                        suggestion="Change to str or String(18)",
                        severity=Severity.ERROR,
                        node=arg,
                    )
        self.generic_visit(node)

    def visit_AsyncFunctionDef(self, node: ast.AsyncFunctionDef) -> None:
        self.visit_FunctionDef(node)

    def visit_AnnAssign(self, node: ast.AnnAssign) -> None:
        # Check annotated assignments: cnpj: int = 0
        if isinstance(node.target, ast.Name) and _is_cnpj_name(node.target.id):
            type_name = _is_numeric_type(node.annotation)
            if type_name:
                self._add_finding(
                    line=node.lineno,
                    column=node.col_offset,
                    rule_id=f"PY-CNPJ-{type_name.upper()}-ANNOTATION",
                    message=f"CNPJ variable annotated as {type_name}",
                    suggestion="Change to str or String(18)",
                    severity=Severity.ERROR,
                    node=node,
                )
        self.generic_visit(node)

    def visit_Assign(self, node: ast.Assign) -> None:
        # Check assignments: cnpj = 12345678000199
        for target in node.targets:
            if isinstance(target, ast.Name) and _is_cnpj_name(target.id):
                # Check if assigned a numeric literal
                if isinstance(node.value, ast.Constant):
                    if isinstance(node.value.value, (int, float)):
                        # Check if it looks like a CNPJ (14 digits for int)
                        if isinstance(node.value.value, int) and 10**13 <= node.value.value < 10**14:
                            self._add_finding(
                                line=node.lineno,
                                column=node.col_offset,
                                rule_id="PY-CNPJ-INT-ASSIGNMENT",
                                message="CNPJ assigned as integer literal",
                                suggestion='Use string literal: cnpj = "11222333000181"',
                                severity=Severity.WARNING,
                                node=node,
                            )
                        elif isinstance(node.value.value, float):
                            self._add_finding(
                                line=node.lineno,
                                column=node.col_offset,
                                rule_id="PY-CNPJ-FLOAT-ASSIGNMENT",
                                message="CNPJ assigned as float literal",
                                suggestion='Use string literal: cnpj = "11222333000181"',
                                severity=Severity.WARNING,
                                node=node,
                            )
                # Check if assigned a SQLAlchemy Column - handle here, not in visit_Call
                elif isinstance(node.value, ast.Call):
                    sqlalchemy_type = _is_sqlalchemy_column_call(node.value)
                    if sqlalchemy_type:
                        self._add_finding(
                            line=node.value.lineno,
                            column=node.value.col_offset,
                            rule_id=f"PY-CNPJ-SQLALCHEMY-{sqlalchemy_type.upper()}",
                            message=f"SQLAlchemy Column for CNPJ uses {sqlalchemy_type}",
                            suggestion="Use String(18) instead",
                            severity=Severity.ERROR,
                            node=node.value,
                        )
        self.generic_visit(node)

    def visit_Call(self, node: ast.Call) -> None:
        # Check standalone SQLAlchemy Column calls (not in assignment) - only for module-level calls
        # Skip if this call is already handled as part of an assignment
        parent = self._get_parent(node)
        if parent and isinstance(parent, ast.Assign):
            return  # Already handled in visit_Assign

        sqlalchemy_type = _is_sqlalchemy_column_call(node)
        if sqlalchemy_type:
            # Try to find the column name from parent assignment
            if parent and isinstance(parent, ast.Assign):
                for target in parent.targets:
                    if isinstance(target, ast.Name) and _is_cnpj_name(target.id):
                        self._add_finding(
                            line=node.lineno,
                            column=node.col_offset,
                            rule_id=f"PY-CNPJ-SQLALCHEMY-{sqlalchemy_type.upper()}",
                            message=f"SQLAlchemy Column for CNPJ uses {sqlalchemy_type}",
                            suggestion="Use String(18) instead",
                            severity=Severity.ERROR,
                            node=node,
                        )
                        break
        self.generic_visit(node)

    def _add_finding(
        self,
        line: int,
        column: int,
        rule_id: str,
        message: str,
        suggestion: str,
        severity: Severity,
        node: ast.AST,
    ) -> None:
        """Add a finding if not suppressed."""
        if self.respect_suppression:
            line_idx = line - 1
            if _get_suppression_comment(self._source_lines, line_idx):
                return

        snippet = _get_code_snippet(self.file_path, line)
        finding = Finding(
            file=self.file_path,
            line=line,
            column=column + 1,  # Convert to 1-based
            severity=severity,
            message=message,
            rule_id=rule_id,
            suggestion=suggestion,
            suppressed=False,
            code_snippet=snippet,
        )
        self.findings.append(finding)


def scan_python_file(file_path: Path, respect_suppression: bool = True) -> list[Finding]:
    """Scan a Python file for CNPJ-as-numeric issues.

    Args:
        file_path: Path to the Python file
        respect_suppression: Whether to respect # radar-cnpj: ignore comments

    Returns:
        List of findings
    """
    detector = PythonDetector(file_path, respect_suppression=respect_suppression)
    return detector.scan()