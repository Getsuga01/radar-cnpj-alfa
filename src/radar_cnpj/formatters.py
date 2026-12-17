"""Formatters for scan findings output."""

import json
from pathlib import Path

from rich.console import Console
from rich.table import Table

from radar_cnpj.models import Finding, OutputFormat, Severity

console = Console()


def format_findings(
    findings: list[Finding],
    format: OutputFormat,
) -> str:
    """Format findings according to the specified output format."""
    if format == OutputFormat.RICH:
        return _format_rich(findings)
    elif format == OutputFormat.JSON:
        return _format_json(findings)
    elif format == OutputFormat.MARKDOWN:
        return _format_markdown(findings)
    elif format == OutputFormat.SARIF:
        return _format_sarif(findings)
    else:
        raise ValueError(f"Unknown output format: {format}")


def _format_rich(findings: list[Finding]) -> str:
    """Format findings as a Rich table (printed to console)."""
    if not findings:
        return ""

    table = Table(show_header=True, header_style="bold")
    table.add_column("File", style="cyan", no_wrap=True)
    table.add_column("Line", justify="right", style="yellow")
    table.add_column("Col", justify="right", style="yellow")
    table.add_column("Severity", style="red")
    table.add_column("Rule ID", style="magenta")
    table.add_column("Message")

    for finding in findings:
        if finding.suppressed:
            continue
        severity_style = {
            Severity.ERROR: "red",
            Severity.WARNING: "yellow",
            Severity.INFO: "blue",
        }.get(finding.severity, "white")

        table.add_row(
            str(finding.file),
            str(finding.line),
            str(finding.column),
            f"[{severity_style}]{finding.severity.value}[/{severity_style}]",
            finding.rule_id,
            finding.message,
        )

    # Capture table output
    with console.capture() as capture:
        console.print(table)
    return capture.get()


def _format_json(findings: list[Finding]) -> str:
    """Format findings as JSON."""
    data = [f.to_dict() for f in findings]
    return json.dumps(data, indent=2, ensure_ascii=False)


def _format_markdown(findings: list[Finding]) -> str:
    """Format findings as Markdown."""
    if not findings:
        return "# No findings\n"

    lines = ["# CNPJ-as-Numeric Findings\n"]

    # Group by file
    by_file: dict[Path, list[Finding]] = {}
    for f in findings:
        if f.suppressed:
            continue
        if f.file not in by_file:
            by_file[f.file] = []
        by_file[f.file].append(f)

    for file_path, file_findings in sorted(by_file.items()):
        lines.append(f"## {file_path}\n")
        lines.append("| Line | Col | Severity | Rule ID | Message | Suggestion |")
        lines.append("|------|-----|----------|---------|---------|------------|")
        for f in file_findings:
            lines.append(
                f"| {f.line} | {f.column} | {f.severity.value} | "
                f"{f.rule_id} | {f.message} | {f.suggestion} |"
            )
        lines.append("")

    return "\n".join(lines)


def _format_sarif(findings: list[Finding]) -> str:
    """Format findings as SARIF 2.1.0."""
    import json

    # Filter out suppressed findings for SARIF
    active_findings = [f for f in findings if not f.suppressed]

    sarif = {
        "version": "2.1.0",
        "$schema": "https://json.schemastore.org/sarif-2.1.0.json",
        "runs": [
            {
                "tool": {
                    "driver": {
                        "name": "radar-cnpj-alfa",
                        "version": "0.1.0",
                        "informationUri": "https://github.com/Klebito/radar-cnpj-alfa",
                        "rules": _get_sarif_rules(active_findings),
                    }
                },
                "results": [f.to_sarif_result() for f in active_findings],
            }
        ],
    }

    return json.dumps(sarif, indent=2, ensure_ascii=False)


def _get_sarif_rules(findings: list[Finding]) -> list[dict]:
    """Generate SARIF rule descriptors from findings."""
    rules: dict[str, dict] = {}
    for f in findings:
        if f.rule_id not in rules:
            severity_map = {
                Severity.ERROR: "error",
                Severity.WARNING: "warning",
                Severity.INFO: "note",
            }
            rules[f.rule_id] = {
                "id": f.rule_id,
                "name": f.rule_id,
                "shortDescription": {"text": f.message},
                "fullDescription": {"text": f.suggestion},
                "defaultConfiguration": {
                    "level": severity_map.get(f.severity, "warning")
                },
            }
    return list(rules.values())


def format_metrics(metrics: dict, format: OutputFormat) -> str:
    """Format evaluation metrics."""
    if format == OutputFormat.RICH:
        return _format_metrics_rich(metrics)
    elif format == OutputFormat.JSON:
        return json.dumps(metrics, indent=2)
    elif format == OutputFormat.MARKDOWN:
        return _format_metrics_markdown(metrics)
    else:
        return json.dumps(metrics, indent=2)


def _format_metrics_rich(metrics: dict) -> str:
    """Format metrics as Rich table."""
    table = Table(title="Scanner Evaluation Metrics", show_header=True)
    table.add_column("Metric", style="cyan")
    table.add_column("Value", style="green")

    table.add_row("Precision", f"{metrics.get('precision', 0):.2%}")
    table.add_row("Recall", f"{metrics.get('recall', 0):.2%}")
    table.add_row("F1 Score", f"{metrics.get('f1', 0):.2%}")
    table.add_row("True Positives", str(metrics.get("tp", 0)))
    table.add_row("False Positives", str(metrics.get("fp", 0)))
    table.add_row("False Negatives", str(metrics.get("fn", 0)))
    table.add_row("Total Findings", str(metrics.get("total_findings", 0)))
    table.add_row("Ground Truth Count", str(metrics.get("ground_truth_count", 0)))

    with console.capture() as capture:
        console.print(table)
    return capture.get()


def _format_metrics_markdown(metrics: dict) -> str:
    """Format metrics as Markdown."""
    lines = [
        "# Scanner Evaluation Metrics\n",
        "| Metric | Value |",
        "|--------|-------|",
        f"| Precision | {metrics.get('precision', 0):.2%} |",
        f"| Recall | {metrics.get('recall', 0):.2%} |",
        f"| F1 Score | {metrics.get('f1', 0):.2%} |",
        f"| True Positives | {metrics.get('tp', 0)} |",
        f"| False Positives | {metrics.get('fp', 0)} |",
        f"| False Negatives | {metrics.get('fn', 0)} |",
        f"| Total Findings | {metrics.get('total_findings', 0)} |",
        f"| Ground Truth Count | {metrics.get('ground_truth_count', 0)} |",
    ]
    return "\n".join(lines)