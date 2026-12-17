"""Tests for metrics and evaluation."""

import tempfile
from pathlib import Path

import pytest

from radar_cnpj.metrics import create_ground_truth_template, evaluate_scanner


class TestMetrics:
    """Test evaluation metrics."""

    def test_precision_recall_calculation(self) -> None:
        """Test basic precision/recall/F1 calculation."""
        # Create a simple ground truth and scan that matches
        with tempfile.TemporaryDirectory() as tmpdir:
            tmpdir = Path(tmpdir)

            # Create test file
            test_file = tmpdir / "test.py"
            test_file.write_text("cnpj: int = 0")

            # Create ground truth
            gt_file = tmpdir / "ground_truth.json"
            gt_file.write_text('[{"file": "test.py", "line": 1, "rule_id": "PY-CNPJ-INT-ANNOTATION"}]')

            # Evaluate
            metrics = evaluate_scanner(gt_file, tmpdir)
            assert metrics["precision"] == 1.0
            assert metrics["recall"] == 1.0
            assert metrics["f1"] == 1.0
            assert metrics["tp"] == 1
            assert metrics["fp"] == 0
            assert metrics["fn"] == 0

    def test_false_positive(self) -> None:
        """Test false positive detection."""
        with tempfile.TemporaryDirectory() as tmpdir:
            tmpdir = Path(tmpdir)

            # Create test file with issue
            test_file = tmpdir / "test.py"
            test_file.write_text("cnpj: int = 0")

            # Create ground truth with different line (FP)
            gt_file = tmpdir / "ground_truth.json"
            gt_file.write_text('[{"file": "test.py", "line": 999, "rule_id": "PY-CNPJ-INT-ANNOTATION"}]')

            # Evaluate - scanner finds line 1, GT expects line 999
            metrics = evaluate_scanner(gt_file, tmpdir)
            assert metrics["precision"] == 0.0  # FP
            assert metrics["recall"] == 0.0    # FN (GT not found)
            assert metrics["fp"] == 1
            assert metrics["fn"] == 1

    def test_false_negative(self) -> None:
        """Test false negative detection."""
        with tempfile.TemporaryDirectory() as tmpdir:
            tmpdir = Path(tmpdir)

            # Create test file WITHOUT issue
            test_file = tmpdir / "test.py"
            test_file.write_text("cnpj: str = ''")

            # Create ground truth expecting issue
            gt_file = tmpdir / "ground_truth.json"
            gt_file.write_text('[{"file": "test.py", "line": 1, "rule_id": "PY-CNPJ-INT-ANNOTATION"}]')

            # Evaluate - scanner finds nothing, GT expects issue
            metrics = evaluate_scanner(gt_file, tmpdir)
            assert metrics["precision"] == 0.0
            assert metrics["recall"] == 0.0
            assert metrics["tp"] == 0
            assert metrics["fp"] == 0
            assert metrics["fn"] == 1

    def test_partial_match(self) -> None:
        """Test partial match with multiple findings."""
        with tempfile.TemporaryDirectory() as tmpdir:
            tmpdir = Path(tmpdir)

            # Create test file with 2 issues
            test_file = tmpdir / "test.py"
            test_file.write_text("cnpj: int = 0\ncpf: int = 0")

            # Create ground truth with only 1 issue
            gt_file = tmpdir / "ground_truth.json"
            gt_file.write_text('[{"file": "test.py", "line": 1, "rule_id": "PY-CNPJ-INT-ANNOTATION"}]')

            # Evaluate
            metrics = evaluate_scanner(gt_file, tmpdir)
            assert metrics["tp"] == 1
            assert metrics["fp"] == 1  # Second finding is FP
            assert metrics["fn"] == 0
            assert metrics["precision"] == 0.5
            assert metrics["recall"] == 1.0

    def test_create_ground_truth_template(self) -> None:
        """Test ground truth template creation."""
        with tempfile.TemporaryDirectory() as tmpdir:
            tmpdir = Path(tmpdir)

            # Create test file
            test_file = tmpdir / "test.py"
            test_file.write_text("cnpj: int = 0")

            # Create template
            output_file = tmpdir / "template.json"
            create_ground_truth_template(tmpdir, output_file)

            # Verify template
            import json
            with open(output_file) as f:
                template = json.load(f)

            assert len(template) == 1
            assert template[0]["file"] == "test.py"
            assert template[0]["line"] == 1
            assert template[0]["rule_id"] == "PY-CNPJ-INT-ANNOTATION"

    def test_fixture_evaluation(self) -> None:
        """Test evaluation on the fixture repo."""
        gt_file = Path("tests/fixtures/evaluation/ground_truth.json")
        scan_root = Path("tests/fixtures/repo_sample")

        metrics = evaluate_scanner(gt_file, scan_root)

        # Should have reasonable metrics
        assert metrics["ground_truth_count"] == 10
        assert metrics["total_findings"] >= 8
        assert 0 <= metrics["precision"] <= 1
        assert 0 <= metrics["recall"] <= 1
        assert 0 <= metrics["f1"] <= 1


if __name__ == "__main__":
    pytest.main([__file__, "-v"])