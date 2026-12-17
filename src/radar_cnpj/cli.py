"""CLI entry point for Radar CNPJ Alfa."""

import sys
from pathlib import Path

import click
from rich.console import Console

from radar_cnpj import __version__
from radar_cnpj.models import OutputFormat

console = Console()


@click.group(invoke_without_command=True)
@click.version_option(version=__version__, prog_name="radar-cnpj")
@click.pass_context
def main(ctx: click.Context) -> None:
    """Radar CNPJ Alfa - Detect CNPJ treated as numeric in Python, SQL, and CSV files."""
    if ctx.invoked_subcommand is None:
        click.echo(ctx.get_help())


@main.command()
@click.argument(
    "path",
    type=click.Path(exists=True, file_okay=True, dir_okay=True, path_type=Path),
    default=Path("."),
)
@click.option(
    "--format",
    "-f",
    type=click.Choice([f.value for f in OutputFormat], case_sensitive=False),
    default=OutputFormat.RICH.value,
    help="Output format",
)
@click.option(
    "--output",
    "-o",
    type=click.Path(file_okay=True, dir_okay=False, path_type=Path),
    help="Write output to file instead of stdout",
)
@click.option(
    "--exclude",
    "-e",
    multiple=True,
    help="Glob patterns to exclude (e.g., '*/tests/*', '*.generated.py')",
)
@click.option(
    "--no-suppress",
    is_flag=True,
    help="Ignore suppression comments and report all findings",
)
def scan(
    path: Path,
    format: str,
    output: Path | None,
    exclude: tuple[str, ...],
    no_suppress: bool,
) -> None:
    """Scan a file or directory for CNPJ-as-numeric issues."""
    from radar_cnpj.formatters import format_findings
    from radar_cnpj.orchestrator import scan_path

    findings = scan_path(path, exclude_patterns=list(exclude), respect_suppression=not no_suppress)
    formatted = format_findings(findings, OutputFormat(format))

    if output:
        output.write_text(formatted, encoding="utf-8")
        console.print(f"[green]Results written to {output}[/green]")
    else:
        click.echo(formatted)

    # Exit with non-zero if any non-suppressed findings
    if any(not f.suppressed for f in findings):
        sys.exit(1)


@main.command()
@click.argument("cnpj", type=str)
def validate(cnpj: str) -> None:
    """Validate a CNPJ string (supports both old and new alphanumeric formats)."""
    from radar_cnpj.validator import validate_cnpj

    is_valid = validate_cnpj(cnpj)
    if is_valid:
        console.print(f"[green]Valid CNPJ:[/green] {cnpj}")
    else:
        console.print(f"[red]Invalid CNPJ:[/red] {cnpj}")
        sys.exit(1)


@main.command()
@click.argument(
    "ground_truth",
    type=click.Path(exists=True, file_okay=True, dir_okay=False, path_type=Path),
)
@click.argument(
    "scan_root",
    type=click.Path(exists=True, file_okay=False, dir_okay=True, path_type=Path),
)
@click.option(
    "--format",
    "-f",
    type=click.Choice([f.value for f in OutputFormat], case_sensitive=False),
    default=OutputFormat.RICH.value,
    help="Output format for metrics",
)
def evaluate(ground_truth: Path, scan_root: Path, format: str) -> None:
    """Evaluate scanner precision/recall against ground truth dataset."""
    from radar_cnpj.formatters import format_metrics
    from radar_cnpj.metrics import evaluate_scanner

    metrics = evaluate_scanner(ground_truth, scan_root)
    formatted = format_metrics(metrics, OutputFormat(format))
    click.echo(formatted)


if __name__ == "__main__":
    main()