#!/usr/bin/env python3
"""Isolated unittest regression suite for MARCUS-1 static governance validator.

Copies required repository files into a temporary directory per test so actual
repository files are NEVER modified or corrupted.

Run with an interpreter that has jsonschema installed:
    python -m unittest discover -s .brain/validators -p "test_*.py" -v
"""

from __future__ import annotations

import hashlib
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
        src_dir = REPO_ROOT / ".brain" / sub
        dst_dir = brain_dst / sub
        dst_dir.mkdir(exist_ok=True)
        if src_dir.is_dir():
            for rec in sorted(src_dir.glob("*.json")):
                shutil.copy2(rec, dst_dir / rec.name)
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
    ev_id: str = "EV-9001",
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


def _make_valid_experiment(exp_id: str = "EXP-9001", phase_id: str = "P07") -> dict[str, Any]:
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
    rev_id: str = "REV-9001",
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
        "supporting_evidence_ids": supporting_evidence_ids if supporting_evidence_ids is not None else ["EV-9001"],
        "verdict": verdict,
        "required_corrections": ["fix item"] if verdict in ("changes_requested", "fail") else [],
        "reviewed_at": "2027-01-01T02:00:00Z",
    }


def _allocate_synthetic_ids(
    directory: Path,
    prefix: str,
    count: int,
    start: int = 9001,
    reserved: set[str] | None = None,
) -> list[str]:
    """Allocate `count` deterministic, collision-free IDs unused in `directory`."""
    used: set[str] = set(reserved or ())
    if directory.is_dir():
        for rec in sorted(directory.glob("*.json")):
            used.add(rec.stem)
            try:
                data = _read_json(rec)
            except (OSError, json.JSONDecodeError):
                continue
            if isinstance(data, dict) and isinstance(data.get("id"), str):
                used.add(data["id"])
    allocated: list[str] = []
    num = start
    while len(allocated) < count:
        candidate = f"{prefix}-{num}"
        if candidate not in used:
            allocated.append(candidate)
            used.add(candidate)
        num += 1
    return allocated


def _make_active_phase_dict(
    p: dict[str, Any],
    ev_ids: list[str] | None = None,
    rev_ids: list[str] | None = None,
) -> dict[str, Any]:
    """Normalize any copied phase record into a valid synthetic `active` phase."""
    out = json.loads(json.dumps(p))
    out["status"] = "active"
    out.pop("completed_at", None)
    out.pop("historical_completion", None)
    if ev_ids is not None:
        out["evidence_ids"] = list(ev_ids)
    if rev_ids is not None:
        out["review_ids"] = list(rev_ids)
    else:
        out.pop("review_ids", None)
    for c in out.get("completion_conditions", []):
        if isinstance(c, dict):
            c["met"] = False
    return out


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
                root / ".brain/evidence/EV-9001.json",
                _make_valid_evidence("EV-9001", status="draft", associated_refs=["P12"]),
            )
            path = root / ".brain/phases/P12.json"
            p = _complete_phase_dict(_read_json(path), ev_ids=["EV-9001"])
            _write_json(path, p)
            self.assertIn("UNVERIFIED_COMPLETION_EVIDENCE", _error_codes(_run_validator(root)))

    def test_49_completed_phase_requiring_review_missing_review(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = _make_fixture(Path(td))
            _write_json(root / ".brain/evidence/EV-9001.json", _make_valid_evidence("EV-9001", status="verified"))
            path = root / ".brain/phases/P07.json"
            p = _complete_phase_dict(_read_json(path), ev_ids=["EV-9001"], rev_ids=[])
            _write_json(path, p)
            self.assertIn("MISSING_COMPLETION_REVIEW", _error_codes(_run_validator(root)))

    def test_50_completed_phase_non_passing_review_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = _make_fixture(Path(td))
            _write_json(root / ".brain/evidence/EV-9001.json", _make_valid_evidence("EV-9001", status="verified"))
            _write_json(root / ".brain/reviews/REV-9001.json", _make_valid_review("REV-9001", verdict="changes_requested"))
            path = root / ".brain/phases/P07.json"
            p = _complete_phase_dict(_read_json(path), ev_ids=["EV-9001"], rev_ids=["REV-9001"])
            _write_json(path, p)
            self.assertIn("NON_PASSING_REVIEW_REF", _error_codes(_run_validator(root)))

    def test_51_completed_phase_with_valid_evidence_and_review_passes(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = _make_fixture(Path(td))
            _write_json(root / ".brain/evidence/EV-9001.json", _make_valid_evidence("EV-9001", status="verified"))
            _write_json(root / ".brain/reviews/REV-9001.json", _make_valid_review("REV-9001", verdict="pass"))
            path = root / ".brain/phases/P07.json"
            p = _complete_phase_dict(_read_json(path), ev_ids=["EV-9001"], rev_ids=["REV-9001"])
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
            _write_json(root / ".brain/evidence/EV-9001.json", _make_valid_evidence("EV-9001", status="verified"))
            path = root / ".brain/phases/P12.json"
            p = _complete_phase_dict(_read_json(path), ev_ids=["EV-9001"])
            p["started_at"] = "2027-01-02T00:00:00Z"
            p["completed_at"] = "2027-01-01T00:00:00Z"
            _write_json(path, p)
            self.assertIn("REVERSED_TIMESTAMPS", _error_codes(_run_validator(root)))

    def test_56_reversed_evidence_verified_at_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = _make_fixture(Path(td))
            ev = _make_valid_evidence("EV-9001", status="verified", verified_at="2026-12-31T23:00:00Z")
            _write_json(root / ".brain/evidence/EV-9001.json", ev)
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
            ev = _make_valid_evidence("EV-9001", status="recorded")
            ev["notes"] = "<REPLACE_RFC3339_TIMESTAMP>"
            _write_json(root / ".brain/evidence/EV-9001.json", ev)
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
            _write_json(root / ".brain/evidence/EV-9001.json", _make_valid_evidence("EV-9001", "verified", associated_refs=["P07"]))
            _write_json(root / ".brain/reviews/REV-9001.json", _make_valid_review("REV-9001", "pass", ["EV-9001"]))
            path = root / ".brain/phases/P07.json"
            _write_json(path, _complete_phase_dict(_read_json(path), ["EV-9001"], ["REV-9001"]))
            report = _run_validator(root)
            self.assertTrue(report["passed"], report["findings"])

    def test_r1_02_verified_p59_evidence_claimed_by_p07_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = _make_fixture(Path(td))
            _write_json(root / ".brain/evidence/EV-9001.json", _make_valid_evidence("EV-9001", "verified", associated_refs=["P59"]))
            _write_json(root / ".brain/reviews/REV-9001.json", _make_valid_review("REV-9001", "pass", ["EV-9001"]))
            path = root / ".brain/phases/P07.json"
            _write_json(path, _complete_phase_dict(_read_json(path), ["EV-9001"], ["REV-9001"]))
            codes = _error_codes(_run_validator(root))
            self.assertIn("UNRELATED_EVIDENCE_REF", codes)
            self.assertIn("UNRELATED_REVIEW_EVIDENCE_REF", codes)

    def test_r1_03_shared_verified_evidence_passes(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = _make_fixture(Path(td))
            _write_json(root / ".brain/evidence/EV-9001.json", _make_valid_evidence("EV-9001", "verified", associated_refs=["P07", "P12"]))
            _write_json(root / ".brain/reviews/REV-9001.json", _make_valid_review("REV-9001", "pass", ["EV-9001"]))
            p07 = root / ".brain/phases/P07.json"
            p12 = root / ".brain/phases/P12.json"
            _write_json(p07, _complete_phase_dict(_read_json(p07), ["EV-9001"], ["REV-9001"]))
            _write_json(p12, _complete_phase_dict(_read_json(p12), ["EV-9001"]))
            report = _run_validator(root)
            self.assertTrue(report["passed"], report["findings"])

    def test_r1_04_completed_phase_recorded_evidence_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = _make_fixture(Path(td))
            _write_json(root / ".brain/evidence/EV-9001.json", _make_valid_evidence("EV-9001", "recorded", associated_refs=["P12"]))
            path = root / ".brain/phases/P12.json"
            _write_json(path, _complete_phase_dict(_read_json(path), ["EV-9001"]))
            self.assertIn("UNVERIFIED_COMPLETION_EVIDENCE", _error_codes(_run_validator(root)))

    def test_r1_05_completed_phase_draft_evidence_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = _make_fixture(Path(td))
            _write_json(root / ".brain/evidence/EV-9001.json", _make_valid_evidence("EV-9001", "draft", associated_refs=["P12"]))
            path = root / ".brain/phases/P12.json"
            _write_json(path, _complete_phase_dict(_read_json(path), ["EV-9001"]))
            self.assertIn("UNVERIFIED_COMPLETION_EVIDENCE", _error_codes(_run_validator(root)))

    def test_r1_06_completed_phase_disputed_evidence_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = _make_fixture(Path(td))
            _write_json(root / ".brain/evidence/EV-9001.json", _make_valid_evidence("EV-9001", "disputed", associated_refs=["P12"]))
            path = root / ".brain/phases/P12.json"
            _write_json(path, _complete_phase_dict(_read_json(path), ["EV-9001"]))
            self.assertIn("UNVERIFIED_COMPLETION_EVIDENCE", _error_codes(_run_validator(root)))

    def test_r1_07_completed_phase_invalidated_evidence_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = _make_fixture(Path(td))
            _write_json(root / ".brain/evidence/EV-9001.json", _make_valid_evidence("EV-9001", "invalidated", associated_refs=["P12"]))
            path = root / ".brain/phases/P12.json"
            _write_json(path, _complete_phase_dict(_read_json(path), ["EV-9001"]))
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
            _write_json(root / ".brain/evidence/EV-9001.json", _make_valid_evidence("EV-9001", "verified", associated_refs=["P07"]))
            _write_json(root / ".brain/reviews/REV-9001.json", _make_valid_review("REV-9001", "pass", ["EV-404"]))
            path = root / ".brain/phases/P07.json"
            _write_json(path, _complete_phase_dict(_read_json(path), ["EV-9001"], ["REV-9001"]))
            self.assertIn("MISSING_REVIEW_EVIDENCE_REF", _error_codes(_run_validator(root)))

    def test_r1_10_completed_phase_review_unrelated_supporting_evidence_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = _make_fixture(Path(td))
            _write_json(root / ".brain/evidence/EV-9001.json", _make_valid_evidence("EV-9001", "verified", associated_refs=["P07"]))
            _write_json(root / ".brain/evidence/EV-9002.json", _make_valid_evidence("EV-9002", "verified", associated_refs=["P59"]))
            _write_json(root / ".brain/reviews/REV-9001.json", _make_valid_review("REV-9001", "pass", ["EV-9002"]))
            path = root / ".brain/phases/P07.json"
            _write_json(path, _complete_phase_dict(_read_json(path), ["EV-9001"], ["REV-9001"]))
            self.assertIn("UNRELATED_REVIEW_EVIDENCE_REF", _error_codes(_run_validator(root)))

    def test_r1_11_completed_phase_review_unverified_supporting_evidence_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = _make_fixture(Path(td))
            _write_json(root / ".brain/evidence/EV-9001.json", _make_valid_evidence("EV-9001", "verified", associated_refs=["P07"]))
            _write_json(root / ".brain/evidence/EV-9002.json", _make_valid_evidence("EV-9002", "recorded", associated_refs=["P07"]))
            _write_json(root / ".brain/reviews/REV-9001.json", _make_valid_review("REV-9001", "pass", ["EV-9002"]))
            path = root / ".brain/phases/P07.json"
            _write_json(path, _complete_phase_dict(_read_json(path), ["EV-9001"], ["REV-9001"]))
            self.assertIn("UNVERIFIED_REVIEW_EVIDENCE_REF", _error_codes(_run_validator(root)))

    def test_r1_12_valid_independent_review_passes(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = _make_fixture(Path(td))
            _write_json(root / ".brain/evidence/EV-9001.json", _make_valid_evidence("EV-9001", "verified", associated_refs=["P07"]))
            rev = _make_valid_review("REV-9001", "pass", ["EV-9001"])
            rev["reviewer"] = {"identity_or_role": "separate-reviewer-agent", "kind": "separate_agent"}
            _write_json(root / ".brain/reviews/REV-9001.json", rev)
            path = root / ".brain/phases/P07.json"
            _write_json(path, _complete_phase_dict(_read_json(path), ["EV-9001"], ["REV-9001"]))
            report = _run_validator(root)
            self.assertTrue(report["passed"], report["findings"])

    def test_r1_13_multiple_evidence_refs_one_invalid_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = _make_fixture(Path(td))
            _write_json(root / ".brain/evidence/EV-9001.json", _make_valid_evidence("EV-9001", "verified", associated_refs=["P12"]))
            _write_json(root / ".brain/evidence/EV-9002.json", _make_valid_evidence("EV-9002", "recorded", associated_refs=["P12"]))
            path = root / ".brain/phases/P12.json"
            _write_json(path, _complete_phase_dict(_read_json(path), ["EV-9001", "EV-9002"]))
            self.assertIn("UNVERIFIED_COMPLETION_EVIDENCE", _error_codes(_run_validator(root)))

    def test_r1_14_multiple_evidence_refs_all_valid_passes(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = _make_fixture(Path(td))
            _write_json(root / ".brain/evidence/EV-9001.json", _make_valid_evidence("EV-9001", "verified", associated_refs=["P12"]))
            _write_json(root / ".brain/evidence/EV-9002.json", _make_valid_evidence("EV-9002", "verified", associated_refs=["P12"]))
            path = root / ".brain/phases/P12.json"
            _write_json(path, _complete_phase_dict(_read_json(path), ["EV-9001", "EV-9002"]))
            report = _run_validator(root)
            self.assertTrue(report["passed"], report["findings"])

    def test_r1_15_incomplete_phase_with_recorded_evidence_passes(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = _make_fixture(Path(td))
            ev_id = _allocate_synthetic_ids(root / ".brain/evidence", "EV", 1)[0]
            _write_json(root / f".brain/evidence/{ev_id}.json", _make_valid_evidence(ev_id, "recorded", associated_refs=["P07"]))
            path = root / ".brain/phases/P07.json"
            p = _make_active_phase_dict(_read_json(path), ev_ids=[ev_id])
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
            _write_json(root / ".brain/experiments/EXP-9001.json", _make_valid_experiment("EXP-9001", phase_id="P07"))
            _write_json(root / ".brain/evidence/EV-9001.json", _make_valid_evidence("EV-9001", "verified", associated_refs=["EXP-9001"]))
            _write_json(root / ".brain/reviews/REV-9001.json", _make_valid_review("REV-9001", "pass", ["EV-9001"]))
            path = root / ".brain/phases/P07.json"
            _write_json(path, _complete_phase_dict(_read_json(path), ["EV-9001"], ["REV-9001"]))
            report = _run_validator(root)
            self.assertTrue(report["passed"], report["findings"])

    def test_r1_18_linked_experiment_wrong_phase_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = _make_fixture(Path(td))
            _write_json(root / ".brain/experiments/EXP-9001.json", _make_valid_experiment("EXP-9001", phase_id="P59"))
            _write_json(root / ".brain/evidence/EV-9001.json", _make_valid_evidence("EV-9001", "verified", associated_refs=["EXP-9001"]))
            _write_json(root / ".brain/reviews/REV-9001.json", _make_valid_review("REV-9001", "pass", ["EV-9001"]))
            path = root / ".brain/phases/P07.json"
            _write_json(path, _complete_phase_dict(_read_json(path), ["EV-9001"], ["REV-9001"]))
            codes = _error_codes(_run_validator(root))
            self.assertIn("UNRELATED_EVIDENCE_REF", codes)
            self.assertIn("UNRELATED_REVIEW_EVIDENCE_REF", codes)


class TestReviewRevisionIntegrityR2(unittest.TestCase):
    """Regression tests for TASK-007-R2 reviewed_revision.git_commit verification."""

    @staticmethod
    def _init_temp_git(root: Path) -> tuple[str, str, str]:
        """Initialize temp Git repo with 2+ commits & 1 blob; remap inherited SHAs inside root only.

        Remaps pre-existing source-repo commit SHAs found in copied phase tasks,
        operational evidence, and operational reviews onto real commits created
        inside the temporary repository (preserving distinctness across unique
        source SHAs). Never touches live repository files or synthetic records
        created after this call.
        """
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

        # Collect unique inherited commit SHAs across copied review, evidence, and phase records.
        inherited_review_shas: set[str] = set()
        for rp in sorted((root / ".brain/reviews").glob("*.json")):
            rv = _read_json(rp)
            rev_obj = rv.get("reviewed_revision")
            if isinstance(rev_obj, dict) and isinstance(rev_obj.get("git_commit"), str):
                inherited_review_shas.add(rev_obj["git_commit"])

        sha_map: dict[str, str] = {}
        pool = [hist_full, head_full]
        for idx, src_sha in enumerate(sorted(inherited_review_shas)):
            if idx < len(pool):
                sha_map[src_sha] = pool[idx]
            else:
                subprocess.run(
                    ["git", "commit", "--allow-empty", "-q", "-m", f"remapped historical {idx}"],
                    cwd=root,
                    check=True,
                )
                extra_full = subprocess.run(
                    ["git", "rev-parse", "HEAD"], cwd=root, check=True, capture_output=True, text=True
                ).stdout.strip()
                sha_map[src_sha] = extra_full

        def _map_sha(src_sha: str) -> str:
            if src_sha in sha_map:
                return sha_map[src_sha]
            # Map non-review inherited SHAs (tasks, evidence) to hist_full deterministically.
            return hist_full

        for rp in sorted((root / ".brain/reviews").glob("*.json")):
            rv = _read_json(rp)
            rev_obj = rv.get("reviewed_revision")
            if isinstance(rev_obj, dict) and isinstance(rev_obj.get("git_commit"), str):
                src_sha = rev_obj["git_commit"]
                mapped = _map_sha(src_sha)
                rev_obj["git_commit"] = mapped if len(src_sha) > 7 else mapped[:7]
                _write_json(rp, rv)

        for ep in sorted((root / ".brain/evidence").glob("*.json")):
            ev = _read_json(ep)
            if isinstance(ev.get("git_commit"), str):
                src_sha = ev["git_commit"]
                mapped = _map_sha(src_sha)
                ev["git_commit"] = mapped if len(src_sha) > 7 else mapped[:7]
                _write_json(ep, ev)

        for pp in sorted((root / ".brain/phases").glob("P*.json")):
            data = _read_json(pp)
            changed = False
            for task in data.get("tasks", []):
                if isinstance(task, dict) and isinstance(task.get("commit_sha"), str):
                    src_sha = task["commit_sha"]
                    mapped = _map_sha(src_sha)
                    task["commit_sha"] = mapped if len(src_sha) > 7 else mapped[:7]
                    changed = True
            if changed:
                _write_json(pp, data)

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
            inherited_reviews = len(list((root / ".brain/reviews").glob("*.json")))
            _write_json(root / ".brain/evidence/EV-9001.json", _make_valid_evidence("EV-9001", "verified", associated_refs=["P07"]))
            _write_json(root / ".brain/reviews/REV-9001.json", _make_valid_review("REV-9001", "pass", ["EV-9001"], git_commit=head_full[:7]))
            report = _run_validator(root, check_git=True)
            self.assertTrue(report["passed"], report["findings"])
            self.assertEqual(report["stats"]["review_commit_refs_checked"], inherited_reviews + 1)

    def test_r2_02_existing_full_commit_sha_passes(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = _make_fixture(Path(td))
            _, head_full, _ = self._init_temp_git(root)
            _write_json(root / ".brain/evidence/EV-9001.json", _make_valid_evidence("EV-9001", "verified", associated_refs=["P07"]))
            _write_json(root / ".brain/reviews/REV-9001.json", _make_valid_review("REV-9001", "pass", ["EV-9001"], git_commit=head_full))
            report = _run_validator(root, check_git=True)
            self.assertTrue(report["passed"], report["findings"])

    def test_r2_03_nonexistent_hex_sha_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = _make_fixture(Path(td))
            self._init_temp_git(root)
            _write_json(root / ".brain/evidence/EV-9001.json", _make_valid_evidence("EV-9001", "verified", associated_refs=["P07"]))
            _write_json(root / ".brain/reviews/REV-9001.json", _make_valid_review("REV-9001", "pass", ["EV-9001"], git_commit="deadbeef1234567890abcdef1234567890abcdef"))
            self.assertIn("MISSING_REVIEW_GIT_COMMIT", _error_codes(_run_validator(root, check_git=True)))

    def test_r2_04_all_zero_full_sha_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = _make_fixture(Path(td))
            self._init_temp_git(root)
            _write_json(root / ".brain/evidence/EV-9001.json", _make_valid_evidence("EV-9001", "verified", associated_refs=["P07"]))
            _write_json(root / ".brain/reviews/REV-9001.json", _make_valid_review("REV-9001", "pass", ["EV-9001"], git_commit="0" * 40))
            report = _run_validator(root, check_git=True)
            errs = [f for f in report["findings"] if f["code"] == "MISSING_REVIEW_GIT_COMMIT"]
            self.assertTrue(errs, report["findings"])
            self.assertIn("all-zero placeholder", errs[0]["message"])

    def test_r2_05_all_zero_short_sha_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = _make_fixture(Path(td))
            self._init_temp_git(root)
            _write_json(root / ".brain/evidence/EV-9001.json", _make_valid_evidence("EV-9001", "verified", associated_refs=["P07"]))
            _write_json(root / ".brain/reviews/REV-9001.json", _make_valid_review("REV-9001", "pass", ["EV-9001"], git_commit="0" * 7))
            self.assertIn("MISSING_REVIEW_GIT_COMMIT", _error_codes(_run_validator(root, check_git=True)))

    def test_r2_06_git_blob_referenced_as_commit_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = _make_fixture(Path(td))
            _, _, blob_sha = self._init_temp_git(root)
            _write_json(root / ".brain/evidence/EV-9001.json", _make_valid_evidence("EV-9001", "verified", associated_refs=["P07"]))
            _write_json(root / ".brain/reviews/REV-9001.json", _make_valid_review("REV-9001", "pass", ["EV-9001"], git_commit=blob_sha))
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
            _write_json(root / ".brain/evidence/EV-9001.json", _make_valid_evidence("EV-9001", "verified", associated_refs=["P07"]))
            _write_json(root / ".brain/reviews/REV-9001.json", _make_valid_review("REV-9001", "pass", ["EV-9001"], git_commit=hist_full[:7]))
            report = _run_validator(root, check_git=True)
            self.assertTrue(report["passed"], report["findings"])

    def test_r2_09_skip_git_discloses_skipped_review_verification(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = _make_fixture(Path(td))
            _write_json(root / ".brain/evidence/EV-9001.json", _make_valid_evidence("EV-9001", "verified", associated_refs=["P07"]))
            _write_json(root / ".brain/reviews/REV-9001.json", _make_valid_review("REV-9001", "pass", ["EV-9001"], git_commit="0" * 40))
            report = _run_validator(root, check_git=False)
            self.assertTrue(report["passed"], report["findings"])
            warns = [f for f in report["findings"] if f["code"] == "GIT_UNAVAILABLE"]
            self.assertTrue(warns)
            self.assertIn("reviewed_revision.git_commit", warns[0]["message"])

    def test_r2_10_completed_phase_referencing_invalid_review_revision_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = _make_fixture(Path(td))
            self._init_temp_git(root)
            _write_json(root / ".brain/evidence/EV-9001.json", _make_valid_evidence("EV-9001", "verified", associated_refs=["P07"]))
            _write_json(root / ".brain/reviews/REV-9001.json", _make_valid_review("REV-9001", "pass", ["EV-9001"], git_commit="0" * 40))
            p07 = root / ".brain/phases/P07.json"
            _write_json(p07, _complete_phase_dict(_read_json(p07), ["EV-9001"], ["REV-9001"]))
            report = _run_validator(root, check_git=True)
            self.assertFalse(report["passed"])
            self.assertIn("MISSING_REVIEW_GIT_COMMIT", _error_codes(report))



class TestFixtureIsolationR4(unittest.TestCase):
    """Regression tests for TASK-007-R4 isolated operational fixture integrity."""

    RESERVED_SYNTHETIC_IDS = (
        ("evidence", "EV-9001"),
        ("evidence", "EV-9002"),
        ("reviews", "REV-9001"),
        ("experiments", "EXP-9001"),
    )

    def test_r4_01_fixture_copies_populated_operational_records(self) -> None:
        live_ev_dir = REPO_ROOT / ".brain" / "evidence"
        live_ev_files = sorted(p.name for p in live_ev_dir.glob("*.json"))
        self.assertTrue(live_ev_files, "Expected populated live .brain/evidence/*.json records.")
        with tempfile.TemporaryDirectory() as td:
            root = _make_fixture(Path(td))
            copied = sorted(p.name for p in (root / ".brain" / "evidence").glob("*.json"))
            self.assertEqual(copied, live_ev_files)
            report = _run_validator(root)
            self.assertTrue(report["passed"], report["findings"])

    def test_r4_02_phase_referencing_copied_operational_evidence_passes(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = _make_fixture(Path(td))
            p06 = _read_json(root / ".brain" / "phases" / "P06.json")
            ev_ids = p06.get("evidence_ids", [])
            self.assertTrue(ev_ids)
            for eid in ev_ids:
                self.assertTrue((root / ".brain" / "evidence" / f"{eid}.json").is_file())
            report = _run_validator(root)
            self.assertTrue(report["passed"], report["findings"])

    def test_r4_03_synthetic_test_ids_do_not_collide_with_live_records(self) -> None:
        for dirname, rec_id in self.RESERVED_SYNTHETIC_IDS:
            live_path = REPO_ROOT / ".brain" / dirname / f"{rec_id}.json"
            self.assertFalse(
                live_path.exists(),
                f"Synthetic test ID collides with live record: {live_path}",
            )

    def test_r4_04_deliberate_missing_evidence_ref_still_fails(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = _make_fixture(Path(td))
            p06_path = root / ".brain" / "phases" / "P06.json"
            p06 = _read_json(p06_path)
            p06["evidence_ids"] = list(p06.get("evidence_ids", [])) + ["EV-999"]
            _write_json(p06_path, p06)
            self.assertIn("MISSING_EVIDENCE_REF", _error_codes(_run_validator(root)))

    def test_r4_05_mutating_fixture_evidence_does_not_touch_live_repo(self) -> None:
        live_ev = sorted((REPO_ROOT / ".brain" / "evidence").glob("*.json"))[0]
        before_hash = hashlib.sha256(live_ev.read_bytes()).hexdigest()
        with tempfile.TemporaryDirectory() as td:
            root = _make_fixture(Path(td))
            fixture_ev = root / ".brain" / "evidence" / live_ev.name
            fixture_ev.write_text("{corrupted json", encoding="utf-8")
            self.assertIn("MALFORMED_JSON", _error_codes(_run_validator(root)))
        after_hash = hashlib.sha256(live_ev.read_bytes()).hexdigest()
        self.assertEqual(before_hash, after_hash)

    def test_r4_06_deleting_copied_evidence_in_fixture_fails_validation(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = _make_fixture(Path(td))
            p06 = _read_json(root / ".brain" / "phases" / "P06.json")
            target_id = p06["evidence_ids"][0]
            (root / ".brain" / "evidence" / f"{target_id}.json").unlink()
            self.assertIn("MISSING_EVIDENCE_REF", _error_codes(_run_validator(root)))
            self.assertTrue((REPO_ROOT / ".brain" / "evidence" / f"{target_id}.json").is_file())


class TestGitFixtureIsolationR5(unittest.TestCase):
    """Regression tests for TASK-007-R5 Git fixture isolation & forward compatibility."""

    def _build_future_repo(
        self,
        base: Path,
        commit_shas: list[str],
        associated_refs: list[str] | None = None,
    ) -> tuple[Path, list[str], str, int]:
        """Create a simulated future repo with collision-free synthetic evidence & reviews.

        Never overwrites inherited operational EV-* or REV-* records. Returns:
        (fake_repo_path, created_review_ids, created_evidence_id, inherited_review_count).
        """
        fake_repo = base / "future_repo"
        fake_repo.mkdir()
        _make_fixture(fake_repo)
        ev_dir = fake_repo / ".brain/evidence"
        rev_dir = fake_repo / ".brain/reviews"
        inherited_rev_count = len(list(rev_dir.glob("*.json")))
        ev_id = _allocate_synthetic_ids(ev_dir, "EV", 1, start=9101)[0]
        rev_ids = _allocate_synthetic_ids(rev_dir, "REV", len(commit_shas), start=9101)
        _write_json(
            ev_dir / f"{ev_id}.json",
            _make_valid_evidence(ev_id, "verified", associated_refs=associated_refs or ["P06"]),
        )
        for rev_id, commit_sha in zip(rev_ids, commit_shas):
            _write_json(
                rev_dir / f"{rev_id}.json",
                _make_valid_review(rev_id, "pass", [ev_id], git_commit=commit_sha),
            )
        return fake_repo, rev_ids, ev_id, inherited_rev_count

    def test_r5_01_populated_review_dir_passes_in_temp_git(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            fake_repo, _, _, _ = self._build_future_repo(Path(td), ["cbb0ad7"])
            with mock.patch.object(sys.modules[__name__], "REPO_ROOT", fake_repo):
                with tempfile.TemporaryDirectory() as iso_td:
                    root = _make_fixture(Path(iso_td))
                    _, head_full, _ = TestReviewRevisionIntegrityR2._init_temp_git(root)
                    ev_id = _allocate_synthetic_ids(root / ".brain/evidence", "EV", 1)[0]
                    rev_id = _allocate_synthetic_ids(root / ".brain/reviews", "REV", 1)[0]
                    _write_json(root / f".brain/evidence/{ev_id}.json", _make_valid_evidence(ev_id, "verified", associated_refs=["P07"]))
                    _write_json(root / f".brain/reviews/{rev_id}.json", _make_valid_review(rev_id, "pass", [ev_id], git_commit=head_full[:7]))
                    report = _run_validator(root, check_git=True)
                    self.assertTrue(report["passed"], report["findings"])

    def test_r5_02_valid_inherited_review_remapped_to_temp_commit(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            fake_repo, rev_ids, _, _ = self._build_future_repo(Path(td), ["cbb0ad7"])
            with mock.patch.object(sys.modules[__name__], "REPO_ROOT", fake_repo):
                with tempfile.TemporaryDirectory() as iso_td:
                    root = _make_fixture(Path(iso_td))
                    TestReviewRevisionIntegrityR2._init_temp_git(root)
                    remapped_rev = _read_json(root / f".brain/reviews/{rev_ids[0]}.json")
                    sha = remapped_rev["reviewed_revision"]["git_commit"]
                    self.assertNotEqual(sha, "cbb0ad7")
                    ok, _ = vg.verify_git_commit(root, sha)
                    self.assertTrue(ok, f"Remapped SHA {sha!r} should exist in temp Git repo.")

    def test_r5_03_multiple_inherited_reviews_pass(self) -> None:
        commit_shas = ["cbb0ad7", "cbb0ad7", "cbb0ad7"]
        with tempfile.TemporaryDirectory() as td:
            fake_repo, rev_ids, _, inherited_count = self._build_future_repo(Path(td), commit_shas)
            with mock.patch.object(sys.modules[__name__], "REPO_ROOT", fake_repo):
                with tempfile.TemporaryDirectory() as iso_td:
                    root = _make_fixture(Path(iso_td))
                    TestReviewRevisionIntegrityR2._init_temp_git(root)
                    report = _run_validator(root, check_git=True)
                    self.assertTrue(report["passed"], report["findings"])
                    self.assertEqual(
                        report["stats"]["review_commit_refs_checked"],
                        inherited_count + len(rev_ids),
                    )

    def test_r5_04_historical_reviews_referencing_different_commits_stay_distinct(self) -> None:
        commit_shas = ["5c88169", "1accf07", "cbb0ad7"]
        with tempfile.TemporaryDirectory() as td:
            fake_repo, rev_ids, _, inherited_count = self._build_future_repo(Path(td), commit_shas)
            with mock.patch.object(sys.modules[__name__], "REPO_ROOT", fake_repo):
                with tempfile.TemporaryDirectory() as iso_td:
                    root = _make_fixture(Path(iso_td))
                    TestReviewRevisionIntegrityR2._init_temp_git(root)
                    mapped = {
                        _read_json(root / f".brain/reviews/{rid}.json")["reviewed_revision"]["git_commit"]
                        for rid in rev_ids
                    }
                    self.assertEqual(len(mapped), len(commit_shas), f"Expected {len(commit_shas)} distinct remapped SHAs, got {mapped}")
                    report = _run_validator(root, check_git=True)
                    self.assertTrue(report["passed"], report["findings"])
                    self.assertEqual(
                        report["stats"]["review_commit_refs_checked"],
                        inherited_count + len(rev_ids),
                    )

    def test_r5_05_synthetic_git_commit_ref_isolation(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            fake_repo, _, _, _ = self._build_future_repo(Path(td), ["cbb0ad7"])
            with mock.patch.object(sys.modules[__name__], "REPO_ROOT", fake_repo):
                with tempfile.TemporaryDirectory() as iso_td:
                    root = _make_fixture(Path(iso_td))
                    _, head_full, _ = TestReviewRevisionIntegrityR2._init_temp_git(root)
                    custom_sha = head_full
                    ev_id = _allocate_synthetic_ids(root / ".brain/evidence", "EV", 1)[0]
                    rev_id = _allocate_synthetic_ids(root / ".brain/reviews", "REV", 1)[0]
                    _write_json(root / f".brain/evidence/{ev_id}.json", _make_valid_evidence(ev_id, "verified", associated_refs=["P07"]))
                    _write_json(root / f".brain/reviews/{rev_id}.json", _make_valid_review(rev_id, "pass", [ev_id], git_commit=custom_sha))
                    self.assertEqual(
                        _read_json(root / f".brain/reviews/{rev_id}.json")["reviewed_revision"]["git_commit"],
                        custom_sha,
                    )
                    p06 = _read_json(root / ".brain/phases/P06.json")
                    for task in p06["tasks"]:
                        if "commit_sha" in task:
                            self.assertTrue(vg.verify_git_commit(root, task["commit_sha"])[0])
                    self.assertTrue(_run_validator(root, check_git=True)["passed"])

    def test_r5_06_review_count_independence(self) -> None:
        commit_shas = ["5c88169", "cbb0ad7"]
        with tempfile.TemporaryDirectory() as td:
            fake_repo, rev_ids, _, base_inherited_count = self._build_future_repo(Path(td), commit_shas)
            with mock.patch.object(sys.modules[__name__], "REPO_ROOT", fake_repo):
                with tempfile.TemporaryDirectory() as iso_td:
                    root = _make_fixture(Path(iso_td))
                    _, head_full, _ = TestReviewRevisionIntegrityR2._init_temp_git(root)
                    copied_count = len(list((root / ".brain/reviews").glob("*.json")))
                    self.assertEqual(copied_count, base_inherited_count + len(rev_ids))
                    ev_id = _allocate_synthetic_ids(root / ".brain/evidence", "EV", 1)[0]
                    rev_id = _allocate_synthetic_ids(root / ".brain/reviews", "REV", 1)[0]
                    _write_json(root / f".brain/evidence/{ev_id}.json", _make_valid_evidence(ev_id, "verified", associated_refs=["P07"]))
                    _write_json(root / f".brain/reviews/{rev_id}.json", _make_valid_review(rev_id, "pass", [ev_id], git_commit=head_full[:7]))
                    report = _run_validator(root, check_git=True)
                    self.assertTrue(report["passed"], report["findings"])
                    self.assertEqual(report["stats"]["review_commit_refs_checked"], copied_count + 1)

    def test_r5_07_intentional_nonexistent_commit_still_rejected_with_inherited_reviews(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            fake_repo, _, _, _ = self._build_future_repo(Path(td), ["cbb0ad7"])
            with mock.patch.object(sys.modules[__name__], "REPO_ROOT", fake_repo):
                with tempfile.TemporaryDirectory() as iso_td:
                    root = _make_fixture(Path(iso_td))
                    TestReviewRevisionIntegrityR2._init_temp_git(root)
                    ev_id = _allocate_synthetic_ids(root / ".brain/evidence", "EV", 1)[0]
                    rev_id = _allocate_synthetic_ids(root / ".brain/reviews", "REV", 1)[0]
                    _write_json(root / f".brain/evidence/{ev_id}.json", _make_valid_evidence(ev_id, "verified", associated_refs=["P07"]))
                    _write_json(root / f".brain/reviews/{rev_id}.json", _make_valid_review(rev_id, "pass", [ev_id], git_commit="0" * 40))
                    report = _run_validator(root, check_git=True)
                    errs = [f for f in report["findings"] if f["code"] == "MISSING_REVIEW_GIT_COMMIT"]
                    self.assertEqual(len(errs), 1, errs)
                    self.assertIn(f"{rev_id}.json", errs[0]["path"])

    def test_r5_08_live_repository_operational_records_immutable(self) -> None:
        tracked = sorted((REPO_ROOT / ".brain/evidence").glob("*.json")) + [REPO_ROOT / ".brain/phases/P06.json"]
        before = {p: hashlib.sha256(p.read_bytes()).hexdigest() for p in tracked}
        live_rev_before = sorted(p.name for p in (REPO_ROOT / ".brain/reviews").glob("*.json"))
        with tempfile.TemporaryDirectory() as td:
            root = _make_fixture(Path(td))
            _, head_full, _ = TestReviewRevisionIntegrityR2._init_temp_git(root)
            _write_json(root / ".brain/evidence/EV-9001.json", _make_valid_evidence("EV-9001", "verified", associated_refs=["P07"]))
            _write_json(root / ".brain/reviews/REV-9001.json", _make_valid_review("REV-9001", "pass", ["EV-9001"], git_commit=head_full[:7]))
            self.assertTrue(_run_validator(root, check_git=True)["passed"])
        after = {p: hashlib.sha256(p.read_bytes()).hexdigest() for p in tracked}
        live_rev_after = sorted(p.name for p in (REPO_ROOT / ".brain/reviews").glob("*.json"))
        self.assertEqual(before, after)
        self.assertEqual(live_rev_before, live_rev_after)


class TestFutureProofFixtureIsolationR6(unittest.TestCase):
    """Future-proof fixture isolation regressions added under P07 / TASK-004D."""

    def test_r6_01_completed_to_active_transition_clears_incompatible_fields(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = _make_fixture(Path(td))
            p07_path = root / ".brain/phases/P07.json"
            original = _read_json(p07_path)
            self.assertEqual(original["status"], "completed")
            self.assertIn("completed_at", original)

            ev_id = _allocate_synthetic_ids(root / ".brain/evidence", "EV", 1)[0]
            _write_json(
                root / f".brain/evidence/{ev_id}.json",
                _make_valid_evidence(ev_id, "recorded", associated_refs=["P07"]),
            )
            active = _make_active_phase_dict(original, ev_ids=[ev_id])
            self.assertEqual(active["status"], "active")
            self.assertNotIn("completed_at", active)
            self.assertNotIn("historical_completion", active)
            self.assertNotIn("review_ids", active)
            self.assertTrue(all(not c["met"] for c in active["completion_conditions"]))
            _write_json(p07_path, active)
            report = _run_validator(root)
            self.assertTrue(report["passed"], report["findings"])

    def test_r6_02_multiple_completed_operational_phases_pass(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            fake_repo = Path(td) / "multi_completed_repo"
            fake_repo.mkdir()
            _make_fixture(fake_repo)
            phase_files = sorted((fake_repo / ".brain/phases").glob("P*.json"))
            baseline_completed = sum(
                1 for pf in phase_files if _read_json(pf).get("status") == "completed"
            )
            p12_path = fake_repo / ".brain/phases/P12.json"
            target_path = p12_path
            if _read_json(p12_path).get("status") == "completed":
                for pf in phase_files:
                    if _read_json(pf).get("status") not in ("completed", "historically_reported_completed"):
                        target_path = pf
                        break
            target_data = _read_json(target_path)
            target_id = target_data["id"]
            was_completed = target_data.get("status") == "completed"
            expected_completed = baseline_completed + (0 if was_completed else 1)

            ev_id = _allocate_synthetic_ids(fake_repo / ".brain/evidence", "EV", 1, start=9201)[0]
            rev_id = _allocate_synthetic_ids(fake_repo / ".brain/reviews", "REV", 1, start=9201)[0]
            _write_json(
                fake_repo / f".brain/evidence/{ev_id}.json",
                _make_valid_evidence(ev_id, "verified", associated_refs=[target_id]),
            )
            _write_json(
                fake_repo / f".brain/reviews/{rev_id}.json",
                _make_valid_review(rev_id, "pass", [ev_id], git_commit="cbb0ad7"),
            )
            _write_json(target_path, _complete_phase_dict(target_data, [ev_id], [rev_id]))
            with mock.patch.object(sys.modules[__name__], "REPO_ROOT", fake_repo):
                with tempfile.TemporaryDirectory() as iso_td:
                    root = _make_fixture(Path(iso_td))
                    TestReviewRevisionIntegrityR2._init_temp_git(root)
                    report = _run_validator(root, check_git=True)
                    self.assertTrue(report["passed"], report["findings"])
                    self.assertEqual(
                        report["stats"]["status_counts"].get("completed", 0),
                        expected_completed,
                    )
                    copied_target = _read_json(root / f".brain/phases/{target_id}.json")
                    self.assertEqual(copied_target["status"], "completed")
                    self.assertEqual(copied_target["evidence_ids"], [ev_id])
                    self.assertEqual(copied_target["review_ids"], [rev_id])

    def test_r6_03_allocator_avoids_existing_review_and_evidence_id_collisions(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = _make_fixture(Path(td))
            ev_dir = root / ".brain/evidence"
            rev_dir = root / ".brain/reviews"
            _write_json(ev_dir / "EV-9101.json", _make_valid_evidence("EV-9101", "recorded"))
            _write_json(rev_dir / "REV-9101.json", _make_valid_review("REV-9101", "pass", ["EV-9101"]))
            _write_json(rev_dir / "REV-9102.json", _make_valid_review("REV-9102", "pass", ["EV-9101"]))
            # Mismatched filename carrying internal id REV-9103 must also be skipped.
            _write_json(rev_dir / "legacy_review_alias.json", _make_valid_review("REV-9103", "pass", ["EV-9101"]))

            new_evs = _allocate_synthetic_ids(ev_dir, "EV", 2, start=9101)
            new_revs = _allocate_synthetic_ids(rev_dir, "REV", 2, start=9101)
            self.assertEqual(new_evs, ["EV-9102", "EV-9103"])
            self.assertEqual(new_revs, ["REV-9104", "REV-9105"])
            self.assertEqual(_read_json(ev_dir / "EV-9101.json")["verification_status"], "recorded")

    def test_r6_04_increasing_operational_review_counts_supported(self) -> None:
        r5 = TestGitFixtureIsolationR5()
        for shas in (["cbb0ad7"], ["5c88169", "1accf07", "cbb0ad7"], ["5c88169", "1accf07", "cbb0ad7", "8bc1fae", "f8652cc"]):
            with tempfile.TemporaryDirectory() as td:
                fake_repo, rev_ids, _, base_count = r5._build_future_repo(Path(td), shas)
                with mock.patch.object(sys.modules[__name__], "REPO_ROOT", fake_repo):
                    with tempfile.TemporaryDirectory() as iso_td:
                        root = _make_fixture(Path(iso_td))
                        TestReviewRevisionIntegrityR2._init_temp_git(root)
                        report = _run_validator(root, check_git=True)
                        self.assertTrue(report["passed"], report["findings"])
                        self.assertEqual(report["stats"]["review_commit_refs_checked"], base_count + len(rev_ids))

    def test_r6_05_inherited_evidence_associations_preserved(self) -> None:
        live_ev_refs = {
            p.name: _read_json(p).get("associated_refs")
            for p in sorted((REPO_ROOT / ".brain/evidence").glob("*.json"))
        }
        live_rev_supp = {
            p.name: _read_json(p).get("supporting_evidence_ids")
            for p in sorted((REPO_ROOT / ".brain/reviews").glob("*.json"))
        }
        r5 = TestGitFixtureIsolationR5()
        with tempfile.TemporaryDirectory() as td:
            fake_repo, _, _, _ = r5._build_future_repo(Path(td), ["5c88169", "cbb0ad7"])
            with mock.patch.object(sys.modules[__name__], "REPO_ROOT", fake_repo):
                with tempfile.TemporaryDirectory() as iso_td:
                    root = _make_fixture(Path(iso_td))
                    TestReviewRevisionIntegrityR2._init_temp_git(root)
                    for name, refs in live_ev_refs.items():
                        self.assertEqual(_read_json(root / ".brain/evidence" / name).get("associated_refs"), refs)
                    for name, supp in live_rev_supp.items():
                        self.assertEqual(_read_json(root / ".brain/reviews" / name).get("supporting_evidence_ids"), supp)
                    self.assertTrue(_run_validator(root, check_git=True)["passed"])

    def test_r6_06_live_repo_strictly_immutable_under_r6_helpers(self) -> None:
        tracked = (
            sorted((REPO_ROOT / ".brain/phases").glob("P*.json"))
            + sorted((REPO_ROOT / ".brain/evidence").glob("*.json"))
            + sorted((REPO_ROOT / ".brain/reviews").glob("*.json"))
        )
        before = {p: hashlib.sha256(p.read_bytes()).hexdigest() for p in tracked}
        r5 = TestGitFixtureIsolationR5()
        with tempfile.TemporaryDirectory() as td:
            fake_repo, _, _, _ = r5._build_future_repo(Path(td), ["cbb0ad7"])
            p07_active = _make_active_phase_dict(_read_json(fake_repo / ".brain/phases/P07.json"), ev_ids=[])
            _write_json(fake_repo / ".brain/phases/P07.json", p07_active)
            _run_validator(fake_repo, check_git=False)
        after = {p: hashlib.sha256(p.read_bytes()).hexdigest() for p in tracked}
        self.assertEqual(before, after)

    def test_r6_07_intentional_invalid_evidence_still_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = _make_fixture(Path(td))
            ev_rec, ev_unrel = _allocate_synthetic_ids(root / ".brain/evidence", "EV", 2)
            _write_json(
                root / f".brain/evidence/{ev_rec}.json",
                _make_valid_evidence(ev_rec, "recorded", associated_refs=["P12"]),
            )
            _write_json(
                root / f".brain/evidence/{ev_unrel}.json",
                _make_valid_evidence(ev_unrel, "verified", associated_refs=["P59"]),
            )
            p12_path = root / ".brain/phases/P12.json"
            _write_json(p12_path, _complete_phase_dict(_read_json(p12_path), [ev_rec, ev_unrel]))
            codes = _error_codes(_run_validator(root))
            self.assertIn("UNVERIFIED_COMPLETION_EVIDENCE", codes)
            self.assertIn("UNRELATED_EVIDENCE_REF", codes)


# ---------------------------------------------------------------------------
# P08 / TASK-002D-1 — Maintenance TDD RED Tests (D-01 through D-06)
# ---------------------------------------------------------------------------


def _first_incomplete_phase_path(root: Path) -> Path:
    """Return the first non-completed, non-historical phase file dynamically."""
    for pf in sorted((root / ".brain/phases").glob("P*.json")):
        st = _read_json(pf).get("status")
        if st not in ("completed", "historically_reported_completed"):
            return pf
    raise AssertionError("No incomplete phase available in fixture")


def _count_error_code(report: dict[str, Any], code: str) -> int:
    return sum(1 for f in report["findings"] if f["severity"] == "ERROR" and f["code"] == code)


def _error_code_counts(report: dict[str, Any]) -> dict[str, int]:
    counts: dict[str, int] = {}
    for f in report["findings"]:
        if f["severity"] == "ERROR":
            counts[f["code"]] = counts.get(f["code"], 0) + 1
    return counts


class TestDuplicateOperationalIdsD01(unittest.TestCase):
    """D-01 (Option C): Detect duplicate operational IDs and mark ambiguous."""

    def test_d01_01_two_evidence_files_same_internal_id(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = _make_fixture(Path(td))
            ev_id = _allocate_synthetic_ids(root / ".brain/evidence", "EV", 1)[0]
            _write_json(root / f".brain/evidence/{ev_id}-A.json", _make_valid_evidence(ev_id, "recorded"))
            _write_json(root / f".brain/evidence/{ev_id}-B.json", _make_valid_evidence(ev_id, "verified"))
            report = _run_validator(root)
            self.assertFalse(report["passed"])
            self.assertEqual(report["exit_code"], 1)
            self.assertEqual(_count_error_code(report, "DUPLICATE_RECORD_ID"), 1)
            self.assertEqual(_count_error_code(report, "FILENAME_ID_MISMATCH"), 2)

    def test_d01_02_three_evidence_files_same_internal_id(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = _make_fixture(Path(td))
            ev_id = _allocate_synthetic_ids(root / ".brain/evidence", "EV", 1)[0]
            for suffix, st in (("A", "draft"), ("B", "recorded"), ("C", "verified")):
                _write_json(root / f".brain/evidence/{ev_id}-{suffix}.json", _make_valid_evidence(ev_id, st))
            report = _run_validator(root)
            self.assertFalse(report["passed"])
            self.assertGreaterEqual(_count_error_code(report, "DUPLICATE_RECORD_ID"), 1)
            self.assertEqual(_count_error_code(report, "FILENAME_ID_MISMATCH"), 3)

    def test_d01_03_two_reviews_same_internal_id(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = _make_fixture(Path(td))
            ev_id = _allocate_synthetic_ids(root / ".brain/evidence", "EV", 1)[0]
            rev_id = _allocate_synthetic_ids(root / ".brain/reviews", "REV", 1)[0]
            _write_json(root / f".brain/evidence/{ev_id}.json", _make_valid_evidence(ev_id, "verified"))
            _write_json(root / f".brain/reviews/{rev_id}-A.json", _make_valid_review(rev_id, "fail", [ev_id]))
            _write_json(root / f".brain/reviews/{rev_id}-B.json", _make_valid_review(rev_id, "pass", [ev_id]))
            report = _run_validator(root)
            self.assertFalse(report["passed"])
            self.assertEqual(_count_error_code(report, "DUPLICATE_RECORD_ID"), 1)
            self.assertEqual(_count_error_code(report, "FILENAME_ID_MISMATCH"), 2)

    def test_d01_04_duplicate_records_identical_content(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = _make_fixture(Path(td))
            ev_id = _allocate_synthetic_ids(root / ".brain/evidence", "EV", 1)[0]
            ev = _make_valid_evidence(ev_id, "verified")
            _write_json(root / f".brain/evidence/{ev_id}.json", ev)
            _write_json(root / f".brain/evidence/{ev_id}-DUP.json", ev)
            report = _run_validator(root)
            self.assertFalse(report["passed"])
            self.assertEqual(_count_error_code(report, "DUPLICATE_RECORD_ID"), 1)
            self.assertEqual(_count_error_code(report, "FILENAME_ID_MISMATCH"), 1)

    def test_d01_05_and_11_conflicting_status_order_independent(self) -> None:
        results = []
        for first_st, second_st in (("recorded", "verified"), ("verified", "recorded")):
            with tempfile.TemporaryDirectory() as td:
                root = _make_fixture(Path(td))
                ev_id = _allocate_synthetic_ids(root / ".brain/evidence", "EV", 1)[0]
                p_path = _first_incomplete_phase_path(root)
                pid = _read_json(p_path)["id"]
                _write_json(root / f".brain/evidence/{ev_id}-A.json", _make_valid_evidence(ev_id, first_st, associated_refs=[pid]))
                _write_json(root / f".brain/evidence/{ev_id}-B.json", _make_valid_evidence(ev_id, second_st, associated_refs=[pid]))
                p_data = _read_json(p_path)
                p_data["review_requirements"]["independent_review_required"] = False
                _write_json(p_path, _complete_phase_dict(p_data, [ev_id]))
                report = _run_validator(root)
                counts = _error_code_counts(report)
                self.assertIn("DUPLICATE_RECORD_ID", counts)
                self.assertIn("AMBIGUOUS_REFERENCE", counts)
                self.assertNotIn("MISSING_EVIDENCE_REF", counts)
                results.append(counts)
        self.assertEqual(results[0], results[1])

    def test_d01_06_duplicate_reviews_conflicting_verdicts_ambiguous(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = _make_fixture(Path(td))
            ev_id = _allocate_synthetic_ids(root / ".brain/evidence", "EV", 1)[0]
            rev_id = _allocate_synthetic_ids(root / ".brain/reviews", "REV", 1)[0]
            p_path = _first_incomplete_phase_path(root)
            pid = _read_json(p_path)["id"]
            _write_json(root / f".brain/evidence/{ev_id}.json", _make_valid_evidence(ev_id, "verified", associated_refs=[pid]))
            _write_json(root / f".brain/reviews/{rev_id}-A.json", _make_valid_review(rev_id, "fail", [ev_id]))
            _write_json(root / f".brain/reviews/{rev_id}-B.json", _make_valid_review(rev_id, "pass", [ev_id]))
            _write_json(p_path, _complete_phase_dict(_read_json(p_path), [ev_id], [rev_id]))
            report = _run_validator(root)
            self.assertIn("DUPLICATE_RECORD_ID", _error_codes(report))
            self.assertIn("AMBIGUOUS_REFERENCE", _error_codes(report))
            self.assertNotIn("MISSING_REVIEW_REF", _error_codes(report))

    def test_d01_07_completed_phase_referencing_ambiguous_evidence(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = _make_fixture(Path(td))
            ev_id = _allocate_synthetic_ids(root / ".brain/evidence", "EV", 1)[0]
            p_path = _first_incomplete_phase_path(root)
            pid = _read_json(p_path)["id"]
            _write_json(root / f".brain/evidence/{ev_id}-A.json", _make_valid_evidence(ev_id, "recorded", associated_refs=[pid]))
            _write_json(root / f".brain/evidence/{ev_id}-B.json", _make_valid_evidence(ev_id, "verified", associated_refs=[pid]))
            p_data = _read_json(p_path)
            p_data["review_requirements"]["independent_review_required"] = False
            _write_json(p_path, _complete_phase_dict(p_data, [ev_id]))
            report = _run_validator(root)
            amb = [f for f in report["findings"] if f["code"] == "AMBIGUOUS_REFERENCE" and pid in f["path"]]
            self.assertEqual(len(amb), 1)
            self.assertNotIn("MISSING_EVIDENCE_REF", _error_codes(report))

    def test_d01_08_completed_phase_referencing_ambiguous_review(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = _make_fixture(Path(td))
            ev_id = _allocate_synthetic_ids(root / ".brain/evidence", "EV", 1)[0]
            rev_id = _allocate_synthetic_ids(root / ".brain/reviews", "REV", 1)[0]
            p_path = _first_incomplete_phase_path(root)
            pid = _read_json(p_path)["id"]
            _write_json(root / f".brain/evidence/{ev_id}.json", _make_valid_evidence(ev_id, "verified", associated_refs=[pid]))
            _write_json(root / f".brain/reviews/{rev_id}-A.json", _make_valid_review(rev_id, "fail", [ev_id]))
            _write_json(root / f".brain/reviews/{rev_id}-B.json", _make_valid_review(rev_id, "pass", [ev_id]))
            _write_json(p_path, _complete_phase_dict(_read_json(p_path), [ev_id], [rev_id]))
            report = _run_validator(root)
            amb = [f for f in report["findings"] if f["code"] == "AMBIGUOUS_REFERENCE" and pid in f["path"]]
            self.assertEqual(len(amb), 1)
            self.assertNotIn("MISSING_REVIEW_REF", _error_codes(report))

    def test_d01_09_passing_review_referencing_ambiguous_supporting_evidence(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = _make_fixture(Path(td))
            ev_id = _allocate_synthetic_ids(root / ".brain/evidence", "EV", 1)[0]
            rev_id = _allocate_synthetic_ids(root / ".brain/reviews", "REV", 1)[0]
            _write_json(root / f".brain/evidence/{ev_id}-A.json", _make_valid_evidence(ev_id, "recorded"))
            _write_json(root / f".brain/evidence/{ev_id}-B.json", _make_valid_evidence(ev_id, "verified"))
            _write_json(root / f".brain/reviews/{rev_id}.json", _make_valid_review(rev_id, "pass", [ev_id]))
            report = _run_validator(root)
            amb = [f for f in report["findings"] if f["code"] == "AMBIGUOUS_REFERENCE" and rev_id in f["path"]]
            self.assertEqual(len(amb), 1)
            self.assertNotIn("MISSING_REVIEW_EVIDENCE_REF", _error_codes(report))

    def test_d01_10_valid_and_schema_invalid_duplicate(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = _make_fixture(Path(td))
            ev_id = _allocate_synthetic_ids(root / ".brain/evidence", "EV", 1)[0]
            bad = _make_valid_evidence(ev_id, "verified")
            bad.pop("execution_command", None)
            _write_json(root / f".brain/evidence/{ev_id}-A.json", bad)
            _write_json(root / f".brain/evidence/{ev_id}-B.json", _make_valid_evidence(ev_id, "verified"))
            report = _run_validator(root)
            codes = _error_codes(report)
            self.assertIn("DUPLICATE_RECORD_ID", codes)
            self.assertIn("RECORD_SCHEMA_ERROR", codes)
            self.assertEqual(_count_error_code(report, "FILENAME_ID_MISMATCH"), 2)

    def test_d01_12_reversed_file_creation_order_deterministic(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = _make_fixture(Path(td))
            ev_id = _allocate_synthetic_ids(root / ".brain/evidence", "EV", 1)[0]
            # Write B before A; validator must behave deterministically by sorted path.
            _write_json(root / f".brain/evidence/{ev_id}-B.json", _make_valid_evidence(ev_id, "recorded"))
            _write_json(root / f".brain/evidence/{ev_id}-A.json", _make_valid_evidence(ev_id, "verified"))
            r1 = _run_validator(root)
            r2 = _run_validator(root)
            self.assertEqual(r1["findings"], r2["findings"])
            self.assertIn("DUPLICATE_RECORD_ID", _error_codes(r1))

    def test_d01_13_distinct_valid_identifiers_unaffected(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = _make_fixture(Path(td))
            ev1, ev2 = _allocate_synthetic_ids(root / ".brain/evidence", "EV", 2)
            rev1 = _allocate_synthetic_ids(root / ".brain/reviews", "REV", 1)[0]
            _write_json(root / f".brain/evidence/{ev1}.json", _make_valid_evidence(ev1, "verified"))
            _write_json(root / f".brain/evidence/{ev2}.json", _make_valid_evidence(ev2, "recorded"))
            _write_json(root / f".brain/reviews/{rev1}.json", _make_valid_review(rev1, "pass", [ev1]))
            report = _run_validator(root)
            self.assertTrue(report["passed"], report["findings"])

    def test_d01_14_repeated_task_id_across_phases_legitimate(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = _make_fixture(Path(td))
            p10 = _read_json(root / ".brain/phases/P10.json")
            p11 = _read_json(root / ".brain/phases/P11.json")
            self.assertTrue(
                {t["task_id"] for t in p10["tasks"]} & {t["task_id"] for t in p11["tasks"]},
                "Fixture phases should share a phase-local TASK-* id",
            )
            report = _run_validator(root)
            self.assertTrue(report["passed"], report["findings"])

    def test_d01_15_duplicate_phase_id_retains_duplicate_phase_id(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = _make_fixture(Path(td))
            p10_path = root / ".brain/phases/P10.json"
            p10 = _read_json(p10_path)
            p10["id"] = "P11"
            _write_json(p10_path, p10)
            self.assertIn("DUPLICATE_PHASE_ID", _error_codes(_run_validator(root)))

    def test_d01_16_single_filename_mismatch_not_reported_as_duplicate(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = _make_fixture(Path(td))
            ev_id = _allocate_synthetic_ids(root / ".brain/evidence", "EV", 1)[0]
            _write_json(root / f".brain/evidence/{ev_id}-RENAMED.json", _make_valid_evidence(ev_id, "verified"))
            report = _run_validator(root)
            self.assertIn("FILENAME_ID_MISMATCH", _error_codes(report))
            self.assertNotIn("DUPLICATE_RECORD_ID", _error_codes(report))

    def test_d01_17_multiple_sources_referencing_ambiguous_target(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = _make_fixture(Path(td))
            ev_id = _allocate_synthetic_ids(root / ".brain/evidence", "EV", 1)[0]
            rev_id = _allocate_synthetic_ids(root / ".brain/reviews", "REV", 1)[0]
            p_path = _first_incomplete_phase_path(root)
            pid = _read_json(p_path)["id"]
            _write_json(root / f".brain/evidence/{ev_id}-A.json", _make_valid_evidence(ev_id, "recorded", associated_refs=[pid]))
            _write_json(root / f".brain/evidence/{ev_id}-B.json", _make_valid_evidence(ev_id, "verified", associated_refs=[pid]))
            _write_json(root / f".brain/reviews/{rev_id}.json", _make_valid_review(rev_id, "pass", [ev_id]))
            p_data = _read_json(p_path)
            p_data["review_requirements"]["independent_review_required"] = False
            _write_json(p_path, _complete_phase_dict(p_data, [ev_id]))
            report = _run_validator(root)
            amb_paths = {f["path"] for f in report["findings"] if f["code"] == "AMBIGUOUS_REFERENCE"}
            self.assertIn(f".brain/phases/{pid}.json", amb_paths)
            self.assertIn(f".brain/reviews/{rev_id}.json", amb_paths)

    def test_d01_18_duplicate_identifiers_under_skip_git(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = _make_fixture(Path(td))
            ev_id = _allocate_synthetic_ids(root / ".brain/evidence", "EV", 1)[0]
            _write_json(root / f".brain/evidence/{ev_id}-A.json", _make_valid_evidence(ev_id, "recorded"))
            _write_json(root / f".brain/evidence/{ev_id}-B.json", _make_valid_evidence(ev_id, "verified"))
            report = _run_validator(root, check_git=False)
            self.assertIn("DUPLICATE_RECORD_ID", _error_codes(report))
            self.assertIn("GIT_UNAVAILABLE", {f["code"] for f in report["findings"] if f["severity"] == "WARNING"})


class TestReviewEvidenceConditionalD02(unittest.TestCase):
    """D-02 (Option B): Remove inverted/redundant local review-evidence check."""

    def test_d02_01_completed_phase_pass_review_verified_evidence_passes(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = _make_fixture(Path(td))
            ev_id = _allocate_synthetic_ids(root / ".brain/evidence", "EV", 1)[0]
            rev_id = _allocate_synthetic_ids(root / ".brain/reviews", "REV", 1)[0]
            p_path = _first_incomplete_phase_path(root)
            pid = _read_json(p_path)["id"]
            _write_json(root / f".brain/evidence/{ev_id}.json", _make_valid_evidence(ev_id, "verified", associated_refs=[pid]))
            _write_json(root / f".brain/reviews/{rev_id}.json", _make_valid_review(rev_id, "pass", [ev_id]))
            _write_json(p_path, _complete_phase_dict(_read_json(p_path), [ev_id], [rev_id]))
            report = _run_validator(root)
            self.assertTrue(report["passed"], report["findings"])

    def test_d02_02_completed_phase_pass_review_recorded_evidence_single_error(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = _make_fixture(Path(td))
            ev_ok, ev_rec = _allocate_synthetic_ids(root / ".brain/evidence", "EV", 2)
            rev_id = _allocate_synthetic_ids(root / ".brain/reviews", "REV", 1)[0]
            p_path = _first_incomplete_phase_path(root)
            pid = _read_json(p_path)["id"]
            _write_json(root / f".brain/evidence/{ev_ok}.json", _make_valid_evidence(ev_ok, "verified", associated_refs=[pid]))
            _write_json(root / f".brain/evidence/{ev_rec}.json", _make_valid_evidence(ev_rec, "recorded", associated_refs=[pid]))
            _write_json(root / f".brain/reviews/{rev_id}.json", _make_valid_review(rev_id, "pass", [ev_rec]))
            _write_json(p_path, _complete_phase_dict(_read_json(p_path), [ev_ok], [rev_id]))
            report = _run_validator(root)
            self.assertEqual(_error_code_counts(report), {"UNVERIFIED_REVIEW_EVIDENCE_REF": 1})
            finding = [f for f in report["findings"] if f["severity"] == "ERROR"][0]
            self.assertEqual(finding["path"], f".brain/reviews/{rev_id}.json")

    def test_d02_03_completed_phase_pass_review_all_unverified_statuses(self) -> None:
        for bad_status in ("draft", "recorded", "disputed", "invalidated"):
            with self.subTest(verification_status=bad_status), tempfile.TemporaryDirectory() as td:
                root = _make_fixture(Path(td))
                ev_ok, ev_bad = _allocate_synthetic_ids(root / ".brain/evidence", "EV", 2)
                rev_id = _allocate_synthetic_ids(root / ".brain/reviews", "REV", 1)[0]
                p_path = _first_incomplete_phase_path(root)
                pid = _read_json(p_path)["id"]
                _write_json(root / f".brain/evidence/{ev_ok}.json", _make_valid_evidence(ev_ok, "verified", associated_refs=[pid]))
                _write_json(root / f".brain/evidence/{ev_bad}.json", _make_valid_evidence(ev_bad, bad_status, associated_refs=[pid]))
                _write_json(root / f".brain/reviews/{rev_id}.json", _make_valid_review(rev_id, "pass", [ev_bad]))
                _write_json(p_path, _complete_phase_dict(_read_json(p_path), [ev_ok], [rev_id]))
                report = _run_validator(root)
                self.assertEqual(_error_code_counts(report), {"UNVERIFIED_REVIEW_EVIDENCE_REF": 1})

    def test_d02_04_completed_phase_non_passing_review_verified_evidence(self) -> None:
        for verdict in ("pending", "pass_with_conditions", "changes_requested", "fail"):
            with self.subTest(verdict=verdict), tempfile.TemporaryDirectory() as td:
                root = _make_fixture(Path(td))
                ev_ok = _allocate_synthetic_ids(root / ".brain/evidence", "EV", 1)[0]
                rev_id = _allocate_synthetic_ids(root / ".brain/reviews", "REV", 1)[0]
                p_path = _first_incomplete_phase_path(root)
                pid = _read_json(p_path)["id"]
                _write_json(root / f".brain/evidence/{ev_ok}.json", _make_valid_evidence(ev_ok, "verified", associated_refs=[pid]))
                _write_json(root / f".brain/reviews/{rev_id}.json", _make_valid_review(rev_id, verdict, [ev_ok]))
                _write_json(p_path, _complete_phase_dict(_read_json(p_path), [ev_ok], [rev_id]))
                report = _run_validator(root)
                self.assertEqual(_error_code_counts(report), {"NON_PASSING_REVIEW_REF": 1})

    def test_d02_05_completed_phase_non_passing_review_recorded_no_spurious_error(self) -> None:
        for verdict in ("pending", "pass_with_conditions", "changes_requested", "fail"):
            with self.subTest(verdict=verdict), tempfile.TemporaryDirectory() as td:
                root = _make_fixture(Path(td))
                ev_ok, ev_rec = _allocate_synthetic_ids(root / ".brain/evidence", "EV", 2)
                rev_id = _allocate_synthetic_ids(root / ".brain/reviews", "REV", 1)[0]
                p_path = _first_incomplete_phase_path(root)
                pid = _read_json(p_path)["id"]
                _write_json(root / f".brain/evidence/{ev_ok}.json", _make_valid_evidence(ev_ok, "verified", associated_refs=[pid]))
                _write_json(root / f".brain/evidence/{ev_rec}.json", _make_valid_evidence(ev_rec, "recorded", associated_refs=[pid]))
                _write_json(root / f".brain/reviews/{rev_id}.json", _make_valid_review(rev_id, verdict, [ev_rec]))
                _write_json(p_path, _complete_phase_dict(_read_json(p_path), [ev_ok], [rev_id]))
                report = _run_validator(root)
                self.assertEqual(
                    _error_code_counts(report),
                    {"NON_PASSING_REVIEW_REF": 1},
                    f"Unexpected spurious diagnostic for verdict={verdict}: {report['findings']}",
                )

    def test_d02_06_active_phase_pass_review_recorded_evidence_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = _make_fixture(Path(td))
            ev_rec = _allocate_synthetic_ids(root / ".brain/evidence", "EV", 1)[0]
            rev_id = _allocate_synthetic_ids(root / ".brain/reviews", "REV", 1)[0]
            p_path = _first_incomplete_phase_path(root)
            pid = _read_json(p_path)["id"]
            _write_json(root / f".brain/evidence/{ev_rec}.json", _make_valid_evidence(ev_rec, "recorded", associated_refs=[pid]))
            _write_json(root / f".brain/reviews/{rev_id}.json", _make_valid_review(rev_id, "pass", [ev_rec]))
            _write_json(p_path, _make_active_phase_dict(_read_json(p_path), ev_ids=[ev_rec], rev_ids=[rev_id]))
            report = _run_validator(root)
            self.assertEqual(_error_code_counts(report), {"UNVERIFIED_REVIEW_EVIDENCE_REF": 1})

    def test_d02_07_active_phase_non_passing_review_recorded_evidence_passes(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = _make_fixture(Path(td))
            ev_rec = _allocate_synthetic_ids(root / ".brain/evidence", "EV", 1)[0]
            rev_id = _allocate_synthetic_ids(root / ".brain/reviews", "REV", 1)[0]
            p_path = _first_incomplete_phase_path(root)
            pid = _read_json(p_path)["id"]
            _write_json(root / f".brain/evidence/{ev_rec}.json", _make_valid_evidence(ev_rec, "recorded", associated_refs=[pid]))
            _write_json(root / f".brain/reviews/{rev_id}.json", _make_valid_review(rev_id, "changes_requested", [ev_rec]))
            _write_json(p_path, _make_active_phase_dict(_read_json(p_path), ev_ids=[ev_rec], rev_ids=[rev_id]))
            report = _run_validator(root)
            self.assertTrue(report["passed"], report["findings"])

    def test_d02_08_historical_review_recorded_evidence_preserved(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = _make_fixture(Path(td))
            hist_path = next(
                pf for pf in sorted((root / ".brain/phases").glob("P*.json"))
                if _read_json(pf).get("status") == "historically_reported_completed"
            )
            hist = _read_json(hist_path)
            ev_rec = _allocate_synthetic_ids(root / ".brain/evidence", "EV", 1)[0]
            rev_id = _allocate_synthetic_ids(root / ".brain/reviews", "REV", 1)[0]
            _write_json(root / f".brain/evidence/{ev_rec}.json", _make_valid_evidence(ev_rec, "recorded", associated_refs=[hist["id"]]))
            _write_json(root / f".brain/reviews/{rev_id}.json", _make_valid_review(rev_id, "pass_with_conditions", [ev_rec]))
            hist["evidence_ids"] = [ev_rec]
            hist["review_ids"] = [rev_id]
            _write_json(hist_path, hist)
            report = _run_validator(root)
            self.assertTrue(report["passed"], report["findings"])

    def test_d02_09_completed_phase_pass_review_unrelated_verified_evidence(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = _make_fixture(Path(td))
            ev_ok, ev_unrel = _allocate_synthetic_ids(root / ".brain/evidence", "EV", 2)
            rev_id = _allocate_synthetic_ids(root / ".brain/reviews", "REV", 1)[0]
            p_path = _first_incomplete_phase_path(root)
            pid = _read_json(p_path)["id"]
            other_pid = "P59" if pid != "P59" else "P58"
            _write_json(root / f".brain/evidence/{ev_ok}.json", _make_valid_evidence(ev_ok, "verified", associated_refs=[pid]))
            _write_json(root / f".brain/evidence/{ev_unrel}.json", _make_valid_evidence(ev_unrel, "verified", associated_refs=[other_pid]))
            _write_json(root / f".brain/reviews/{rev_id}.json", _make_valid_review(rev_id, "pass", [ev_unrel]))
            _write_json(p_path, _complete_phase_dict(_read_json(p_path), [ev_ok], [rev_id]))
            report = _run_validator(root)
            self.assertEqual(_error_code_counts(report), {"UNRELATED_REVIEW_EVIDENCE_REF": 1})

    def test_d02_10_passing_review_missing_evidence_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = _make_fixture(Path(td))
            ev_missing = _allocate_synthetic_ids(root / ".brain/evidence", "EV", 1, start=9801)[0]
            rev_id = _allocate_synthetic_ids(root / ".brain/reviews", "REV", 1)[0]
            _write_json(root / f".brain/reviews/{rev_id}.json", _make_valid_review(rev_id, "pass", [ev_missing]))
            report = _run_validator(root)
            self.assertEqual(_error_code_counts(report), {"MISSING_REVIEW_EVIDENCE_REF": 1})

    def test_d02_11_multiple_reviews_same_unverified_evidence_each_flagged(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = _make_fixture(Path(td))
            ev_rec = _allocate_synthetic_ids(root / ".brain/evidence", "EV", 1)[0]
            rev1, rev2 = _allocate_synthetic_ids(root / ".brain/reviews", "REV", 2)
            _write_json(root / f".brain/evidence/{ev_rec}.json", _make_valid_evidence(ev_rec, "recorded"))
            _write_json(root / f".brain/reviews/{rev1}.json", _make_valid_review(rev1, "pass", [ev_rec]))
            _write_json(root / f".brain/reviews/{rev2}.json", _make_valid_review(rev2, "pass", [ev_rec]))
            report = _run_validator(root)
            self.assertEqual(_error_code_counts(report), {"UNVERIFIED_REVIEW_EVIDENCE_REF": 2})

    def test_d02_12_passing_review_mixed_evidence_flags_only_invalid(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = _make_fixture(Path(td))
            ev_ok, ev_rec = _allocate_synthetic_ids(root / ".brain/evidence", "EV", 2)
            rev_id = _allocate_synthetic_ids(root / ".brain/reviews", "REV", 1)[0]
            _write_json(root / f".brain/evidence/{ev_ok}.json", _make_valid_evidence(ev_ok, "verified"))
            _write_json(root / f".brain/evidence/{ev_rec}.json", _make_valid_evidence(ev_rec, "recorded"))
            _write_json(root / f".brain/reviews/{rev_id}.json", _make_valid_review(rev_id, "pass", [ev_ok, ev_rec]))
            report = _run_validator(root)
            self.assertEqual(_error_code_counts(report), {"UNVERIFIED_REVIEW_EVIDENCE_REF": 1})
            msg = [f["message"] for f in report["findings"] if f["code"] == "UNVERIFIED_REVIEW_EVIDENCE_REF"][0]
            self.assertIn(f"'{ev_rec}'", msg)
            self.assertNotIn(f"'{ev_ok}'", msg)

    def test_d02_13_shared_evidence_phase_and_review_distinct_obligations(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = _make_fixture(Path(td))
            ev_rec = _allocate_synthetic_ids(root / ".brain/evidence", "EV", 1)[0]
            rev_id = _allocate_synthetic_ids(root / ".brain/reviews", "REV", 1)[0]
            p_path = _first_incomplete_phase_path(root)
            pid = _read_json(p_path)["id"]
            _write_json(root / f".brain/evidence/{ev_rec}.json", _make_valid_evidence(ev_rec, "recorded", associated_refs=[pid]))
            _write_json(root / f".brain/reviews/{rev_id}.json", _make_valid_review(rev_id, "pass", [ev_rec]))
            _write_json(p_path, _complete_phase_dict(_read_json(p_path), [ev_rec], [rev_id]))
            report = _run_validator(root)
            self.assertEqual(
                _error_code_counts(report),
                {"UNVERIFIED_COMPLETION_EVIDENCE": 1, "UNVERIFIED_REVIEW_EVIDENCE_REF": 1},
            )

    def test_d02_14_live_p06_and_p07_closure_records_unaffected(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = _make_fixture(Path(td))
            report = _run_validator(root)
            self.assertTrue(report["passed"], report["findings"])


class TestMalformedDependenciesD03(unittest.TestCase):
    """D-03: Malformed dependency IDs must yield structured ERRORs, never TypeError."""

    def test_d03_01_malformed_dependency_elements_no_typeerror(self) -> None:
        bad_values = [
            ("nested_list", [[]]),
            ("dict", [{}]),
            ("none", [None]),
            ("bool", [True]),
            ("int", [123]),
            ("float", [1.5]),
            ("empty_str", [""]),
            ("whitespace_str", ["   "]),
            ("mixed_valid_and_list", ["P06", []]),
        ]
        for field in ("dependencies", "optional_dependencies"):
            for label, bad_val in bad_values:
                with self.subTest(field=field, case=label), tempfile.TemporaryDirectory() as td:
                    root = _make_fixture(Path(td))
                    p_path = _first_incomplete_phase_path(root)
                    p = _read_json(p_path)
                    p[field] = bad_val
                    _write_json(p_path, p)
                    report = _run_validator(root)
                    self.assertFalse(report["passed"])
                    self.assertIn("PHASE_SCHEMA_ERROR", _error_codes(report))

    def test_d03_02_malformed_dependency_collection_root_types(self) -> None:
        for field in ("dependencies", "optional_dependencies"):
            for label, bad_root in (("str", "P06"), ("dict", {}), ("null", None)):
                with self.subTest(field=field, root_type=label), tempfile.TemporaryDirectory() as td:
                    root = _make_fixture(Path(td))
                    p_path = _first_incomplete_phase_path(root)
                    p = _read_json(p_path)
                    p[field] = bad_root
                    _write_json(p_path, p)
                    report = _run_validator(root)
                    self.assertFalse(report["passed"])
                    self.assertIn("PHASE_SCHEMA_ERROR", _error_codes(report))

    def test_d03_03_valid_dependencies_positive_control(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = _make_fixture(Path(td))
            report = _run_validator(root)
            self.assertTrue(report["passed"], report["findings"])


class TestMalformedTaskIdsD04(unittest.TestCase):
    """D-04: Malformed task identifiers must yield structured ERRORs, never TypeError."""

    def test_d04_01_malformed_task_ids_and_entries_no_typeerror(self) -> None:
        bad_task_cases: list[tuple[str, Any]] = [
            ("task_id_list", [{"task_id": [], "title": "bad", "status": "planned"}]),
            ("task_id_dict", [{"task_id": {}, "title": "bad", "status": "planned"}]),
            ("task_id_null", [{"task_id": None, "title": "bad", "status": "planned"}]),
            ("task_id_bool", [{"task_id": True, "title": "bad", "status": "planned"}]),
            ("task_id_int", [{"task_id": 123, "title": "bad", "status": "planned"}]),
            ("task_id_empty", [{"task_id": "", "title": "bad", "status": "planned"}]),
            ("task_id_missing", [{"title": "bad", "status": "planned"}]),
            ("task_entry_non_object", ["not-an-object"]),
            ("tasks_root_str", "TASK-001"),
            ("tasks_root_dict", {}),
            ("tasks_root_null", None),
        ]
        for label, bad_tasks in bad_task_cases:
            with self.subTest(case=label), tempfile.TemporaryDirectory() as td:
                root = _make_fixture(Path(td))
                p_path = _first_incomplete_phase_path(root)
                p = _read_json(p_path)
                p["tasks"] = bad_tasks
                _write_json(p_path, p)
                report = _run_validator(root)
                self.assertFalse(report["passed"])
                self.assertIn("PHASE_SCHEMA_ERROR", _error_codes(report))

    def test_d04_02_mixed_valid_and_list_task_id_no_typeerror(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = _make_fixture(Path(td))
            p_path = _first_incomplete_phase_path(root)
            p = _read_json(p_path)
            p["tasks"].append({"task_id": [], "title": "bad", "status": "planned"})
            _write_json(p_path, p)
            report = _run_validator(root)
            self.assertFalse(report["passed"])
            self.assertIn("PHASE_SCHEMA_ERROR", _error_codes(report))


class TestNonFiniteAndOverflowJsonD05D06(unittest.TestCase):
    """D-05 & D-06 (BLOCKER): Reject NaN, Infinity, -Infinity, and float overflow."""

    def test_d05_01_load_json_strict_rejects_nonfinite_constants(self) -> None:
        cases = [
            ("bare_nan", "NaN"),
            ("bare_inf", "Infinity"),
            ("bare_neg_inf", "-Infinity"),
            ("obj_nan", '{"x": NaN}'),
            ("arr_inf", "[1, Infinity, 2]"),
            ("nested_neg_inf", '{"a": {"b": -Infinity}}'),
        ]
        with tempfile.TemporaryDirectory() as td:
            for label, raw in cases:
                with self.subTest(case=label):
                    fp = Path(td) / f"{label}.json"
                    fp.write_text(raw, encoding="utf-8")
                    with self.assertRaises(ValueError):
                        vg.load_json_strict(fp)

    def test_d05_02_end_to_end_evidence_nonfinite_rejected(self) -> None:
        for token in ("NaN", "Infinity", "-Infinity"):
            with self.subTest(token=token), tempfile.TemporaryDirectory() as td:
                root = _make_fixture(Path(td))
                ev_id = _allocate_synthetic_ids(root / ".brain/evidence", "EV", 1)[0]
                ev = _make_valid_evidence(ev_id, "recorded")
                ev["environment"]["free_disk_gib"] = "__TOKEN_PLACEHOLDER__"
                raw = json.dumps(ev, indent=2).replace('"__TOKEN_PLACEHOLDER__"', token)
                (root / f".brain/evidence/{ev_id}.json").write_text(raw + "\n", encoding="utf-8")
                report = _run_validator(root)
                self.assertFalse(report["passed"], f"Validator wrongly accepted {token}")
                self.assertEqual(report["exit_code"], 1)
                self.assertIn("MALFORMED_JSON", _error_codes(report))

    def test_d05_03_strings_nan_infinity_and_dup_keys_preserved(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            fp_str = Path(td) / "strings.json"
            fp_str.write_text('{"a": "NaN", "b": "Infinity", "c": "-Infinity", "d": 1.5}', encoding="utf-8")
            parsed = vg.load_json_strict(fp_str)
            self.assertEqual(parsed["a"], "NaN")
            self.assertEqual(parsed["b"], "Infinity")
            self.assertEqual(parsed["c"], "-Infinity")
            self.assertEqual(parsed["d"], 1.5)

            fp_dup = Path(td) / "dup.json"
            fp_dup.write_text('{"a": 1, "a": 2}', encoding="utf-8")
            with self.assertRaises(vg.DuplicateKeyError):
                vg.load_json_strict(fp_dup)

    def test_d06_01_load_json_strict_rejects_float_overflow(self) -> None:
        cases = [
            ("pos_1e999", "1e999"),
            ("neg_1e999", "-1e999"),
            ("pos_1e309", "1e309"),
            ("neg_1e309", "-1e309"),
            ("nested_overflow", '{"a": {"b": 1e999}}'),
            ("array_overflow", "[0, -1e999, 2]"),
        ]
        with tempfile.TemporaryDirectory() as td:
            for label, raw in cases:
                with self.subTest(case=label):
                    fp = Path(td) / f"{label}.json"
                    fp.write_text(raw, encoding="utf-8")
                    with self.assertRaises(ValueError):
                        vg.load_json_strict(fp)

    def test_d06_02_end_to_end_evidence_overflow_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = _make_fixture(Path(td))
            ev_id = _allocate_synthetic_ids(root / ".brain/evidence", "EV", 1)[0]
            ev = _make_valid_evidence(ev_id, "recorded")
            ev["environment"]["free_disk_gib"] = "__OVERFLOW__"
            raw = json.dumps(ev, indent=2).replace('"__OVERFLOW__"', "1e999")
            (root / f".brain/evidence/{ev_id}.json").write_text(raw + "\n", encoding="utf-8")
            report = _run_validator(root)
            self.assertFalse(report["passed"], "Validator wrongly accepted 1e999 overflow")
            self.assertEqual(report["exit_code"], 1)
            self.assertIn("MALFORMED_JSON", _error_codes(report))

    def test_d06_03_positive_numeric_controls_and_string_1e999(self) -> None:
        raw = (
            '{"z": 0, "nz": -0, "one": 1, "neg": -1, "zf": 0.0, "nzf": -0.0, '
            '"e0": 1e0, "e100": 1e100, "ne100": -1e100, '
            '"maxf": 1.7976931348623157e308, "small": 1e-308, '
            '"big_int": 99999999999999999999999999999999999999999, "str": "1e999"}'
        )
        with tempfile.TemporaryDirectory() as td:
            fp = Path(td) / "finite.json"
            fp.write_text(raw, encoding="utf-8")
            parsed = vg.load_json_strict(fp)
            self.assertEqual(parsed["big_int"], 99999999999999999999999999999999999999999)
            self.assertEqual(parsed["maxf"], 1.7976931348623157e308)
            self.assertEqual(parsed["str"], "1e999")


if __name__ == "__main__":
    unittest.main()
