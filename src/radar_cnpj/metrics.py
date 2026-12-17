"""Metrics and evaluation for scanner precision/recall."""

import json
from dataclasses import dataclass
from pathlib import Path

from radar_cnpj.models import Finding
from radar_cnpj.orchestrator import scan_path


@dataclass(frozen=True)
class GroundTruthEntry:
    """Single ground truth entry."""
    file: str
    line: int
    rule_id: str


@dataclass
class EvaluationResult:
    """Evaluation results."""
    precision: float
    recall: float
    f1: float
    tp: int
    fp: int
    fn: int
    total_findings: int
    ground_truth_count: int
    per_rule: dict[str, dict]


def _load_ground_truth(ground_truth_path: Path) -> list[GroundTruthEntry]:
    """Load ground truth from JSON file."""
    with open(ground_truth_path, encoding="utf-8") as f:
        data = json.load(f)

    entries = []
    for item in data:
        entries.append(GroundTruthEntry(
            file=item["file"],
            line=item["line"],
            rule_id=item["rule_id"],
        ))
    return entries


def _match_findings(
    findings: list[Finding],
    ground_truth: list[GroundTruthEntry],
) -> tuple[list[Finding], list[GroundTruthEntry], list[Finding], list[GroundTruthEntry]]:
    """Match findings to ground truth.

    Returns:
        (true_positives, matched_ground_truth, false_positives, false_negatives)
    """
    matched_findings: list[Finding] = []
    matched_gt: list[GroundTruthEntry] = []

    # Try to match each finding to ground truth
    for finding in findings:
        if finding.suppressed:
            continue
        for gt in ground_truth:
            if gt in matched_gt:
                continue
            # Match by file (relative), line, and rule_id
            finding_file = str(finding.file)
            gt_file = gt.file
            # Normalize paths - check if one ends with the other
            file_match = (
                finding_file == gt_file or
                finding_file.endswith(gt_file) or
                gt_file.endswith(finding_file)
            )

            if file_match and finding.line == gt.line and finding.rule_id == gt.rule_id:
                matched_findings.append(finding)
                matched_gt.append(gt)
                break

    # False positives: findings not matched
    false_positives = [f for f in findings if not f.suppressed and f not in matched_findings]

    # False negatives: ground truth not matched
    false_negatives = [gt for gt in ground_truth if gt not in matched_gt]

    return matched_findings, matched_gt, false_positives, false_negatives


def evaluate_scanner(
    ground_truth_path: Path,
    scan_root: Path,
    exclude_patterns: list[str] | None = None,
) -> dict:
    """Evaluate scanner against ground truth.

    Args:
        ground_truth_path: Path to ground truth JSON file
        scan_root: Root directory to scan
        exclude_patterns: Patterns to exclude from scan

    Returns:
        Dictionary with precision, recall, f1, and per-rule metrics
    """
    # Load ground truth
    ground_truth = _load_ground_truth(ground_truth_path)

    # Run scanner
    findings = scan_path(scan_root, exclude_patterns=exclude_patterns)

    # Match findings to ground truth
    tp_findings, tp_gt, fp_findings, fn_gt = _match_findings(findings, ground_truth)

    tp = len(tp_findings)
    fp = len(fp_findings)
    fn = len(fn_gt)

    precision = tp / (tp + fp) if (tp + fp) > 0 else 0.0
    recall = tp / (tp + fn) if (tp + fn) > 0 else 0.0
    f1 = 2 * precision * recall / (precision + recall) if (precision + recall) > 0 else 0.0

    # Per-rule metrics
    per_rule = {}
    all_rules = set(f.rule_id for f in findings if not f.suppressed)
    all_rules.update(gt.rule_id for gt in ground_truth)

    for rule_id in all_rules:
        rule_tp = sum(1 for f in tp_findings if f.rule_id == rule_id)
        rule_fp = sum(1 for f in fp_findings if f.rule_id == rule_id)
        rule_fn = sum(1 for gt in fn_gt if gt.rule_id == rule_id)

        rule_precision = rule_tp / (rule_tp + rule_fp) if (rule_tp + rule_fp) > 0 else 0.0
        rule_recall = rule_tp / (rule_tp + rule_fn) if (rule_tp + rule_fn) > 0 else 0.0
        rule_f1 = 2 * rule_precision * rule_recall / (rule_precision + rule_recall) if (rule_precision + rule_recall) > 0 else 0.0

        per_rule[rule_id] = {
            "precision": rule_precision,
            "recall": rule_recall,
            "f1": rule_f1,
            "tp": rule_tp,
            "fp": rule_fp,
            "fn": rule_fn,
        }

    return {
        "precision": precision,
        "recall": recall,
        "f1": f1,
        "tp": tp,
        "fp": fp,
        "fn": fn,
        "total_findings": len([f for f in findings if not f.suppressed]),
        "ground_truth_count": len(ground_truth),
        "per_rule": per_rule,
    }


def create_ground_truth_template(
    scan_root: Path,
    output_path: Path,
    exclude_patterns: list[str] | None = None,
) -> None:
    """Create a ground truth template by running scanner and saving results."""
    findings = scan_path(scan_root, exclude_patterns=exclude_patterns)

    template = []
    for f in findings:
        if f.suppressed:
            continue
        # Store relative path
        try:
            rel_file = f.file.relative_to(scan_root)
        except ValueError:
            rel_file = f.file
        template.append({
            "file": str(rel_file),
            "line": f.line,
            "rule_id": f.rule_id,
        })

    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(template, f, indent=2, ensure_ascii=False)