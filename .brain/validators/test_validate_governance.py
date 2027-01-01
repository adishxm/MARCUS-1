#!/usr/bin/env python3
"""Isolated unittest regression suite for MARCUS-1 static governance validator.

Copies required repository files into a temporary directory per test so actual
repository files are NEVER modified or corrupted.

Run with an interpreter that has jsonschema installed:
    python -m unittest discover -s .brain/validators -p "test_*.py" -v
"""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from typing import Any
from unittest import mock

REPO_ROOT = Path(__file__).resolve().parents[2]
VALIDATOR_DIR = Path(__file__).resolve().parent
VALIDATOR_SCRIPT = VALIDATOR_DIR / "validate_governance.py"

sys.path.insert(0, str(VALIDATOR_DIR))
import validate_governance as vg  # noqa: E402


def _make_fixture(tmp_dir: Path) -> Path:
    """Copy minimal governance snapshot into tmp_dir without touching repo."""
    for rel in vg.REQUIRED_ROOT_FILES:
        src = REPO_ROOT / rel
        if src.is_file():
            shutil.copy2(src, tmp_dir / rel)
    brain_dst = tmp_dir / ".brain"
    brain_dst.mkdir(parents=True, exist_ok=True)
    for rel in vg.REQUIRED_BRAIN_DOCS:
        shutil.copy2(REPO_ROOT / ".brain" / rel, brain_dst / rel)
    for sub in ("schemas", "templates", "phases"):
        shutil.copytree(REPO_ROOT / ".brain" / sub, brain_dst / sub)
    for sub in vg.OPERATIONAL_RECORD_DIRS:
        (brain_dst / sub).mkdir(exist_ok=True)
    return tmp_dir


def _read_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def _write_json(path: Path, data: Any) -> None:
    path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")


def _run_validator(root: Path, check_git: bool = False) -> dict[str, Any]:
    return vg.GovernanceValidator(root, check_git=check_git).run()


def _error_codes(report: dict[str, Any]) -> set[str]:
    return {f["code"] for f in report["findings"] if f["severity"] == "ERROR"}


def _make_valid_evidence(
    ev_id: str = "EV-001",
    status: str = "verified",
    verified_at: str = "2027-01-01T01:00:00Z",
    associated_refs: list[str] | None = None,
) -> dict[str, Any]:
    ev: dict[str, Any] = {
        "schema_version": "1.0.0",
        "record_type": "evidence",
        "id": ev_id,
        "associated_refs": associated_refs if associated_refs is not None else ["P07"],
        "evidence_type": "command_output",
        "execution_command": "python --version",
        "environment": {
            "os": "Windows 11",
            "python_executable": "python",
            "python_version": "3.10.11",
        },
        "timestamp": "2027-01-01T00:00:00Z",
        "result": {"outcome": "pass", "summary": "ok"},
        "artifacts": [],
        "verification_status": status,
    }
    if status == "verified":
        ev["verified_by"] = "independent-reviewer"
        ev["verified_at"] = verified_at
    return ev


def _make_valid_experiment(exp_id: str = "EXP-001", phase_id: str = "P07") -> dict[str, Any]:
    tpl = _read_json(REPO_ROOT / ".brain" / "templates" / "experiment.template.json")
    tpl["id"] = exp_id
    tpl["title"] = "Sample linked experiment"
    tpl["phase_id"] = phase_id
    tpl["hypothesis"] = {
        "hypothesis_id": "HYP-001",
        "statement": "Sample falsifiable prediction.",
        "success_criteria": "Lower held-out BPB than baseline.",
    }
    tpl["research_question"] = "RQ1"
    tpl["baseline_ref"] = "baseline-0"
    tpl["candidate_description"] = "candidate-0"
    tpl["model_config"] = {"config_path": "configs/sample.yaml"}
    tpl["resource_budget"]["early_termination_conditions"] = ["NaN loss"]
    tpl["notes"] = "Isolated test fixture."
    return tpl


def _make_valid_review(
    rev_id: str = "REV-001",
    verdict: str = "pass",
    supporting_evidence_ids: list[str] | None = None,
    git_commit: str = "8bc1fae",
) -> dict[str, Any]:
    return {
        "schema_version": "1.0.0",
        "record_type": "review",
        "id": rev_id,
        "reviewer": {"identity_or_role": "owner-reviewer", "kind": "human_owner"},
        "independent_review": {"is_independent": True, "declaration": "Independent audit."},
        "reviewed_revision": {"git_commit": git_commit},
        "verification_methods": ["unit_test_replay"],
        "findings": [],
        "supporting_evidence_ids": supporting_evidence_ids if supporting_evidence_ids is not None else ["EV-001"],
        "verdict": verdict,
        "required_corrections": ["fix item"] if verdict in ("changes_requested", "fail") else [],
        "reviewed_at": "2027-01-01T02:00:00Z",
    }


def _complete_phase_dict(p: dict[str, Any], ev_ids: list[str], rev_ids: list[str] | None = None) -> dict[str, Any]:
    p["status"] = "completed"
    p["started_at"] = "2027-01-01T00:00:00Z"
    p["completed_at"] = "2027-01-01T03:00:00Z"
    p["evidence_ids"] = ev_ids
    if rev_ids is not None:
        p["review_ids"] = rev_ids
    for t in p["tasks"]:
        t["status"] = "completed"
    for c in p["completion_conditions"]:
        c["met"] = True
    return p


class TestGovernanceValidatorBaseline(unittest.TestCase):
    """Tests against unmodified isolated snapshot and live repo."""

    def test_01_live_repo_passes(self) -> None:
        report = vg.GovernanceValidator(REPO_ROOT, check_git=True).run()
        self.assertTrue(report["passed"], report["findings"])
        self.assertEqual(report["exit_code"], 0)
        self.assertEqual(report["stats"]["phases_loaded"], 60)
        self.assertEqual(report["stats"]["schemas_loaded"], 8)
        self.assertEqual(report["stats"]["policies_verified"], 9)

    def test_02_isolated_fixture_passes_without_git(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = _make_fixture(Path(td))
            report = _run_validator(root, check_git=False)
            self.assertTrue(report["passed"], report["findings"])
            self.assertTrue(any(f["code"] == "GIT_UNAVAILABLE" for f in report["findings"]))

    def test_03_cli_help_exits_0(self) -> None:
        proc = subprocess.run(
            [sys.executable, str(VALIDATOR_SCRIPT), "--help"],
            capture_output=True,
            text=True,
        )
        self.assertEqual(proc.returncode, 0)
        self.assertIn("--json", proc.stdout)
        self.assertIn("--verbose", proc.stdout)

    def test_04_cli_json_output_valid(self) -> None:
        proc = subprocess.run(
            [sys.executable, str(VALIDATOR_SCRIPT), "--json"],
            capture_output=True,
            text=True,
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)
        payload = json.loads(proc.stdout)
        self.assertTrue(payload["passed"])
        self.assertEqual(payload["exit_code"], 0)
        self.assertIn("stats", payload)
        self.assertIn("findings", payload)

    def test_05_cli_verbose_output_contains_stats(self) -> None:
        proc = subprocess.run(
            [sys.executable, str(VALIDATOR_SCRIPT), "--verbose"],
            capture_output=True,
            text=True,
        )
        self.assertEqual(proc.returncode, 0)
        self.assertIn("DAG edges:", proc.stdout)
        self.assertIn("Critical path to P42", proc.stdout)
        self.assertIn("Critical path to P56", proc.stdout)

    def test_06_cli_bad_repo_root_exits_2(self) -> None:
        proc = subprocess.run(
            [sys.executable, str(VALIDATOR_SCRIPT), "--repo-root", str(REPO_ROOT / "nonexistent_dir_xyz")],
            capture_output=True,
            text=True,
        )
        self.assertEqual(proc.returncode, 2)

    def test_07_cli_failure_exits_1(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = _make_fixture(Path(td))
            (root / "AGENTS.md").unlink()
            proc = subprocess.run(
                [sys.executable, str(VALIDATOR_SCRIPT), "--repo-root", str(root), "--skip-git"],
                capture_output=True,
                text=True,
            )
            self.assertEqual(proc.returncode, 1)


class TestStructureAndFiles(unittest.TestCase):
    def test_08_missing_agents_md(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = _make_fixture(Path(td))
            (root / "AGENTS.md").unlink()
            self.assertIn("MISSING_ROOT_FILE", _error_codes(_run_validator(root)))

    def test_09_missing_constitution(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = _make_fixture(Path(td))
            (root / ".brain/CONSTITUTION.md").unlink()
            self.assertIn("MISSING_GOVERNANCE_DOC", _error_codes(_run_validator(root)))

    def test_10_missing_roadmap(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = _make_fixture(Path(td))
            (root / ".brain/ROADMAP.md").unlink()
            self.assertIn("MISSING_GOVERNANCE_DOC", _error_codes(_run_validator(root)))

    def test_11_missing_schema_file(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = _make_fixture(Path(td))
            (root / ".brain/schemas/model.schema.json").unlink()
            self.assertIn("MISSING_SCHEMA", _error_codes(_run_validator(root)))

    def test_12_missing_template_file(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = _make_fixture(Path(td))
            (root / ".brain/templates/dataset.template.json").unlink()
            self.assertIn("MISSING_TEMPLATE", _error_codes(_run_validator(root)))

    def test_13_missing_template_readme(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = _make_fixture(Path(td))
            (root / ".brain/templates/README.md").unlink()
            self.assertIn("MISSING_TEMPLATE_README", _error_codes(_run_validator(root)))

    def test_14_missing_phase_file_breaks_count(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = _make_fixture(Path(td))
            (root / ".brain/phases/P59.json").unlink()
            codes = _error_codes(_run_validator(root))
            self.assertIn("PHASE_COUNT_MISMATCH", codes)
            self.assertIn("MISSING_PHASE_RECORDS", codes)

    def test_15_extra_phase_file_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = _make_fixture(Path(td))
            p59 = _read_json(root / ".brain/phases/P59.json")
            p59["id"] = "P60"
            _write_json(root / ".brain/phases/P60.json", p59)
            codes = _error_codes(_run_validator(root))
            self.assertIn("PHASE_COUNT_MISMATCH", codes)
            self.assertIn("UNEXPECTED_PHASE_RECORDS", codes)

    def test_16_filename_id_mismatch_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = _make_fixture(Path(td))
            path = root / ".brain/phases/P12.json"
            p = _read_json(path)
            p["id"] = "P13"
            _write_json(path, p)
            codes = _error_codes(_run_validator(root))
            self.assertIn("FILENAME_ID_MISMATCH", codes)
            self.assertIn("DUPLICATE_PHASE_ID", codes)


class TestJsonAndSchemas(unittest.TestCase):
    def test_17_malformed_json_in_phase(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = _make_fixture(Path(td))
            (root / ".brain/phases/P10.json").write_text("{broken json", encoding="utf-8")
            self.assertIn("MALFORMED_JSON", _error_codes(_run_validator(root)))

    def test_18_duplicate_json_key_in_phase(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = _make_fixture(Path(td))
            (root / ".brain/phases/P10.json").write_text('{"id": "P10", "id": "P10"}', encoding="utf-8")
            self.assertIn("DUPLICATE_JSON_KEY", _error_codes(_run_validator(root)))

    def test_19_duplicate_json_key_in_schema(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = _make_fixture(Path(td))
            (root / ".brain/schemas/decision.schema.json").write_text(
                '{"$schema": "https://json-schema.org/draft/2020-12/schema", "type": "object", "type": "object"}',
                encoding="utf-8",
            )
            self.assertIn("DUPLICATE_JSON_KEY", _error_codes(_run_validator(root)))

    def test_20_duplicate_json_key_in_template(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = _make_fixture(Path(td))
            (root / ".brain/templates/decision.template.json").write_text(
                '{"id": "ADR-000", "id": "ADR-000"}',
                encoding="utf-8",
            )
            self.assertIn("DUPLICATE_JSON_KEY", _error_codes(_run_validator(root)))

    def test_21_invalid_metaschema_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = _make_fixture(Path(td))
            _write_json(
                root / ".brain/schemas/decision.schema.json",
                {
                    "$schema": "https://json-schema.org/draft/2020-12/schema",
                    "type": "not_a_real_json_type",
                },
            )
            self.assertIn("INVALID_METASCHEMA", _error_codes(_run_validator(root)))

    def test_22_schema_unknown_property_in_phase(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = _make_fixture(Path(td))
            path = root / ".brain/phases/P10.json"
            p = _read_json(path)
            p["unexpected_field"] = "nope"
            _write_json(path, p)
            self.assertIn("PHASE_SCHEMA_ERROR", _error_codes(_run_validator(root)))

    def test_23_unsupported_phase_schema_version(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = _make_fixture(Path(td))
            path = root / ".brain/phases/P10.json"
            p = _read_json(path)
            p["schema_version"] = "9.9.9"
            _write_json(path, p)
            self.assertIn("UNSUPPORTED_SCHEMA_VERSION", _error_codes(_run_validator(root)))

    def test_24_unsupported_template_schema_version(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = _make_fixture(Path(td))
            path = root / ".brain/templates/model.template.json"
            t = _read_json(path)
            t["schema_version"] = "2.0.0"
            _write_json(path, t)
            self.assertIn("UNSUPPORTED_SCHEMA_VERSION", _error_codes(_run_validator(root)))

    def test_25_invalid_template_substitution_fails(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = _make_fixture(Path(td))
            path = root / ".brain/templates/review.template.json"
            t = _read_json(path)
            t["reviewed_revision"]["git_commit"] = "not-a-hex-sha!"
            _write_json(path, t)
            self.assertIn("TEMPLATE_SUBSTITUTION_SCHEMA_ERROR", _error_codes(_run_validator(root)))

    def test_26_leftover_angle_placeholder_in_substituted_template(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = _make_fixture(Path(td))
            path = root / ".brain/templates/evidence.template.json"
            t = _read_json(path)
            t["execution_command"] = "<REPLACE_UNKNOWN_MARKER>"
            _write_json(path, t)
            self.assertIn("LEFT_OVER_TEMPLATE_PLACEHOLDER", _error_codes(_run_validator(root)))

    def test_27_template_schema_violation_direct(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = _make_fixture(Path(td))
            path = root / ".brain/templates/phase.template.json"
            t = _read_json(path)
            t["release_tier"] = "INVALID"
            _write_json(path, t)
            self.assertIn("TEMPLATE_SCHEMA_ERROR", _error_codes(_run_validator(root)))


class TestDependencyGraph(unittest.TestCase):
    def test_28_cycle_in_mandatory_deps_detected(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = _make_fixture(Path(td))
            path = root / ".brain/phases/P12.json"
            p = _read_json(path)
            p["dependencies"].append("P14")
            _write_json(path, p)
            self.assertIn("CIRCULAR_DEPENDENCY", _error_codes(_run_validator(root)))

    def test_29_self_dependency_detected(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = _make_fixture(Path(td))
            path = root / ".brain/phases/P12.json"
            p = _read_json(path)
            p["dependencies"].append("P12")
            _write_json(path, p)
            self.assertIn("SELF_DEPENDENCY", _error_codes(_run_validator(root)))

    def test_30_missing_mandatory_dependency_detected(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = _make_fixture(Path(td))
            path = root / ".brain/phases/P12.json"
            p = _read_json(path)
            p["dependencies"].append("P99")
            _write_json(path, p)
            self.assertIn("MISSING_DEPENDENCY", _error_codes(_run_validator(root)))

    def test_31_missing_optional_dependency_detected(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = _make_fixture(Path(td))
            path = root / ".brain/phases/P12.json"
            p = _read_json(path)
            p["optional_dependencies"].append("P98")
            _write_json(path, p)
            self.assertIn("MISSING_OPTIONAL_DEPENDENCY", _error_codes(_run_validator(root)))

    def test_32_mandatory_optional_overlap_detected(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = _make_fixture(Path(td))
            path = root / ".brain/phases/P12.json"
            p = _read_json(path)
            p["optional_dependencies"].append("P02")
            _write_json(path, p)
            self.assertIn("DEPENDENCY_OVERLAP", _error_codes(_run_validator(root)))

    def test_33_optional_cycle_detected(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = _make_fixture(Path(td))
            path = root / ".brain/phases/P06.json"
            p = _read_json(path)
            p["optional_dependencies"].append("P56")
            _write_json(path, p)
            self.assertIn("OPTIONAL_CIRCULAR_DEPENDENCY", _error_codes(_run_validator(root)))

    def test_34_opt_phase_blocking_p42_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = _make_fixture(Path(td))
            path = root / ".brain/phases/P41.json"
            p = _read_json(path)
            p["dependencies"].append("P29")  # OPT
            _write_json(path, p)
            self.assertIn("OPTIONAL_BLOCKS_CORE_GATE", _error_codes(_run_validator(root)))

    def test_35_fut_phase_blocking_p56_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = _make_fixture(Path(td))
            path = root / ".brain/phases/P55.json"
            p = _read_json(path)
            p["dependencies"].append("P53")  # FUT
            _write_json(path, p)
            self.assertIn("OPTIONAL_BLOCKS_CORE_GATE", _error_codes(_run_validator(root)))

    def test_36_duplicate_dependency_entry_detected(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = _make_fixture(Path(td))
            path = root / ".brain/phases/P12.json"
            p = _read_json(path)
            p["dependencies"].append("P02")
            _write_json(path, p)
            codes = _error_codes(_run_validator(root))
            self.assertIn("DUPLICATE_DEPENDENCY", codes)
            self.assertIn("PHASE_SCHEMA_ERROR", codes)

    def test_37_kahns_unit_algorithm_order_and_cycle(self) -> None:
        order, cycles = vg.kahns_topological_sort(["A", "B", "C"], {"A": ["B"], "B": ["C"]})
        self.assertEqual(order, ["A", "B", "C"])
        self.assertEqual(cycles, [])
        order2, cycles2 = vg.kahns_topological_sort(["A", "B", "C"], {"A": ["B"], "B": ["C"], "C": ["A"]})
        self.assertEqual(order2, [])
        self.assertEqual(cycles2, ["A", "B", "C"])

    def test_38_longest_chain_unit(self) -> None:
        chain = vg.longest_chain(["A", "B", "C", "D"], {"B": ["A"], "C": ["B"], "D": ["A", "C"]})
        self.assertEqual(chain, ["A", "B", "C", "D"])


class TestRoadmapTraceability(unittest.TestCase):
    def test_39_release_tier_mismatch_detected(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = _make_fixture(Path(td))
            path = root / ".brain/phases/P09.json"
            p = _read_json(path)
            p["release_tier"] = "CORE"
            _write_json(path, p)
            self.assertIn("RELEASE_TIER_MISMATCH", _error_codes(_run_validator(root)))

    def test_40_invalid_release_tier_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = _make_fixture(Path(td))
            path = root / ".brain/phases/P09.json"
            p = _read_json(path)
            p["release_tier"] = "MAJOR"
            _write_json(path, p)
            codes = _error_codes(_run_validator(root))
            self.assertIn("PHASE_SCHEMA_ERROR", codes)
            self.assertIn("RELEASE_TIER_MISMATCH", codes)

    def test_41_feature_mapping_mismatch_detected(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = _make_fixture(Path(td))
            path = root / ".brain/phases/P21.json"
            p = _read_json(path)
            p["feature_ids"] = []
            _write_json(path, p)
            codes = _error_codes(_run_validator(root))
            self.assertIn("FEATURE_MAPPING_MISMATCH", codes)

    def test_41b_missing_json_feature_when_all_refs_removed(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = _make_fixture(Path(td))
            path = root / ".brain/phases/P29.json"
            p = _read_json(path)
            p["feature_ids"] = []
            _write_json(path, p)
            codes = _error_codes(_run_validator(root))
            self.assertIn("FEATURE_MAPPING_MISMATCH", codes)
            self.assertIn("MISSING_JSON_FEATURE", codes)

    def test_42_rq_mapping_mismatch_detected(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = _make_fixture(Path(td))
            path = root / ".brain/phases/P42.json"
            p = _read_json(path)
            p["rq_ids"] = []
            _write_json(path, p)
            self.assertIn("RQ_MAPPING_MISMATCH", _error_codes(_run_validator(root)))

    def test_43_roadmap_mandatory_dep_mismatch(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = _make_fixture(Path(td))
            path = root / ".brain/phases/P14.json"
            p = _read_json(path)
            p["dependencies"] = ["P12"]  # roadmap says P13
            _write_json(path, p)
            self.assertIn("MANDATORY_DEP_MISMATCH", _error_codes(_run_validator(root)))

    def test_44_roadmap_optional_dep_mismatch(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = _make_fixture(Path(td))
            path = root / ".brain/phases/P11.json"
            p = _read_json(path)
            p["optional_dependencies"] = []  # roadmap says P10
            _write_json(path, p)
            self.assertIn("OPTIONAL_DEP_MISMATCH", _error_codes(_run_validator(root)))


class TestCompletionAndTimestamps(unittest.TestCase):
    def test_45_completed_phase_missing_evidence_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = _make_fixture(Path(td))
            path = root / ".brain/phases/P12.json"
            p = _complete_phase_dict(_read_json(path), ev_ids=[])
            _write_json(path, p)
            self.assertIn("MISSING_COMPLETION_EVIDENCE", _error_codes(_run_validator(root)))

    def test_46_completed_phase_missing_backing_evidence_file(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = _make_fixture(Path(td))
            path = root / ".brain/phases/P12.json"
            p = _complete_phase_dict(_read_json(path), ev_ids=["EV-999"])
            _write_json(path, p)
            self.assertIn("MISSING_EVIDENCE_REF", _error_codes(_run_validator(root)))

    def test_47_completed_phase_template_does_not_count_as_evidence(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = _make_fixture(Path(td))
            path = root / ".brain/phases/P12.json"
            p = _complete_phase_dict(_read_json(path), ev_ids=["EV-000"])
            _write_json(path, p)
            self.assertIn("MISSING_EVIDENCE_REF", _error_codes(_run_validator(root)))

    def test_48_completed_phase_draft_evidence_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = _make_fixture(Path(td))
            _write_json(
                root / ".brain/evidence/EV-001.json",
                _make_valid_evidence("EV-001", status="draft", associated_refs=["P12"]),
            )
            path = root / ".brain/phases/P12.json"
            p = _complete_phase_dict(_read_json(path), ev_ids=["EV-001"])
            _write_json(path, p)
            self.assertIn("UNVERIFIED_COMPLETION_EVIDENCE", _error_codes(_run_validator(root)))

    def test_49_completed_phase_requiring_review_missing_review(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = _make_fixture(Path(td))
            _write_json(root / ".brain/evidence/EV-001.json", _make_valid_evidence("EV-001", status="verified"))
            path = root / ".brain/phases/P07.json"
            p = _complete_phase_dict(_read_json(path), ev_ids=["EV-001"], rev_ids=[])
            _write_json(path, p)
            self.assertIn("MISSING_COMPLETION_REVIEW", _error_codes(_run_validator(root)))

    def test_50_completed_phase_non_passing_review_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = _make_fixture(Path(td))
            _write_json(root / ".brain/evidence/EV-001.json", _make_valid_evidence("EV-001", status="verified"))
            _write_json(root / ".brain/reviews/REV-001.json", _make_valid_review("REV-001", verdict="changes_requested"))
            path = root / ".brain/phases/P07.json"
            p = _complete_phase_dict(_read_json(path), ev_ids=["EV-001"], rev_ids=["REV-001"])
            _write_json(path, p)
            self.assertIn("NON_PASSING_REVIEW_REF", _error_codes(_run_validator(root)))

    def test_51_completed_phase_with_valid_evidence_and_review_passes(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = _make_fixture(Path(td))
            _write_json(root / ".brain/evidence/EV-001.json", _make_valid_evidence("EV-001", status="verified"))
            _write_json(root / ".brain/reviews/REV-001.json", _make_valid_review("REV-001", verdict="pass"))
            path = root / ".brain/phases/P07.json"
            p = _complete_phase_dict(_read_json(path), ev_ids=["EV-001"], rev_ids=["REV-001"])
            _write_json(path, p)
            report = _run_validator(root)
            self.assertTrue(report["passed"], report["findings"])

    def test_52_historical_completion_cannot_claim_verified(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = _make_fixture(Path(td))
            path = root / ".brain/phases/P00.json"
            p = _read_json(path)
            p["historical_completion"]["evidence_verified"] = True
            _write_json(path, p)
            codes = _error_codes(_run_validator(root))
            self.assertIn("HISTORICAL_CLAIM_MISMARKED", codes)
            self.assertIn("PHASE_SCHEMA_ERROR", codes)

    def test_53_planned_phase_with_completed_task_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = _make_fixture(Path(td))
            path = root / ".brain/phases/P20.json"
            p = _read_json(path)
            p["tasks"][0]["status"] = "completed"
            _write_json(path, p)
            self.assertIn("PLANNED_PHASE_HAS_COMPLETED_TASK", _error_codes(_run_validator(root)))

    def test_54_invalid_calendar_date_feb30_rejected(self) -> None:
        self.assertIsNone(vg.parse_rfc3339_strict("2027-02-30T00:00:00Z"))
        self.assertIsNone(vg.parse_rfc3339_strict("2027-02-29T00:00:00Z"))  # non-leap
        self.assertIsNotNone(vg.parse_rfc3339_strict("2028-02-29T00:00:00Z"))  # leap
        with tempfile.TemporaryDirectory() as td:
            root = _make_fixture(Path(td))
            path = root / ".brain/phases/P12.json"
            p = _read_json(path)
            p["started_at"] = "2027-02-30T10:00:00Z"
            _write_json(path, p)
            self.assertIn("INVALID_TIMESTAMP", _error_codes(_run_validator(root)))

    def test_55_reversed_timestamps_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = _make_fixture(Path(td))
            _write_json(root / ".brain/evidence/EV-001.json", _make_valid_evidence("EV-001", status="verified"))
            path = root / ".brain/phases/P12.json"
            p = _complete_phase_dict(_read_json(path), ev_ids=["EV-001"])
            p["started_at"] = "2027-01-02T00:00:00Z"
            p["completed_at"] = "2027-01-01T00:00:00Z"
            _write_json(path, p)
            self.assertIn("REVERSED_TIMESTAMPS", _error_codes(_run_validator(root)))

    def test_56_reversed_evidence_verified_at_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = _make_fixture(Path(td))
            ev = _make_valid_evidence("EV-001", status="verified", verified_at="2026-12-31T23:00:00Z")
            _write_json(root / ".brain/evidence/EV-001.json", ev)
            self.assertIn("REVERSED_TIMESTAMPS", _error_codes(_run_validator(root)))

    def test_57_placeholder_leak_in_phase_record_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = _make_fixture(Path(td))
            path = root / ".brain/phases/P15.json"
            p = _read_json(path)
            p["notes"] = "REPLACE: fill this later"
            _write_json(path, p)
            self.assertIn("PLACEHOLDER_LEAK", _error_codes(_run_validator(root)))

    def test_58_placeholder_leak_in_operational_evidence_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = _make_fixture(Path(td))
            ev = _make_valid_evidence("EV-001", status="recorded")
            ev["notes"] = "<REPLACE_RFC3339_TIMESTAMP>"
            _write_json(root / ".brain/evidence/EV-001.json", ev)
            self.assertIn("PLACEHOLDER_LEAK", _error_codes(_run_validator(root)))

    def test_59_duplicate_task_id_within_phase_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = _make_fixture(Path(td))
            path = root / ".brain/phases/P15.json"
            p = _read_json(path)
            p["tasks"].append(dict(p["tasks"][0]))
            _write_json(path, p)
            self.assertIn("DUPLICATE_TASK_ID", _error_codes(_run_validator(root)))


class TestGovernanceAndHygiene(unittest.TestCase):
    def test_60_missing_policy_identifier_detected(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = _make_fixture(Path(td))
            cp = root / ".brain/CONSTITUTION.md"
            cp.write_text(cp.read_text(encoding="utf-8").replace("Policy #9", "Rule X"), encoding="utf-8")
            self.assertIn("MISSING_POLICY_ID", _error_codes(_run_validator(root)))

    def test_61_status_header_drift_detected(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = _make_fixture(Path(td))
            pp = root / ".brain/PROJECT.md"
            pp.write_text(pp.read_text(encoding="utf-8").replace("ACTIVE — RATIFIED BY PROJECT OWNER", "DRAFT"), encoding="utf-8")
            self.assertIn("STATUS_HEADER_DRIFT", _error_codes(_run_validator(root)))

    def test_62_missing_git_commit_detected_in_temp_git_repo(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = _make_fixture(Path(td))
            subprocess.run(["git", "init", "-q"], cwd=root, check=True)
            subprocess.run(["git", "config", "user.email", "test@example.invalid"], cwd=root, check=True)
            subprocess.run(["git", "config", "user.name", "Test"], cwd=root, check=True)
            subprocess.run(["git", "add", "README.md"], cwd=root, check=True)
            subprocess.run(["git", "commit", "-q", "-m", "init"], cwd=root, check=True)
            report = _run_validator(root, check_git=True)
            self.assertIn("MISSING_GIT_COMMIT", _error_codes(report))

    def test_63_tracked_model_weight_detected_without_touching_file(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = _make_fixture(Path(td))
            subprocess.run(["git", "init", "-q"], cwd=root, check=True)
            subprocess.run(["git", "config", "user.email", "test@example.invalid"], cwd=root, check=True)
            subprocess.run(["git", "config", "user.name", "Test"], cwd=root, check=True)
            wt = root / "model.pt"
            wt.write_bytes(b"fake")
            subprocess.run(["git", "add", "-f", "model.pt"], cwd=root, check=True)
            report = _run_validator(root, check_git=True)
            self.assertIn("TRACKED_SENSITIVE_OR_BINARY_ARTIFACT", _error_codes(report))
            self.assertTrue(wt.is_file())  # validator must never delete files

    def test_64_tracked_secret_redacted_in_report(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = _make_fixture(Path(td))
            subprocess.run(["git", "init", "-q"], cwd=root, check=True)
            fake_secret = "hf_" + ("A" * 24)
            sf = root / "notes.md"
            sf.write_text(f"leak={fake_secret}\n", encoding="utf-8")
            subprocess.run(["git", "add", "-f", "notes.md"], cwd=root, check=True)
            report = _run_validator(root, check_git=True)
            self.assertIn("SECRET_PATTERN_DETECTED", _error_codes(report))
            self.assertNotIn(fake_secret, json.dumps(report))


class TestCompletionIntegrityR1(unittest.TestCase):
    """Regression tests for TASK-007-R1 evidence verification & association fixes."""

    def test_r1_01_verified_evidence_associated_with_p07_passes(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = _make_fixture(Path(td))
            _write_json(root / ".brain/evidence/EV-001.json", _make_valid_evidence("EV-001", "verified", associated_refs=["P07"]))
            _write_json(root / ".brain/reviews/REV-001.json", _make_valid_review("REV-001", "pass", ["EV-001"]))
            path = root / ".brain/phases/P07.json"
            _write_json(path, _complete_phase_dict(_read_json(path), ["EV-001"], ["REV-001"]))
            report = _run_validator(root)
            self.assertTrue(report["passed"], report["findings"])

    def test_r1_02_verified_p59_evidence_claimed_by_p07_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = _make_fixture(Path(td))
            _write_json(root / ".brain/evidence/EV-001.json", _make_valid_evidence("EV-001", "verified", associated_refs=["P59"]))
            _write_json(root / ".brain/reviews/REV-001.json", _make_valid_review("REV-001", "pass", ["EV-001"]))
            path = root / ".brain/phases/P07.json"
            _write_json(path, _complete_phase_dict(_read_json(path), ["EV-001"], ["REV-001"]))
            codes = _error_codes(_run_validator(root))
            self.assertIn("UNRELATED_EVIDENCE_REF", codes)
            self.assertIn("UNRELATED_REVIEW_EVIDENCE_REF", codes)

    def test_r1_03_shared_verified_evidence_passes(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = _make_fixture(Path(td))
            _write_json(root / ".brain/evidence/EV-001.json", _make_valid_evidence("EV-001", "verified", associated_refs=["P07", "P12"]))
            _write_json(root / ".brain/reviews/REV-001.json", _make_valid_review("REV-001", "pass", ["EV-001"]))
            p07 = root / ".brain/phases/P07.json"
            p12 = root / ".brain/phases/P12.json"
            _write_json(p07, _complete_phase_dict(_read_json(p07), ["EV-001"], ["REV-001"]))
            _write_json(p12, _complete_phase_dict(_read_json(p12), ["EV-001"]))
            report = _run_validator(root)
            self.assertTrue(report["passed"], report["findings"])

    def test_r1_04_completed_phase_recorded_evidence_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = _make_fixture(Path(td))
            _write_json(root / ".brain/evidence/EV-001.json", _make_valid_evidence("EV-001", "recorded", associated_refs=["P12"]))
            path = root / ".brain/phases/P12.json"
            _write_json(path, _complete_phase_dict(_read_json(path), ["EV-001"]))
            self.assertIn("UNVERIFIED_COMPLETION_EVIDENCE", _error_codes(_run_validator(root)))

    def test_r1_05_completed_phase_draft_evidence_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = _make_fixture(Path(td))
            _write_json(root / ".brain/evidence/EV-001.json", _make_valid_evidence("EV-001", "draft", associated_refs=["P12"]))
            path = root / ".brain/phases/P12.json"
            _write_json(path, _complete_phase_dict(_read_json(path), ["EV-001"]))
            self.assertIn("UNVERIFIED_COMPLETION_EVIDENCE", _error_codes(_run_validator(root)))

    def test_r1_06_completed_phase_disputed_evidence_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = _make_fixture(Path(td))
            _write_json(root / ".brain/evidence/EV-001.json", _make_valid_evidence("EV-001", "disputed", associated_refs=["P12"]))
            path = root / ".brain/phases/P12.json"
            _write_json(path, _complete_phase_dict(_read_json(path), ["EV-001"]))
            self.assertIn("UNVERIFIED_COMPLETION_EVIDENCE", _error_codes(_run_validator(root)))

    def test_r1_07_completed_phase_invalidated_evidence_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = _make_fixture(Path(td))
            _write_json(root / ".brain/evidence/EV-001.json", _make_valid_evidence("EV-001", "invalidated", associated_refs=["P12"]))
            path = root / ".brain/phases/P12.json"
            _write_json(path, _complete_phase_dict(_read_json(path), ["EV-001"]))
            self.assertIn("UNVERIFIED_COMPLETION_EVIDENCE", _error_codes(_run_validator(root)))

    def test_r1_08_completed_phase_missing_evidence_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = _make_fixture(Path(td))
            path = root / ".brain/phases/P12.json"
            _write_json(path, _complete_phase_dict(_read_json(path), ["EV-404"]))
            self.assertIn("MISSING_EVIDENCE_REF", _error_codes(_run_validator(root)))

    def test_r1_09_review_missing_supporting_evidence_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = _make_fixture(Path(td))
            _write_json(root / ".brain/evidence/EV-001.json", _make_valid_evidence("EV-001", "verified", associated_refs=["P07"]))
            _write_json(root / ".brain/reviews/REV-001.json", _make_valid_review("REV-001", "pass", ["EV-404"]))
            path = root / ".brain/phases/P07.json"
            _write_json(path, _complete_phase_dict(_read_json(path), ["EV-001"], ["REV-001"]))
            self.assertIn("MISSING_REVIEW_EVIDENCE_REF", _error_codes(_run_validator(root)))

    def test_r1_10_completed_phase_review_unrelated_supporting_evidence_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = _make_fixture(Path(td))
            _write_json(root / ".brain/evidence/EV-001.json", _make_valid_evidence("EV-001", "verified", associated_refs=["P07"]))
            _write_json(root / ".brain/evidence/EV-002.json", _make_valid_evidence("EV-002", "verified", associated_refs=["P59"]))
            _write_json(root / ".brain/reviews/REV-001.json", _make_valid_review("REV-001", "pass", ["EV-002"]))
            path = root / ".brain/phases/P07.json"
            _write_json(path, _complete_phase_dict(_read_json(path), ["EV-001"], ["REV-001"]))
            self.assertIn("UNRELATED_REVIEW_EVIDENCE_REF", _error_codes(_run_validator(root)))

    def test_r1_11_completed_phase_review_unverified_supporting_evidence_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = _make_fixture(Path(td))
            _write_json(root / ".brain/evidence/EV-001.json", _make_valid_evidence("EV-001", "verified", associated_refs=["P07"]))
            _write_json(root / ".brain/evidence/EV-002.json", _make_valid_evidence("EV-002", "recorded", associated_refs=["P07"]))
            _write_json(root / ".brain/reviews/REV-001.json", _make_valid_review("REV-001", "pass", ["EV-002"]))
            path = root / ".brain/phases/P07.json"
            _write_json(path, _complete_phase_dict(_read_json(path), ["EV-001"], ["REV-001"]))
            self.assertIn("UNVERIFIED_REVIEW_EVIDENCE_REF", _error_codes(_run_validator(root)))

    def test_r1_12_valid_independent_review_passes(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = _make_fixture(Path(td))
            _write_json(root / ".brain/evidence/EV-001.json", _make_valid_evidence("EV-001", "verified", associated_refs=["P07"]))
            rev = _make_valid_review("REV-001", "pass", ["EV-001"])
            rev["reviewer"] = {"identity_or_role": "separate-reviewer-agent", "kind": "separate_agent"}
            _write_json(root / ".brain/reviews/REV-001.json", rev)
            path = root / ".brain/phases/P07.json"
            _write_json(path, _complete_phase_dict(_read_json(path), ["EV-001"], ["REV-001"]))
            report = _run_validator(root)
            self.assertTrue(report["passed"], report["findings"])

    def test_r1_13_multiple_evidence_refs_one_invalid_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = _make_fixture(Path(td))
            _write_json(root / ".brain/evidence/EV-001.json", _make_valid_evidence("EV-001", "verified", associated_refs=["P12"]))
            _write_json(root / ".brain/evidence/EV-002.json", _make_valid_evidence("EV-002", "recorded", associated_refs=["P12"]))
            path = root / ".brain/phases/P12.json"
            _write_json(path, _complete_phase_dict(_read_json(path), ["EV-001", "EV-002"]))
            self.assertIn("UNVERIFIED_COMPLETION_EVIDENCE", _error_codes(_run_validator(root)))

    def test_r1_14_multiple_evidence_refs_all_valid_passes(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = _make_fixture(Path(td))
            _write_json(root / ".brain/evidence/EV-001.json", _make_valid_evidence("EV-001", "verified", associated_refs=["P12"]))
            _write_json(root / ".brain/evidence/EV-002.json", _make_valid_evidence("EV-002", "verified", associated_refs=["P12"]))
            path = root / ".brain/phases/P12.json"
            _write_json(path, _complete_phase_dict(_read_json(path), ["EV-001", "EV-002"]))
            report = _run_validator(root)
            self.assertTrue(report["passed"], report["findings"])

    def test_r1_15_incomplete_phase_with_recorded_evidence_passes(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = _make_fixture(Path(td))
            _write_json(root / ".brain/evidence/EV-001.json", _make_valid_evidence("EV-001", "recorded", associated_refs=["P07"]))
            path = root / ".brain/phases/P07.json"
            p = _read_json(path)
            p["status"] = "active"
            p["evidence_ids"] = ["EV-001"]
            _write_json(path, p)
            report = _run_validator(root)
            self.assertTrue(report["passed"], report["findings"])

    def test_r1_16_historical_phase_without_verified_completion_passes(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = _make_fixture(Path(td))
            p00 = _read_json(root / ".brain/phases/P00.json")
            self.assertEqual(p00["status"], "historically_reported_completed")
            self.assertFalse(p00["historical_completion"]["evidence_verified"])
            report = _run_validator(root)
            self.assertTrue(report["passed"], report["findings"])

    def test_r1_17_linked_experiment_evidence_associated_passes(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = _make_fixture(Path(td))
            _write_json(root / ".brain/experiments/EXP-001.json", _make_valid_experiment("EXP-001", phase_id="P07"))
            _write_json(root / ".brain/evidence/EV-001.json", _make_valid_evidence("EV-001", "verified", associated_refs=["EXP-001"]))
            _write_json(root / ".brain/reviews/REV-001.json", _make_valid_review("REV-001", "pass", ["EV-001"]))
            path = root / ".brain/phases/P07.json"
            _write_json(path, _complete_phase_dict(_read_json(path), ["EV-001"], ["REV-001"]))
            report = _run_validator(root)
            self.assertTrue(report["passed"], report["findings"])

    def test_r1_18_linked_experiment_wrong_phase_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = _make_fixture(Path(td))
            _write_json(root / ".brain/experiments/EXP-001.json", _make_valid_experiment("EXP-001", phase_id="P59"))
            _write_json(root / ".brain/evidence/EV-001.json", _make_valid_evidence("EV-001", "verified", associated_refs=["EXP-001"]))
            _write_json(root / ".brain/reviews/REV-001.json", _make_valid_review("REV-001", "pass", ["EV-001"]))
            path = root / ".brain/phases/P07.json"
            _write_json(path, _complete_phase_dict(_read_json(path), ["EV-001"], ["REV-001"]))
            codes = _error_codes(_run_validator(root))
            self.assertIn("UNRELATED_EVIDENCE_REF", codes)
            self.assertIn("UNRELATED_REVIEW_EVIDENCE_REF", codes)


class TestReviewRevisionIntegrityR2(unittest.TestCase):
    """Regression tests for TASK-007-R2 reviewed_revision.git_commit verification."""

    @staticmethod
    def _init_temp_git(root: Path) -> tuple[str, str, str]:
        """Initialize temp Git repo with 2 commits and 1 standalone blob; strip fixture task SHAs."""
        for p in (root / ".brain/phases").glob("P*.json"):
            data = _read_json(p)
            changed = False
            for task in data.get("tasks", []):
                if isinstance(task, dict) and "commit_sha" in task:
                    del task["commit_sha"]
                    changed = True
            if changed:
                _write_json(p, data)

        subprocess.run(["git", "init", "-q"], cwd=root, check=True)
        subprocess.run(["git", "config", "user.email", "test@example.invalid"], cwd=root, check=True)
        subprocess.run(["git", "config", "user.name", "Test"], cwd=root, check=True)
        subprocess.run(["git", "add", "README.md"], cwd=root, check=True)
        subprocess.run(["git", "commit", "-q", "-m", "historical commit"], cwd=root, check=True)
        hist_full = subprocess.run(
            ["git", "rev-parse", "HEAD"], cwd=root, check=True, capture_output=True, text=True
        ).stdout.strip()

        subprocess.run(["git", "add", "AGENTS.md"], cwd=root, check=True)
        subprocess.run(["git", "commit", "-q", "-m", "second commit"], cwd=root, check=True)
        head_full = subprocess.run(
            ["git", "rev-parse", "HEAD"], cwd=root, check=True, capture_output=True, text=True
        ).stdout.strip()

        blob_file = root / "sample_blob.txt"
        blob_file.write_text("blob payload\n", encoding="utf-8")
        blob_sha = subprocess.run(
            ["git", "hash-object", "-w", "sample_blob.txt"],
            cwd=root,
            check=True,
            capture_output=True,
            text=True,
        ).stdout.strip()
        blob_file.unlink()
        return hist_full, head_full, blob_sha

    def test_r2_01_existing_short_commit_sha_passes(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = _make_fixture(Path(td))
            _, head_full, _ = self._init_temp_git(root)
            _write_json(root / ".brain/evidence/EV-001.json", _make_valid_evidence("EV-001", "verified", associated_refs=["P07"]))
            _write_json(root / ".brain/reviews/REV-001.json", _make_valid_review("REV-001", "pass", ["EV-001"], git_commit=head_full[:7]))
            report = _run_validator(root, check_git=True)
            self.assertTrue(report["passed"], report["findings"])
            self.assertEqual(report["stats"]["review_commit_refs_checked"], 1)

    def test_r2_02_existing_full_commit_sha_passes(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = _make_fixture(Path(td))
            _, head_full, _ = self._init_temp_git(root)
            _write_json(root / ".brain/evidence/EV-001.json", _make_valid_evidence("EV-001", "verified", associated_refs=["P07"]))
            _write_json(root / ".brain/reviews/REV-001.json", _make_valid_review("REV-001", "pass", ["EV-001"], git_commit=head_full))
            report = _run_validator(root, check_git=True)
            self.assertTrue(report["passed"], report["findings"])

    def test_r2_03_nonexistent_hex_sha_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = _make_fixture(Path(td))
            self._init_temp_git(root)
            _write_json(root / ".brain/evidence/EV-001.json", _make_valid_evidence("EV-001", "verified", associated_refs=["P07"]))
            _write_json(root / ".brain/reviews/REV-001.json", _make_valid_review("REV-001", "pass", ["EV-001"], git_commit="deadbeef1234567890abcdef1234567890abcdef"))
            self.assertIn("MISSING_REVIEW_GIT_COMMIT", _error_codes(_run_validator(root, check_git=True)))

    def test_r2_04_all_zero_full_sha_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = _make_fixture(Path(td))
            self._init_temp_git(root)
            _write_json(root / ".brain/evidence/EV-001.json", _make_valid_evidence("EV-001", "verified", associated_refs=["P07"]))
            _write_json(root / ".brain/reviews/REV-001.json", _make_valid_review("REV-001", "pass", ["EV-001"], git_commit="0" * 40))
            report = _run_validator(root, check_git=True)
            errs = [f for f in report["findings"] if f["code"] == "MISSING_REVIEW_GIT_COMMIT"]
            self.assertTrue(errs, report["findings"])
            self.assertIn("all-zero placeholder", errs[0]["message"])

    def test_r2_05_all_zero_short_sha_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = _make_fixture(Path(td))
            self._init_temp_git(root)
            _write_json(root / ".brain/evidence/EV-001.json", _make_valid_evidence("EV-001", "verified", associated_refs=["P07"]))
            _write_json(root / ".brain/reviews/REV-001.json", _make_valid_review("REV-001", "pass", ["EV-001"], git_commit="0" * 7))
            self.assertIn("MISSING_REVIEW_GIT_COMMIT", _error_codes(_run_validator(root, check_git=True)))

    def test_r2_06_git_blob_referenced_as_commit_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = _make_fixture(Path(td))
            _, _, blob_sha = self._init_temp_git(root)
            _write_json(root / ".brain/evidence/EV-001.json", _make_valid_evidence("EV-001", "verified", associated_refs=["P07"]))
            _write_json(root / ".brain/reviews/REV-001.json", _make_valid_review("REV-001", "pass", ["EV-001"], git_commit=blob_sha))
            report = _run_validator(root, check_git=True)
            errs = [f for f in report["findings"] if f["code"] == "MISSING_REVIEW_GIT_COMMIT"]
            self.assertTrue(errs, report["findings"])
            self.assertIn("blob", errs[0]["message"])

    def test_r2_07_ambiguous_abbreviated_sha_rejected(self) -> None:
        fake_proc = subprocess.CompletedProcess(
            args=["git"],
            returncode=128,
            stdout="",
            stderr="error: short object ID 1234567 is ambiguous\n",
        )
        with mock.patch.object(vg.subprocess, "run", return_value=fake_proc):
            ok, reason = vg.verify_git_commit(REPO_ROOT, "1234567")
        self.assertFalse(ok)
        self.assertIn("ambiguous", reason)

    def test_r2_08_valid_historical_commit_not_head_passes(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = _make_fixture(Path(td))
            hist_full, head_full, _ = self._init_temp_git(root)
            self.assertNotEqual(hist_full, head_full)
            _write_json(root / ".brain/evidence/EV-001.json", _make_valid_evidence("EV-001", "verified", associated_refs=["P07"]))
            _write_json(root / ".brain/reviews/REV-001.json", _make_valid_review("REV-001", "pass", ["EV-001"], git_commit=hist_full[:7]))
            report = _run_validator(root, check_git=True)
            self.assertTrue(report["passed"], report["findings"])

    def test_r2_09_skip_git_discloses_skipped_review_verification(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = _make_fixture(Path(td))
            _write_json(root / ".brain/evidence/EV-001.json", _make_valid_evidence("EV-001", "verified", associated_refs=["P07"]))
            _write_json(root / ".brain/reviews/REV-001.json", _make_valid_review("REV-001", "pass", ["EV-001"], git_commit="0" * 40))
            report = _run_validator(root, check_git=False)
            self.assertTrue(report["passed"], report["findings"])
            warns = [f for f in report["findings"] if f["code"] == "GIT_UNAVAILABLE"]
            self.assertTrue(warns)
            self.assertIn("reviewed_revision.git_commit", warns[0]["message"])

    def test_r2_10_completed_phase_referencing_invalid_review_revision_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = _make_fixture(Path(td))
            self._init_temp_git(root)
            _write_json(root / ".brain/evidence/EV-001.json", _make_valid_evidence("EV-001", "verified", associated_refs=["P07"]))
            _write_json(root / ".brain/reviews/REV-001.json", _make_valid_review("REV-001", "pass", ["EV-001"], git_commit="0" * 40))
            p07 = root / ".brain/phases/P07.json"
            _write_json(p07, _complete_phase_dict(_read_json(p07), ["EV-001"], ["REV-001"]))
            report = _run_validator(root, check_git=True)
            self.assertFalse(report["passed"])
            self.assertIn("MISSING_REVIEW_GIT_COMMIT", _error_codes(report))


if __name__ == "__main__":
    unittest.main()
