#!/usr/bin/env python3
"""TDD RED tests for MARCUS-1 P08 cross-record referential integrity.

Status: TDD RED baseline (`TASK-002C-1`). Production module
`.brain/controller/cross_refs.py` does NOT exist yet.

Interface alignment & governance distinction:
- Prescribed by frozen SPEC-001 v1.0.0 (Sec. 11, 16): Cross-record reference
  relationships across all 8 record types (`phase`, `experiment`, `dataset`,
  `model`, `evidence`, `review`, `decision`, `checkpoint`), acyclic model
  lineage & decision supersession, completion proof (`verified` + associated
  `EV-*`, `pass` + independent `REV-*`), and safe `.brain/failures/` paths.
- Owner-approved extensions (`TASK-002C-1`, 2027-01-01 — pending future
  specification reconciliation; frozen SPEC-001 is NOT modified here):
  * Decision 1: Completed `experiment.evidence_ids` require `verified` evidence.
  * Decision 2: `invalid` `EXP-*` cannot qualify in `model.evaluation_refs`,
    while remaining permitted in `model.training_history` (historical lineage).
  * Decision 3: Context-sensitive missing references (mandatory/wrong-type/
    duplicate/ambiguous/missing-task-in-phase -> `ERROR`; omitted optional ->
    allowed; advisory `evidence.associated_refs` targeting an unpopulated record
    type -> `WARNING` mapped via machine-readable `INCOMPLETE_WARNING_CODES`;
    unresolved refs never satisfy mandatory completion).
  * Decision 4: `validate_governance.py` L843/L1258 fixes deferred to
    `TASK-002D`; these tests enforce intended behavior independently.
  * Decision 5: Current schemas enforced verbatim (`UD-###` and letter-suffixed
    `TASK-###[A-Z]` remain unsupported in `evidence.associated_refs`).
- Proposed public interface for `controller.cross_refs` (exact names are
  proposed, not prescribed by SPEC-001):
  * `RecordEntry(record_type: str, record_id: str, rel_path: str, data: dict)`
  * `RecordIndex`:
      - `by_type: dict[str, dict[str, list[RecordEntry]]]` (no silent overwrites)
      - `task_owners: dict[str, list[str]]` (task_id -> sorted unique phase_ids)
      - `duplicate_keys: set[tuple[str, str]]`
      - `load_errors: list[dict[str, str]]`
      - `resolve(record_type: str, record_id: str) -> tuple[RecordEntry | None, str]`
        returning `(entry, "ok") | (None, "missing") | (None, "ambiguous")`
  * `INCOMPLETE_WARNING_CODES: frozenset[str]` (proposed machine-readable
    incomplete-validation code registry, e.g., `frozenset({"UNPOPULATED_TARGET_TYPE"})`,
    avoiding English-message parsing and requiring no extra field on the shared
    `validate_governance.Finding` dict contract).
  * `build_record_index(repo_root: Path) -> RecordIndex`
  * `validate_cross_references(index: RecordIndex, *, repo_root: Path | None = None) -> list[dict[str, str]]`
    returning deterministically sorted finding dicts
    `{severity, category, code, path, message}` without mutating inputs.

Proposed stable error / warning codes:
- Indexing: `DUPLICATE_RECORD_ID`, `AMBIGUOUS_REFERENCE`,
  `FILENAME_ID_MISMATCH`, `INVALID_RECORD_ID`, `INVALID_RECORD_TYPE`,
  `RECORD_TYPE_MISMATCH`, `MALFORMED_JSON`, `DUPLICATE_JSON_KEY`
- Foreign keys: `MISSING_PHASE_REF`, `MISSING_DEPENDENCY`,
  `MISSING_OPTIONAL_DEPENDENCY`, `MISSING_DATASET_REF`, `MISSING_MODEL_REF`,
  `MISSING_EVIDENCE_REF`, `MISSING_CHECKPOINT_REF`, `MISSING_EXPERIMENT_REF`,
  `MISSING_REVIEW_REF`, `MISSING_REVIEW_EVIDENCE_REF`, `MISSING_DECISION_REF`,
  `MISSING_EVALUATION_REF`, `MISSING_ASSOCIATED_REF`, `WRONG_TARGET_TYPE`
- Associations & completion: `UNVERIFIED_COMPLETION_EVIDENCE`,
  `UNVERIFIED_REVIEW_EVIDENCE_REF`, `UNRELATED_EVIDENCE_REF`,
  `UNRELATED_REVIEW_EVIDENCE_REF`, `NON_PASSING_REVIEW_REF`,
  `NON_INDEPENDENT_REVIEW_REF`, `INVALID_EXPERIMENT_EVALUATION_REF`,
  `AMBIGUOUS_ASSOCIATED_REF`, `MISSING_TASK_IN_PHASE`,
  `INVALID_ASSOCIATED_REF`, `UNPOPULATED_TARGET_TYPE` (WARNING)
- Cycles & paths: `MODEL_SELF_PARENT`, `MODEL_LINEAGE_CYCLE`,
  `DECISION_SELF_SUPERSESSION`, `DECISION_SUPERSESSION_CYCLE`,
  `FAILURE_REPORT_MISSING`, `PATH_TRAVERSAL_BLOCKED`

Note: No Git revision verification, SHA-256 artifact hashing, retention
policy, resource accounting, or release-gate logic is tested here.

Uses lazy imports so `unittest` discovers every individual test method even
before `.brain/controller/cross_refs.py` is implemented (RED phase).

Run with project .venv Python:
    .\\.venv\\Scripts\\python.exe -B -m unittest discover -s .brain/controller/tests -p "test_cross_refs.py" -v
"""

from __future__ import annotations

import copy
import json
import sys
import tempfile
import unittest
from collections import Counter
from pathlib import Path
from types import ModuleType
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[3]
BRAIN_DIR = REPO_ROOT / ".brain"

RECORD_DIRS: dict[str, str] = {
    "phase": "phases",
    "experiment": "experiments",
    "dataset": "datasets",
    "model": "models",
    "evidence": "evidence",
    "review": "reviews",
    "decision": "decisions",
    "checkpoint": "checkpoints",
}


def _load_cross_refs() -> ModuleType:
    """Lazy-import `controller.cross_refs` so unittest discovers all tests in RED."""
    if str(BRAIN_DIR) not in sys.path:
        sys.path.insert(0, str(BRAIN_DIR))
    from controller import cross_refs  # type: ignore[import-not-found]

    return cross_refs


def _make_repo(base: Path, *, with_optional_dirs: bool = False) -> Path:
    """Create a minimal isolated MARCUS-1 repository layout."""
    repo = base / "repo"
    (repo / ".brain" / "phases").mkdir(parents=True)
    (repo / ".brain" / "templates").mkdir(parents=True)
    (repo / ".brain" / "CONSTITUTION.md").write_text("# Constitution\n", encoding="utf-8")
    if with_optional_dirs:
        for dname in RECORD_DIRS.values():
            (repo / ".brain" / dname).mkdir(parents=True, exist_ok=True)
    return repo


def _write_record(repo: Path, record_type: str, filename: str, data: Any) -> Path:
    """Write a JSON record into the operational directory for `record_type`."""
    d = repo / ".brain" / RECORD_DIRS[record_type]
    d.mkdir(parents=True, exist_ok=True)
    path = d / filename
    path.write_text(json.dumps(data, indent=2), encoding="utf-8")
    return path


def _write_raw(repo: Path, rel_path: str, content: str) -> Path:
    """Write arbitrary text at a repo-relative path."""
    path = repo / rel_path
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")
    return path


# ---------------------------------------------------------------------------
# Schema-valid synthetic record builders (verified offline against 8 schemas)
# ---------------------------------------------------------------------------


def _mk_phase(
    phase_id: str = "P10",
    *,
    status: str = "planned",
    dependencies: list[str] | None = None,
    optional_dependencies: list[str] | None = None,
    task_ids: list[str] | None = None,
    task_status: str | None = None,
    evidence_ids: list[str] | None = None,
    review_ids: list[str] | None = None,
    independent_review_required: bool = True,
    completed_at: str | None = None,
    historical_completion: dict[str, Any] | None = None,
) -> dict[str, Any]:
    t_ids = task_ids if task_ids is not None else ["TASK-001"]
    eff_t_status = task_status or ("completed" if status == "completed" else "planned")
    rec: dict[str, Any] = {
        "schema_version": "1.1.0",
        "record_type": "phase",
        "id": phase_id,
        "title": f"Synthetic Phase {phase_id}",
        "release_tier": "CORE",
        "objectives": [f"Objective for {phase_id}"],
        "dependencies": list(dependencies or []),
        "optional_dependencies": list(optional_dependencies or []),
        "status": status,
        "tasks": [
            {"task_id": tid, "title": f"Task {tid}", "status": eff_t_status}
            for tid in t_ids
        ],
        "acceptance_criteria": ["Criterion met"],
        "required_evidence": ["Unit test output"],
        "learning_objectives": ["Understand contracts"],
        "review_requirements": {
            "independent_review_required": independent_review_required,
            "owner_approval_required": False,
        },
        "completion_conditions": [
            {"description": "Done", "met": status == "completed"}
        ],
    }
    if evidence_ids is not None:
        rec["evidence_ids"] = list(evidence_ids)
    if review_ids is not None:
        rec["review_ids"] = list(review_ids)
    if status == "completed":
        rec["completed_at"] = completed_at or "2027-01-01T12:10:00Z"
    elif completed_at is not None:
        rec["completed_at"] = completed_at
    if status == "historically_reported_completed":
        rec["historical_completion"] = historical_completion or {
            "reported_source": "Historical setup log",
            "evidence_verified": False,
        }
    return rec


def _mk_evidence(
    ev_id: str = "EV-900",
    *,
    associated_refs: list[str] | None = None,
    verification_status: str = "verified",
    outcome: str = "pass",
) -> dict[str, Any]:
    rec: dict[str, Any] = {
        "schema_version": "1.0.0",
        "record_type": "evidence",
        "id": ev_id,
        "associated_refs": list(associated_refs if associated_refs is not None else ["P10"]),
        "evidence_type": "unit_test",
        "execution_command": "python -B -m unittest",
        "environment": {
            "os": "Windows 11",
            "python_executable": "python",
            "python_version": "3.12.16",
        },
        "timestamp": "2027-01-01T12:00:00Z",
        "result": {"outcome": outcome, "summary": f"Result for {ev_id}"},
        "artifacts": [],
        "verification_status": verification_status,
        "verified_by": "external-reviewer" if verification_status == "verified" else None,
        "verified_at": "2027-01-01T12:01:00Z" if verification_status == "verified" else None,
    }
    return rec


def _mk_review(
    rev_id: str = "REV-900",
    *,
    verdict: str = "pass",
    is_independent: bool = True,
    supporting_evidence_ids: list[str] | None = None,
    reviewer_kind: str = "separate_agent",
) -> dict[str, Any]:
    return {
        "schema_version": "1.0.0",
        "record_type": "review",
        "id": rev_id,
        "reviewer": {"identity_or_role": "External Reviewer", "kind": reviewer_kind},
        "independent_review": {
            "is_independent": is_independent,
            "declaration": "Independent review declaration",
        },
        "reviewed_revision": {"git_commit": "abcdef1"},
        "verification_methods": ["unit_test_execution"],
        "findings": [],
        "supporting_evidence_ids": list(supporting_evidence_ids or []),
        "verdict": verdict,
        "required_corrections": ["Fix issue"] if verdict in ("changes_requested", "fail") else [],
        "reviewed_at": "2027-01-01T12:05:00Z",
    }


def _mk_dataset(
    ds_id: str = "DS-TEST-01",
    *,
    status: str = "proposed",
    evidence_ids: list[str] | None = None,
    contamination_checks: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    rec: dict[str, Any] = {
        "schema_version": "1.0.0",
        "record_type": "dataset",
        "id": ds_id,
        "name": f"Dataset {ds_id}",
        "status": status,
        "source": {"origin": "synthetic-unit-test", "revision": "v1"},
        "license": {
            "name": "Apache-2.0",
            "spdx_id": "Apache-2.0",
            "usage_conditions": "Test fixture only",
            "verified": True,
        },
        "provenance": {
            "lineage_summary": "Synthetic test corpus",
            "pii_risk": "none_known",
            "known_risks": [],
        },
    }
    if evidence_ids is not None:
        rec["evidence_ids"] = list(evidence_ids)
    if contamination_checks is not None:
        rec["contamination_checks"] = list(contamination_checks)
    return rec


def _mk_model(
    model_id: str = "MDL-TEST-01",
    *,
    status: str = "planned",
    parent_model_id: str | None = None,
    init_method: str = "random_init",
    training_history: list[dict[str, Any]] | None = None,
    evaluation_refs: list[str] | None = None,
    independent_review_id: str | None = None,
) -> dict[str, Any]:
    rec: dict[str, Any] = {
        "schema_version": "1.0.0",
        "record_type": "model",
        "id": model_id,
        "name": f"Model {model_id}",
        "family_tier": "pico",
        "status": status,
        "parent_model_id": parent_model_id,
        "parameter_count": 500000 if status in ("training", "evaluating", "verified", "released") else None,
        "architecture": {"paradigm": "decoder_only_causal_transformer"},
        "tokenizer_ref": (
            {"path": "tokenizer/test.json", "independent_marcus_tokenizer": True}
            if status in ("training", "evaluating", "verified", "released")
            else None
        ),
        "initialization": {
            "method": init_method,
            "pretrained_weights_used": False,
            "seed": 42,
        },
        "known_limitations": ["Synthetic model fixture"] if status == "released" else [],
        "release_readiness": {
            "ready_for_release": status == "released",
            "owner_approved": status == "released",
            "owner_approval_ref": "ADR-900" if status == "released" else None,
            "independent_review_id": independent_review_id,
            "model_card_path": "docs/card.md" if status == "released" else None,
            "license_spdx": "Apache-2.0" if status == "released" else None,
            "weight_sha256": ("a" * 64) if status == "released" else None,
        },
    }
    if training_history is not None:
        rec["training_history"] = list(training_history)
    if evaluation_refs is not None:
        rec["evaluation_refs"] = list(evaluation_refs)
    return rec


def _mk_experiment(
    exp_id: str = "EXP-900",
    *,
    status: str = "planned",
    phase_id: str | None = None,
    dataset_ids: list[str] | None = None,
    model_id: str | None = None,
    evidence_ids: list[str] | None = None,
    checkpoint_ids: list[str] | None = None,
    failure_report_ref: str | None = None,
    invalidation_reason: str | None = None,
) -> dict[str, Any]:
    model_cfg: dict[str, Any] = {"config_path": "configs/models/pico.yaml"}
    if model_id is not None:
        model_cfg["model_id"] = model_id
    rec: dict[str, Any] = {
        "schema_version": "1.0.0",
        "record_type": "experiment",
        "id": exp_id,
        "title": f"Experiment {exp_id}",
        "status": status,
        "hypothesis": {
            "statement": "Synthetic hypothesis",
            "success_criteria": "Loss decreases",
        },
        "research_question": "RQ1",
        "baseline_ref": "baseline-v0",
        "candidate_description": "Candidate run",
        "controlled_variables": {"seed": 42},
        "dataset_refs": [
            {"dataset_id": did, "role": "train"}
            for did in (dataset_ids if dataset_ids is not None else ["DS-TEST-01"])
        ],
        "model_config": model_cfg,
        "random_seed": 42,
        "resource_budget": {
            "max_gpu_minutes": 5,
            "max_disk_write_gib": 0.2,
            "min_free_disk_gib_reserve": 8,
            "max_attempts": 1,
            "is_main_pretraining": False,
            "owner_approval_required": False,
        },
    }
    if phase_id is not None:
        rec["phase_id"] = phase_id
    if evidence_ids is not None:
        rec["evidence_ids"] = list(evidence_ids)
    if checkpoint_ids is not None:
        rec["checkpoint_ids"] = list(checkpoint_ids)
    if status == "completed":
        rec["results"] = {"summary": "OK", "hypothesis_outcome": "supported"}
        rec["evaluation_metrics"] = [
            {"name": "bpb", "split": "validation", "value": 1.5, "higher_is_better": False}
        ]
        rec["limitations"] = ["Synthetic run"]
        rec["final_decision"] = "Keep"
        rec["completed_at"] = "2027-01-01T12:15:00Z"
        if "evidence_ids" not in rec:
            rec["evidence_ids"] = []
    elif status == "failed":
        rec["failure_report_ref"] = failure_report_ref
        rec["final_decision"] = "Investigate"
    elif status == "invalid":
        rec["failure_report_ref"] = failure_report_ref
        rec["invalidation_reason"] = invalidation_reason or "Eval leakage in synthetic fixture"
        rec["final_decision"] = "Exclude metrics"
    elif failure_report_ref is not None:
        rec["failure_report_ref"] = failure_report_ref
    return rec


def _mk_decision(
    dec_id: str = "ADR-900",
    *,
    status: str = "proposed",
    superseded_decisions: list[str] | None = None,
    superseded_by: str | None = None,
    evidence_ids: list[str] | None = None,
) -> dict[str, Any]:
    rec: dict[str, Any] = {
        "schema_version": "1.0.0",
        "record_type": "decision",
        "id": dec_id,
        "title": f"Decision {dec_id}",
        "status": status,
        "context": "Synthetic ADR context",
        "alternatives": [{"option": "A", "tradeoffs": "None"}],
        "approval_status": "owner_approved" if status == "accepted" else "pending",
        "superseded_decisions": list(superseded_decisions or []),
        "superseded_by": superseded_by,
    }
    if status == "accepted":
        rec["chosen_approach"] = "Option A"
        rec["rationale"] = "Best fit"
        rec["consequences"] = ["Recorded"]
        rec["approved_by"] = "Aditya Kumar Sharma"
        rec["approved_at"] = "2027-01-01T12:00:00Z"
    if evidence_ids is not None:
        rec["evidence_ids"] = list(evidence_ids)
    return rec


def _mk_checkpoint(
    ckpt_id: str = "CKPT-TEST-01",
    *,
    model_id: str = "MDL-TEST-01",
    experiment_id: str = "EXP-900",
    status: str = "saved",
    retention_role: str = "latest",
    recovery_evidence_id: str | None = None,
    failure_report_ref: str | None = None,
) -> dict[str, Any]:
    rec: dict[str, Any] = {
        "schema_version": "1.0.0",
        "record_type": "checkpoint",
        "id": ckpt_id,
        "model_id": model_id,
        "experiment_id": experiment_id,
        "status": status,
        "retention_role": retention_role,
        "training_step": 100,
        "tokens_processed": 10000,
        "created_at": "2027-01-01T12:00:00Z",
    }
    if recovery_evidence_id is not None:
        rec["recovery_verification"] = {
            "verified": True,
            "verified_at": "2027-01-01T12:05:00Z",
            "method": "reload_test",
            "evidence_id": recovery_evidence_id,
        }
    if failure_report_ref is not None:
        rec["failure_report_ref"] = failure_report_ref
    return rec


def _assert_has_finding(
    testcase: unittest.TestCase,
    findings: list[dict[str, str]],
    *,
    severity: str,
    code: str,
    path_contains: str | None = None,
    msg_contains: str | None = None,
) -> dict[str, str]:
    """Assert an exact matching finding exists (severity + code + optional path/msg)."""
    matches = [
        f
        for f in findings
        if f.get("severity") == severity
        and f.get("code") == code
        and (path_contains is None or path_contains in f.get("path", ""))
        and (msg_contains is None or msg_contains in f.get("message", ""))
    ]
    testcase.assertTrue(
        bool(matches),
        f"Expected finding severity={severity!r} code={code!r} "
        f"path_contains={path_contains!r} msg_contains={msg_contains!r}; "
        f"got: {findings}",
    )
    return matches[0]


def _assert_only_codes(
    testcase: unittest.TestCase,
    findings: list[dict[str, str]],
    expected_codes: set[str],
    *,
    severity: str = "ERROR",
) -> None:
    """Ensure no unrelated findings of `severity` mask or piggyback a test."""
    actual = {f["code"] for f in findings if f.get("severity") == severity}
    testcase.assertEqual(
        actual,
        expected_codes,
        f"Expected exact {severity} codes {sorted(expected_codes)}, got {sorted(actual)}; "
        f"all findings: {findings}",
    )


def _assert_code_counts(
    testcase: unittest.TestCase,
    findings: list[dict[str, str]],
    expected_counts: dict[str, int],
    *,
    severity: str = "ERROR",
) -> None:
    """Assert exact finding-code multiplicities via Counter (catches dup/missing emits)."""
    actual = Counter(f["code"] for f in findings if f.get("severity") == severity)
    testcase.assertEqual(
        actual,
        Counter(expected_counts),
        f"Expected exact {severity} code counts {dict(sorted(expected_counts.items()))}, "
        f"got {dict(sorted(actual.items()))}; all findings: {findings}",
    )


# ---------------------------------------------------------------------------
# GROUP A — Record Indexing
# ---------------------------------------------------------------------------


class TestRecordIndexing(unittest.TestCase):
    """GROUP A: Deterministic indexing, duplicates, malformed records, templates."""

    def test_a01_empty_repository_indexes_cleanly(self) -> None:
        cr = _load_cross_refs()
        with tempfile.TemporaryDirectory() as td:
            repo = _make_repo(Path(td))
            idx = cr.build_record_index(repo)
            self.assertEqual(idx.load_errors, [])
            self.assertEqual(idx.duplicate_keys, set())
            for rtype in RECORD_DIRS:
                self.assertEqual(idx.by_type.get(rtype, {}), {})
            findings = cr.validate_cross_references(idx, repo_root=repo)
            self.assertEqual(findings, [])

    def test_a02_single_valid_record_indexed(self) -> None:
        cr = _load_cross_refs()
        with tempfile.TemporaryDirectory() as td:
            repo = _make_repo(Path(td))
            _write_record(repo, "phase", "P10.json", _mk_phase("P10"))
            idx = cr.build_record_index(repo)
            self.assertEqual(idx.load_errors, [])
            entry, status = idx.resolve("phase", "P10")
            self.assertEqual(status, "ok")
            self.assertIsNotNone(entry)
            self.assertEqual(entry.record_id, "P10")
            self.assertEqual(entry.record_type, "phase")
            self.assertEqual(entry.rel_path, ".brain/phases/P10.json")

    def test_a03_multiple_record_types_indexed(self) -> None:
        cr = _load_cross_refs()
        with tempfile.TemporaryDirectory() as td:
            repo = _make_repo(Path(td), with_optional_dirs=True)
            _write_record(repo, "phase", "P10.json", _mk_phase("P10"))
            _write_record(repo, "dataset", "DS-TEST-01.json", _mk_dataset("DS-TEST-01"))
            _write_record(repo, "model", "MDL-TEST-01.json", _mk_model("MDL-TEST-01"))
            _write_record(repo, "experiment", "EXP-900.json", _mk_experiment("EXP-900", phase_id="P10", dataset_ids=["DS-TEST-01"], model_id="MDL-TEST-01"))
            _write_record(repo, "evidence", "EV-900.json", _mk_evidence("EV-900", associated_refs=["P10"]))
            _write_record(repo, "review", "REV-900.json", _mk_review("REV-900", supporting_evidence_ids=["EV-900"]))
            _write_record(repo, "decision", "ADR-900.json", _mk_decision("ADR-900"))
            _write_record(repo, "checkpoint", "CKPT-TEST-01.json", _mk_checkpoint("CKPT-TEST-01"))
            idx = cr.build_record_index(repo)
            self.assertEqual(idx.load_errors, [])
            for rtype in RECORD_DIRS:
                self.assertEqual(sum(len(v) for v in idx.by_type[rtype].values()), 1)

    def test_a04_duplicate_ids_two_files_preserved_no_overwrite(self) -> None:
        cr = _load_cross_refs()
        with tempfile.TemporaryDirectory() as td:
            repo = _make_repo(Path(td))
            _write_record(repo, "evidence", "EV-900.json", _mk_evidence("EV-900", verification_status="recorded"))
            _write_record(repo, "evidence", "EV-900-DUP.json", _mk_evidence("EV-900", verification_status="verified"))
            idx = cr.build_record_index(repo)
            self.assertIn(("evidence", "EV-900"), idx.duplicate_keys)
            entries = idx.by_type["evidence"]["EV-900"]
            self.assertEqual(len(entries), 2)
            self.assertEqual([e.rel_path for e in entries], [".brain/evidence/EV-900-DUP.json", ".brain/evidence/EV-900.json"])
            resolved, status = idx.resolve("evidence", "EV-900")
            self.assertIsNone(resolved)
            self.assertEqual(status, "ambiguous")
            findings = cr.validate_cross_references(idx, repo_root=repo)
            dup = _assert_has_finding(self, findings, severity="ERROR", code="DUPLICATE_RECORD_ID", msg_contains="EV-900")
            self.assertIn("EV-900-DUP.json", dup["message"])
            self.assertIn("EV-900.json", dup["message"])

    def test_a05_duplicate_ids_three_files_all_preserved(self) -> None:
        cr = _load_cross_refs()
        with tempfile.TemporaryDirectory() as td:
            repo = _make_repo(Path(td))
            for fn in ("EV-901.json", "EV-901-A.json", "EV-901-B.json"):
                _write_record(repo, "evidence", fn, _mk_evidence("EV-901", verification_status="recorded"))
            idx = cr.build_record_index(repo)
            self.assertEqual(len(idx.by_type["evidence"]["EV-901"]), 3)
            self.assertIn(("evidence", "EV-901"), idx.duplicate_keys)
            findings = cr.validate_cross_references(idx, repo_root=repo)
            dup = _assert_has_finding(self, findings, severity="ERROR", code="DUPLICATE_RECORD_ID", msg_contains="EV-901")
            for fn in ("EV-901.json", "EV-901-A.json", "EV-901-B.json"):
                self.assertIn(fn, dup["message"])

    def test_a06_filename_internal_id_mismatch_reported(self) -> None:
        cr = _load_cross_refs()
        with tempfile.TemporaryDirectory() as td:
            repo = _make_repo(Path(td))
            _write_record(repo, "dataset", "DS-WRONG-NAME.json", _mk_dataset("DS-REAL-01"))
            idx = cr.build_record_index(repo)
            _assert_has_finding(
                self,
                idx.load_errors,
                severity="ERROR",
                code="FILENAME_ID_MISMATCH",
                path_contains="DS-WRONG-NAME.json",
                msg_contains="DS-REAL-01",
            )

    def test_a07_deterministic_indexing_order(self) -> None:
        cr = _load_cross_refs()
        with tempfile.TemporaryDirectory() as td:
            repo = _make_repo(Path(td))
            for pid in ("P13", "P10", "P12", "P11"):
                _write_record(repo, "phase", f"{pid}.json", _mk_phase(pid))
            idx1 = cr.build_record_index(repo)
            idx2 = cr.build_record_index(repo)
            self.assertEqual(list(idx1.by_type["phase"].keys()), list(idx2.by_type["phase"].keys()))
            self.assertEqual(
                [e.rel_path for v in idx1.by_type["phase"].values() for e in v],
                [e.rel_path for v in idx2.by_type["phase"].values() for e in v],
            )

    def test_a08_forward_references_across_types_resolve(self) -> None:
        cr = _load_cross_refs()
        with tempfile.TemporaryDirectory() as td:
            repo = _make_repo(Path(td))
            # P10 references EV-999 and REV-999 (alphabetically after P10)
            _write_record(repo, "phase", "P10.json", _mk_phase("P10", status="completed", evidence_ids=["EV-999"], review_ids=["REV-999"]))
            _write_record(repo, "evidence", "EV-999.json", _mk_evidence("EV-999", associated_refs=["P10"]))
            _write_record(repo, "review", "REV-999.json", _mk_review("REV-999", supporting_evidence_ids=["EV-999"]))
            # ADR-100 supersedes ADR-200 loaded later
            _write_record(repo, "decision", "ADR-100.json", _mk_decision("ADR-100", status="superseded", superseded_by="ADR-200"))
            _write_record(repo, "decision", "ADR-200.json", _mk_decision("ADR-200", status="accepted", superseded_decisions=["ADR-100"]))
            idx = cr.build_record_index(repo)
            self.assertEqual(idx.load_errors, [])
            self.assertEqual(cr.validate_cross_references(idx, repo_root=repo), [])

    def test_a09_malformed_unhashable_and_missing_ids_do_not_crash(self) -> None:
        cr = _load_cross_refs()
        with tempfile.TemporaryDirectory() as td:
            repo = _make_repo(Path(td))
            bad_ids: list[Any] = [[], {}, None, 123, ""]
            for i, bad in enumerate(bad_ids):
                rec = _mk_dataset(f"DS-BAD-{i:02d}")
                rec["id"] = bad
                _write_record(repo, "dataset", f"DS-BAD-{i:02d}.json", rec)
            missing = _mk_dataset("DS-NO-ID")
            del missing["id"]
            _write_record(repo, "dataset", "DS-NO-ID.json", missing)

            idx = cr.build_record_index(repo)
            self.assertEqual(len(idx.load_errors), 6)
            for i in range(5):
                _assert_has_finding(
                    self, idx.load_errors, severity="ERROR", code="INVALID_RECORD_ID", path_contains=f"DS-BAD-{i:02d}.json"
                )
            _assert_has_finding(
                self, idx.load_errors, severity="ERROR", code="INVALID_RECORD_ID", path_contains="DS-NO-ID.json"
            )
            _ = cr.validate_cross_references(idx, repo_root=repo)

    def test_a10_non_object_json_root_and_invalid_json_captured(self) -> None:
        cr = _load_cross_refs()
        with tempfile.TemporaryDirectory() as td:
            repo = _make_repo(Path(td))
            _write_raw(repo, ".brain/evidence/EV-LIST.json", "[]")
            _write_raw(repo, ".brain/evidence/EV-BROKEN.json", "{bad json")
            _write_raw(repo, ".brain/evidence/EV-DUPKEY.json", '{"id": "EV-DUPKEY", "id": "EV-DUPKEY"}')
            idx = cr.build_record_index(repo)
            _assert_has_finding(self, idx.load_errors, severity="ERROR", code="INVALID_RECORD_TYPE", path_contains="EV-LIST.json")
            _assert_has_finding(self, idx.load_errors, severity="ERROR", code="MALFORMED_JSON", path_contains="EV-BROKEN.json")
            _assert_has_finding(self, idx.load_errors, severity="ERROR", code="DUPLICATE_JSON_KEY", path_contains="EV-DUPKEY.json")

    def test_a11_unsupported_record_type_in_directory_reported(self) -> None:
        cr = _load_cross_refs()
        with tempfile.TemporaryDirectory() as td:
            repo = _make_repo(Path(td))
            wrong = _mk_dataset("DS-TEST-01")
            wrong["record_type"] = "model"
            _write_record(repo, "dataset", "DS-TEST-01.json", wrong)
            idx = cr.build_record_index(repo)
            _assert_has_finding(
                self, idx.load_errors, severity="ERROR", code="RECORD_TYPE_MISMATCH", path_contains="DS-TEST-01.json"
            )

    def test_a12_templates_excluded_from_operational_index(self) -> None:
        cr = _load_cross_refs()
        with tempfile.TemporaryDirectory() as td:
            repo = _make_repo(Path(td))
            _write_raw(repo, ".brain/templates/EV-900.json", json.dumps(_mk_evidence("EV-900")))
            idx = cr.build_record_index(repo)
            self.assertEqual(idx.by_type.get("evidence", {}), {})
            self.assertEqual(idx.resolve("evidence", "EV-900"), (None, "missing"))

    def test_a13_source_records_preserved_unmodified(self) -> None:
        cr = _load_cross_refs()
        with tempfile.TemporaryDirectory() as td:
            repo = _make_repo(Path(td))
            _write_record(repo, "phase", "P10.json", _mk_phase("P10"))
            _write_record(repo, "evidence", "EV-900.json", _mk_evidence("EV-900", associated_refs=["P10"]))
            before_files = {p: p.read_bytes() for p in repo.rglob("*.json")}
            idx = cr.build_record_index(repo)
            snap = copy.deepcopy(idx.by_type["evidence"]["EV-900"][0].data)
            _ = cr.validate_cross_references(idx, repo_root=repo)
            self.assertEqual(idx.by_type["evidence"]["EV-900"][0].data, snap)
            after_files = {p: p.read_bytes() for p in repo.rglob("*.json")}
            self.assertEqual(before_files, after_files)


# ---------------------------------------------------------------------------
# GROUP B — Phase References
# ---------------------------------------------------------------------------


class TestPhaseReferences(unittest.TestCase):
    """GROUP B: Phase dependencies, completion proofs, associations, historical."""

    def test_b01_valid_mandatory_and_optional_dependencies(self) -> None:
        cr = _load_cross_refs()
        with tempfile.TemporaryDirectory() as td:
            repo = _make_repo(Path(td))
            _write_record(repo, "phase", "P10.json", _mk_phase("P10"))
            _write_record(repo, "phase", "P11.json", _mk_phase("P11"))
            _write_record(repo, "phase", "P12.json", _mk_phase("P12", dependencies=["P10"], optional_dependencies=["P11"]))
            idx = cr.build_record_index(repo)
            self.assertEqual(cr.validate_cross_references(idx, repo_root=repo), [])

    def test_b02_missing_mandatory_dependency(self) -> None:
        cr = _load_cross_refs()
        with tempfile.TemporaryDirectory() as td:
            repo = _make_repo(Path(td))
            _write_record(repo, "phase", "P10.json", _mk_phase("P10", dependencies=["P88"]))
            idx = cr.build_record_index(repo)
            findings = cr.validate_cross_references(idx, repo_root=repo)
            _assert_code_counts(self, findings, {"MISSING_DEPENDENCY": 1})
            _assert_has_finding(self, findings, severity="ERROR", code="MISSING_DEPENDENCY", path_contains="P10.json", msg_contains="P88")

    def test_b03_missing_optional_dependency(self) -> None:
        cr = _load_cross_refs()
        with tempfile.TemporaryDirectory() as td:
            repo = _make_repo(Path(td))
            _write_record(repo, "phase", "P10.json", _mk_phase("P10", optional_dependencies=["P89"]))
            idx = cr.build_record_index(repo)
            findings = cr.validate_cross_references(idx, repo_root=repo)
            _assert_code_counts(self, findings, {"MISSING_OPTIONAL_DEPENDENCY": 1})
            _assert_has_finding(self, findings, severity="ERROR", code="MISSING_OPTIONAL_DEPENDENCY", path_contains="P10.json", msg_contains="P89")

    def test_b04_completed_phase_verified_associated_evidence_and_passing_review(self) -> None:
        cr = _load_cross_refs()
        with tempfile.TemporaryDirectory() as td:
            repo = _make_repo(Path(td))
            _write_record(repo, "evidence", "EV-900.json", _mk_evidence("EV-900", associated_refs=["P10"]))
            _write_record(repo, "review", "REV-900.json", _mk_review("REV-900", supporting_evidence_ids=["EV-900"]))
            _write_record(repo, "phase", "P10.json", _mk_phase("P10", status="completed", evidence_ids=["EV-900"], review_ids=["REV-900"]))
            idx = cr.build_record_index(repo)
            self.assertEqual(cr.validate_cross_references(idx, repo_root=repo), [])

    def test_b05_completed_phase_unverified_evidence_rejected(self) -> None:
        cr = _load_cross_refs()
        for bad_status in ("draft", "recorded", "disputed", "invalidated"):
            with self.subTest(verification_status=bad_status), tempfile.TemporaryDirectory() as td:
                repo = _make_repo(Path(td))
                _write_record(repo, "evidence", "EV-900.json", _mk_evidence("EV-900", associated_refs=["P10"], verification_status=bad_status))
                _write_record(repo, "phase", "P10.json", _mk_phase("P10", status="completed", evidence_ids=["EV-900"], independent_review_required=False))
                idx = cr.build_record_index(repo)
                findings = cr.validate_cross_references(idx, repo_root=repo)
                _assert_code_counts(self, findings, {"UNVERIFIED_COMPLETION_EVIDENCE": 1})
                _assert_has_finding(self, findings, severity="ERROR", code="UNVERIFIED_COMPLETION_EVIDENCE", path_contains="P10.json", msg_contains="EV-900")

    def test_b06_completed_phase_missing_evidence_and_review(self) -> None:
        cr = _load_cross_refs()
        with tempfile.TemporaryDirectory() as td:
            repo = _make_repo(Path(td))
            _write_record(repo, "phase", "P10.json", _mk_phase("P10", status="completed", evidence_ids=["EV-999"], review_ids=["REV-999"]))
            idx = cr.build_record_index(repo)
            findings = cr.validate_cross_references(idx, repo_root=repo)
            _assert_code_counts(self, findings, {"MISSING_EVIDENCE_REF": 1, "MISSING_REVIEW_REF": 1})
            _assert_has_finding(self, findings, severity="ERROR", code="MISSING_EVIDENCE_REF", path_contains="P10.json", msg_contains="EV-999")
            _assert_has_finding(self, findings, severity="ERROR", code="MISSING_REVIEW_REF", path_contains="P10.json", msg_contains="REV-999")

    def test_b07_completed_phase_non_passing_and_non_independent_review(self) -> None:
        cr = _load_cross_refs()
        with tempfile.TemporaryDirectory() as td:
            repo = _make_repo(Path(td))
            _write_record(repo, "evidence", "EV-900.json", _mk_evidence("EV-900", associated_refs=["P10"]))
            _write_record(repo, "review", "REV-900.json", _mk_review("REV-900", verdict="changes_requested", supporting_evidence_ids=["EV-900"]))
            _write_record(repo, "phase", "P10.json", _mk_phase("P10", status="completed", evidence_ids=["EV-900"], review_ids=["REV-900"]))
            idx = cr.build_record_index(repo)
            findings = cr.validate_cross_references(idx, repo_root=repo)
            _assert_only_codes(self, findings, {"NON_PASSING_REVIEW_REF"})
            _assert_has_finding(self, findings, severity="ERROR", code="NON_PASSING_REVIEW_REF", path_contains="P10.json", msg_contains="REV-900")

        with tempfile.TemporaryDirectory() as td:
            repo = _make_repo(Path(td))
            _write_record(repo, "evidence", "EV-900.json", _mk_evidence("EV-900", associated_refs=["P10"]))
            _write_record(repo, "review", "REV-901.json", _mk_review("REV-901", verdict="pass_with_conditions", is_independent=False, supporting_evidence_ids=["EV-900"]))
            _write_record(repo, "phase", "P10.json", _mk_phase("P10", status="completed", evidence_ids=["EV-900"], review_ids=["REV-901"]))
            idx = cr.build_record_index(repo)
            findings = cr.validate_cross_references(idx, repo_root=repo)
            _assert_has_finding(self, findings, severity="ERROR", code="NON_PASSING_REVIEW_REF", path_contains="P10.json", msg_contains="REV-901")
            _assert_has_finding(self, findings, severity="ERROR", code="NON_INDEPENDENT_REVIEW_REF", path_contains="P10.json", msg_contains="REV-901")

    def test_b08_completed_phase_review_unrelated_evidence_rejected(self) -> None:
        cr = _load_cross_refs()
        with tempfile.TemporaryDirectory() as td:
            repo = _make_repo(Path(td))
            _write_record(repo, "phase", "P11.json", _mk_phase("P11"))
            _write_record(repo, "evidence", "EV-900.json", _mk_evidence("EV-900", associated_refs=["P10"]))
            _write_record(repo, "evidence", "EV-901.json", _mk_evidence("EV-901", associated_refs=["P11"]))
            _write_record(repo, "review", "REV-900.json", _mk_review("REV-900", supporting_evidence_ids=["EV-901"]))
            _write_record(repo, "phase", "P10.json", _mk_phase("P10", status="completed", evidence_ids=["EV-900"], review_ids=["REV-900"]))
            idx = cr.build_record_index(repo)
            findings = cr.validate_cross_references(idx, repo_root=repo)
            _assert_only_codes(self, findings, {"UNRELATED_REVIEW_EVIDENCE_REF"})
            _assert_has_finding(self, findings, severity="ERROR", code="UNRELATED_REVIEW_EVIDENCE_REF", path_contains="P10.json", msg_contains="EV-901")

    def test_b09_completed_phase_pass_review_unverified_evidence_l1258_regression(self) -> None:
        """Decision 4: Independently enforce phase-level check inverted in validator L1258."""
        cr = _load_cross_refs()
        with tempfile.TemporaryDirectory() as td:
            repo = _make_repo(Path(td))
            _write_record(repo, "evidence", "EV-900.json", _mk_evidence("EV-900", associated_refs=["P10"], verification_status="recorded"))
            _write_record(repo, "evidence", "EV-901.json", _mk_evidence("EV-901", associated_refs=["P10"], verification_status="verified"))
            _write_record(repo, "review", "REV-900.json", _mk_review("REV-900", verdict="pass", supporting_evidence_ids=["EV-900"]))
            _write_record(repo, "phase", "P10.json", _mk_phase("P10", status="completed", evidence_ids=["EV-901"], review_ids=["REV-900"]))
            idx = cr.build_record_index(repo)
            findings = cr.validate_cross_references(idx, repo_root=repo)
            _assert_code_counts(self, findings, {"UNVERIFIED_REVIEW_EVIDENCE_REF": 2})
            _assert_has_finding(self, findings, severity="ERROR", code="UNVERIFIED_REVIEW_EVIDENCE_REF", path_contains="REV-900.json", msg_contains="EV-900")
            _assert_has_finding(self, findings, severity="ERROR", code="UNVERIFIED_REVIEW_EVIDENCE_REF", path_contains="P10.json", msg_contains="EV-900")

    def test_b10_historical_phase_preserved_without_error(self) -> None:
        cr = _load_cross_refs()
        with tempfile.TemporaryDirectory() as td:
            repo = _make_repo(Path(td))
            _write_record(repo, "phase", "P00.json", _mk_phase("P00", status="historically_reported_completed"))
            idx = cr.build_record_index(repo)
            self.assertEqual(cr.validate_cross_references(idx, repo_root=repo), [])

    def test_b11_experiment_mediated_phase_evidence_association(self) -> None:
        cr = _load_cross_refs()
        with tempfile.TemporaryDirectory() as td:
            repo = _make_repo(Path(td))
            _write_record(repo, "dataset", "DS-TEST-01.json", _mk_dataset("DS-TEST-01"))
            _write_record(repo, "experiment", "EXP-900.json", _mk_experiment("EXP-900", phase_id="P10", dataset_ids=["DS-TEST-01"]))
            _write_record(repo, "evidence", "EV-900.json", _mk_evidence("EV-900", associated_refs=["EXP-900"]))
            _write_record(repo, "phase", "P10.json", _mk_phase("P10", status="completed", evidence_ids=["EV-900"], independent_review_required=False))
            idx = cr.build_record_index(repo)
            self.assertEqual(cr.validate_cross_references(idx, repo_root=repo), [])

    def test_b12_unique_task_mediated_phase_evidence_association(self) -> None:
        cr = _load_cross_refs()
        with tempfile.TemporaryDirectory() as td:
            repo = _make_repo(Path(td))
            _write_record(repo, "phase", "P10.json", _mk_phase("P10", status="completed", task_ids=["TASK-777"], evidence_ids=["EV-900"], independent_review_required=False))
            _write_record(repo, "phase", "P11.json", _mk_phase("P11", task_ids=["TASK-001"]))
            _write_record(repo, "evidence", "EV-900.json", _mk_evidence("EV-900", associated_refs=["TASK-777"]))
            idx = cr.build_record_index(repo)
            self.assertEqual(cr.validate_cross_references(idx, repo_root=repo), [])

    def test_b13_ambiguous_task_mediated_phase_evidence_association_rejected(self) -> None:
        cr = _load_cross_refs()
        with tempfile.TemporaryDirectory() as td:
            repo = _make_repo(Path(td))
            _write_record(repo, "phase", "P10.json", _mk_phase("P10", status="completed", task_ids=["TASK-001"], evidence_ids=["EV-900"], independent_review_required=False))
            _write_record(repo, "phase", "P11.json", _mk_phase("P11", task_ids=["TASK-001"]))
            _write_record(repo, "evidence", "EV-900.json", _mk_evidence("EV-900", associated_refs=["TASK-001"]))
            idx = cr.build_record_index(repo)
            findings = cr.validate_cross_references(idx, repo_root=repo)
            _assert_has_finding(self, findings, severity="ERROR", code="UNRELATED_EVIDENCE_REF", path_contains="P10.json", msg_contains="EV-900")
            _assert_has_finding(self, findings, severity="ERROR", code="AMBIGUOUS_ASSOCIATED_REF", path_contains="EV-900.json", msg_contains="TASK-001")


# ---------------------------------------------------------------------------
# GROUP C — Experiment References
# ---------------------------------------------------------------------------


class TestExperimentReferences(unittest.TestCase):
    """GROUP C: Experiment FKs, all 6 statuses, Decision 1, failure reports."""

    def test_c01_valid_experiment_with_all_refs_and_all_six_statuses(self) -> None:
        cr = _load_cross_refs()
        with tempfile.TemporaryDirectory() as td:
            repo = _make_repo(Path(td))
            _write_record(repo, "phase", "P10.json", _mk_phase("P10"))
            _write_record(repo, "dataset", "DS-TEST-01.json", _mk_dataset("DS-TEST-01"))
            _write_record(repo, "model", "MDL-TEST-01.json", _mk_model("MDL-TEST-01"))
            _write_record(repo, "evidence", "EV-900.json", _mk_evidence("EV-900", associated_refs=["P10"], verification_status="verified"))
            _write_raw(repo, ".brain/failures/FAIL-900.md", "# Failure report\n")

            for i, st in enumerate(("planned", "running", "completed", "failed", "aborted", "invalid")):
                eid = f"EXP-{900 + i}"
                cid = f"CKPT-TEST-{i:02d}"
                exp = _mk_experiment(
                    eid,
                    status=st,
                    phase_id="P10",
                    dataset_ids=["DS-TEST-01"],
                    model_id="MDL-TEST-01",
                    evidence_ids=["EV-900"],
                    checkpoint_ids=[cid],
                    failure_report_ref=".brain/failures/FAIL-900.md" if st in ("failed", "invalid") else None,
                )
                _write_record(repo, "experiment", f"{eid}.json", exp)
                _write_record(repo, "checkpoint", f"{cid}.json", _mk_checkpoint(cid, model_id="MDL-TEST-01", experiment_id=eid))

            idx = cr.build_record_index(repo)
            self.assertEqual(idx.load_errors, [])
            self.assertEqual(cr.validate_cross_references(idx, repo_root=repo), [])

    def test_c02_missing_phase_dataset_model_evidence_checkpoint_refs(self) -> None:
        cr = _load_cross_refs()
        with tempfile.TemporaryDirectory() as td:
            repo = _make_repo(Path(td))
            exp = _mk_experiment(
                "EXP-900",
                phase_id="P77",
                dataset_ids=["DS-MISSING"],
                model_id="MDL-MISSING",
                evidence_ids=["EV-999"],
                checkpoint_ids=["CKPT-MISSING"],
            )
            _write_record(repo, "experiment", "EXP-900.json", exp)
            idx = cr.build_record_index(repo)
            findings = cr.validate_cross_references(idx, repo_root=repo)
            _assert_code_counts(
                self,
                findings,
                {
                    "MISSING_PHASE_REF": 1,
                    "MISSING_DATASET_REF": 1,
                    "MISSING_MODEL_REF": 1,
                    "MISSING_EVIDENCE_REF": 1,
                    "MISSING_CHECKPOINT_REF": 1,
                },
            )
            _assert_has_finding(self, findings, severity="ERROR", code="MISSING_PHASE_REF", path_contains="EXP-900.json", msg_contains="P77")
            _assert_has_finding(self, findings, severity="ERROR", code="MISSING_DATASET_REF", path_contains="EXP-900.json", msg_contains="DS-MISSING")
            _assert_has_finding(self, findings, severity="ERROR", code="MISSING_MODEL_REF", path_contains="EXP-900.json", msg_contains="MDL-MISSING")
            _assert_has_finding(self, findings, severity="ERROR", code="MISSING_EVIDENCE_REF", path_contains="EXP-900.json", msg_contains="EV-999")
            _assert_has_finding(self, findings, severity="ERROR", code="MISSING_CHECKPOINT_REF", path_contains="EXP-900.json", msg_contains="CKPT-MISSING")

    def test_c03_ambiguous_duplicate_targets_in_experiment_refs(self) -> None:
        cr = _load_cross_refs()
        with tempfile.TemporaryDirectory() as td:
            repo = _make_repo(Path(td))
            _write_record(repo, "dataset", "DS-TEST-01.json", _mk_dataset("DS-TEST-01"))
            _write_record(repo, "dataset", "DS-TEST-01-DUP.json", _mk_dataset("DS-TEST-01"))
            _write_record(repo, "experiment", "EXP-900.json", _mk_experiment("EXP-900", dataset_ids=["DS-TEST-01"]))
            idx = cr.build_record_index(repo)
            findings = cr.validate_cross_references(idx, repo_root=repo)
            _assert_code_counts(self, findings, {"DUPLICATE_RECORD_ID": 1, "AMBIGUOUS_REFERENCE": 1})
            _assert_has_finding(self, findings, severity="ERROR", code="AMBIGUOUS_REFERENCE", path_contains="EXP-900.json", msg_contains="DS-TEST-01")

    def test_c04_wrong_target_type_ids_rejected(self) -> None:
        cr = _load_cross_refs()
        with tempfile.TemporaryDirectory() as td:
            repo = _make_repo(Path(td))
            _write_record(repo, "evidence", "EV-900.json", _mk_evidence("EV-900", associated_refs=["P10"]))
            _write_record(repo, "phase", "P10.json", _mk_phase("P10"))
            _write_record(repo, "dataset", "DS-TEST-01.json", _mk_dataset("DS-TEST-01"))
            # Deliberately put an existing ID from another record type into FK fields.
            exp = _mk_experiment("EXP-900", dataset_ids=["EV-900"], evidence_ids=["DS-TEST-01"])
            _write_record(repo, "experiment", "EXP-900.json", exp)
            idx = cr.build_record_index(repo)
            findings = cr.validate_cross_references(idx, repo_root=repo)
            _assert_code_counts(self, findings, {"WRONG_TARGET_TYPE": 2})
            _assert_has_finding(self, findings, severity="ERROR", code="WRONG_TARGET_TYPE", path_contains="EXP-900.json", msg_contains="dataset_refs")
            _assert_has_finding(self, findings, severity="ERROR", code="WRONG_TARGET_TYPE", path_contains="EXP-900.json", msg_contains="evidence_ids")

    def test_c05_completed_experiment_evidence_policy_decision1(self) -> None:
        """Owner-approved Decision 1 (extension beyond SPEC-001): completed EXP needs verified EV."""
        cr = _load_cross_refs()
        # Non-completed experiment may cite recorded evidence.
        for non_comp in ("planned", "running", "aborted", "failed", "invalid"):
            with self.subTest(status=non_comp), tempfile.TemporaryDirectory() as td:
                repo = _make_repo(Path(td))
                _write_record(repo, "dataset", "DS-TEST-01.json", _mk_dataset("DS-TEST-01"))
                _write_record(repo, "evidence", "EV-900.json", _mk_evidence("EV-900", associated_refs=["EXP-900"], verification_status="recorded"))
                if non_comp in ("failed", "invalid"):
                    _write_raw(repo, ".brain/failures/FAIL-900.md", "# Fail\n")
                _write_record(
                    repo,
                    "experiment",
                    "EXP-900.json",
                    _mk_experiment(
                        "EXP-900",
                        status=non_comp,
                        dataset_ids=["DS-TEST-01"],
                        evidence_ids=["EV-900"],
                        failure_report_ref=".brain/failures/FAIL-900.md" if non_comp in ("failed", "invalid") else None,
                    ),
                )
                idx = cr.build_record_index(repo)
                self.assertEqual(cr.validate_cross_references(idx, repo_root=repo), [])

        # Completed experiment rejects recorded/draft/disputed/invalidated evidence.
        for bad_ev_status in ("draft", "recorded", "disputed", "invalidated"):
            with self.subTest(bad_ev_status=bad_ev_status), tempfile.TemporaryDirectory() as td:
                repo = _make_repo(Path(td))
                _write_record(repo, "dataset", "DS-TEST-01.json", _mk_dataset("DS-TEST-01"))
                _write_record(repo, "evidence", "EV-900.json", _mk_evidence("EV-900", associated_refs=["EXP-900"], verification_status=bad_ev_status))
                _write_record(repo, "experiment", "EXP-900.json", _mk_experiment("EXP-900", status="completed", dataset_ids=["DS-TEST-01"], evidence_ids=["EV-900"]))
                idx = cr.build_record_index(repo)
                findings = cr.validate_cross_references(idx, repo_root=repo)
                _assert_code_counts(self, findings, {"UNVERIFIED_COMPLETION_EVIDENCE": 1})
                _assert_has_finding(self, findings, severity="ERROR", code="UNVERIFIED_COMPLETION_EVIDENCE", path_contains="EXP-900.json", msg_contains="EV-900")

        # Mixed verified + recorded fails on recorded only; missing EV fails with MISSING_EVIDENCE_REF.
        with tempfile.TemporaryDirectory() as td:
            repo = _make_repo(Path(td))
            _write_record(repo, "dataset", "DS-TEST-01.json", _mk_dataset("DS-TEST-01"))
            _write_record(repo, "evidence", "EV-900.json", _mk_evidence("EV-900", associated_refs=["EXP-900"], verification_status="verified"))
            _write_record(repo, "evidence", "EV-901.json", _mk_evidence("EV-901", associated_refs=["EXP-900"], verification_status="recorded"))
            _write_record(repo, "experiment", "EXP-900.json", _mk_experiment("EXP-900", status="completed", dataset_ids=["DS-TEST-01"], evidence_ids=["EV-900", "EV-901", "EV-999"]))
            idx = cr.build_record_index(repo)
            findings = cr.validate_cross_references(idx, repo_root=repo)
            _assert_code_counts(self, findings, {"UNVERIFIED_COMPLETION_EVIDENCE": 1, "MISSING_EVIDENCE_REF": 1})
            _assert_has_finding(self, findings, severity="ERROR", code="UNVERIFIED_COMPLETION_EVIDENCE", path_contains="EXP-900.json", msg_contains="EV-901")
            _assert_has_finding(self, findings, severity="ERROR", code="MISSING_EVIDENCE_REF", path_contains="EXP-900.json", msg_contains="EV-999")

    def test_c06_failure_report_ref_valid_missing_and_path_traversal(self) -> None:
        cr = _load_cross_refs()
        # Missing failure report file on failed & invalid experiments.
        for st in ("failed", "invalid"):
            with self.subTest(status=st), tempfile.TemporaryDirectory() as td:
                repo = _make_repo(Path(td))
                _write_record(repo, "dataset", "DS-TEST-01.json", _mk_dataset("DS-TEST-01"))
                _write_record(repo, "experiment", "EXP-900.json", _mk_experiment("EXP-900", status=st, dataset_ids=["DS-TEST-01"], failure_report_ref=".brain/failures/MISSING.md"))
                idx = cr.build_record_index(repo)
                findings = cr.validate_cross_references(idx, repo_root=repo)
                _assert_only_codes(self, findings, {"FAILURE_REPORT_MISSING"})
                _assert_has_finding(self, findings, severity="ERROR", code="FAILURE_REPORT_MISSING", path_contains="EXP-900.json")

        # Path traversal or wrong directory rejected with PATH_TRAVERSAL_BLOCKED.
        for bad_path in ("../outside.md", ".brain/CONSTITUTION.md", "/etc/passwd"):
            with self.subTest(bad_path=bad_path), tempfile.TemporaryDirectory() as td:
                repo = _make_repo(Path(td))
                _write_record(repo, "dataset", "DS-TEST-01.json", _mk_dataset("DS-TEST-01"))
                _write_record(repo, "experiment", "EXP-900.json", _mk_experiment("EXP-900", status="failed", dataset_ids=["DS-TEST-01"], failure_report_ref=bad_path))
                idx = cr.build_record_index(repo)
                findings = cr.validate_cross_references(idx, repo_root=repo)
                _assert_only_codes(self, findings, {"PATH_TRAVERSAL_BLOCKED"})
                _assert_has_finding(self, findings, severity="ERROR", code="PATH_TRAVERSAL_BLOCKED", path_contains="EXP-900.json")

    def test_c07_optional_absent_experiment_refs_allowed(self) -> None:
        cr = _load_cross_refs()
        with tempfile.TemporaryDirectory() as td:
            repo = _make_repo(Path(td))
            _write_record(repo, "dataset", "DS-TEST-01.json", _mk_dataset("DS-TEST-01"))
            _write_record(repo, "experiment", "EXP-900.json", _mk_experiment("EXP-900", dataset_ids=["DS-TEST-01"]))
            idx = cr.build_record_index(repo)
            self.assertEqual(cr.validate_cross_references(idx, repo_root=repo), [])


# ---------------------------------------------------------------------------
# GROUP D — Dataset References
# ---------------------------------------------------------------------------


class TestDatasetReferences(unittest.TestCase):
    """GROUP D: Dataset evidence and contamination check evidence FKs."""

    def test_d01_valid_dataset_evidence_and_contamination_refs(self) -> None:
        cr = _load_cross_refs()
        with tempfile.TemporaryDirectory() as td:
            repo = _make_repo(Path(td))
            _write_record(repo, "evidence", "EV-900.json", _mk_evidence("EV-900", associated_refs=["DS-TEST-01"]))
            _write_record(repo, "evidence", "EV-901.json", _mk_evidence("EV-901", associated_refs=["DS-TEST-01"]))
            ds = _mk_dataset(
                "DS-TEST-01",
                evidence_ids=["EV-900"],
                contamination_checks=[
                    {"target_benchmark_or_split": "val", "method": "sha256", "status": "clean", "evidence_id": "EV-901"}
                ],
            )
            _write_record(repo, "dataset", "DS-TEST-01.json", ds)
            idx = cr.build_record_index(repo)
            self.assertEqual(cr.validate_cross_references(idx, repo_root=repo), [])

    def test_d02_missing_dataset_evidence_and_contamination_evidence(self) -> None:
        cr = _load_cross_refs()
        with tempfile.TemporaryDirectory() as td:
            repo = _make_repo(Path(td))
            ds = _mk_dataset(
                "DS-TEST-01",
                evidence_ids=["EV-998"],
                contamination_checks=[
                    {"target_benchmark_or_split": "val", "method": "sha256", "status": "clean", "evidence_id": "EV-999"}
                ],
            )
            _write_record(repo, "dataset", "DS-TEST-01.json", ds)
            idx = cr.build_record_index(repo)
            findings = cr.validate_cross_references(idx, repo_root=repo)
            _assert_code_counts(self, findings, {"MISSING_EVIDENCE_REF": 2})
            _assert_has_finding(self, findings, severity="ERROR", code="MISSING_EVIDENCE_REF", path_contains="DS-TEST-01.json", msg_contains="EV-998")
            _assert_has_finding(self, findings, severity="ERROR", code="MISSING_EVIDENCE_REF", path_contains="DS-TEST-01.json", msg_contains="EV-999")

    def test_d03_wrong_target_type_in_dataset_evidence_refs(self) -> None:
        cr = _load_cross_refs()
        with tempfile.TemporaryDirectory() as td:
            repo = _make_repo(Path(td))
            _write_record(repo, "model", "MDL-TEST-01.json", _mk_model("MDL-TEST-01"))
            ds = _mk_dataset("DS-TEST-01", evidence_ids=["MDL-TEST-01"])
            _write_record(repo, "dataset", "DS-TEST-01.json", ds)
            idx = cr.build_record_index(repo)
            findings = cr.validate_cross_references(idx, repo_root=repo)
            _assert_only_codes(self, findings, {"WRONG_TARGET_TYPE"})
            _assert_has_finding(self, findings, severity="ERROR", code="WRONG_TARGET_TYPE", path_contains="DS-TEST-01.json", msg_contains="MDL-TEST-01")

    def test_d04_optional_absent_fields_and_malformed_nested_contamination(self) -> None:
        cr = _load_cross_refs()
        with tempfile.TemporaryDirectory() as td:
            repo = _make_repo(Path(td))
            _write_record(repo, "dataset", "DS-CLEAN.json", _mk_dataset("DS-CLEAN"))
            ds_bad = _mk_dataset("DS-BAD")
            ds_bad["contamination_checks"] = ["not-a-dict", {"target_benchmark_or_split": "val", "method": "m", "status": "clean", "evidence_id": []}]
            _write_record(repo, "dataset", "DS-BAD.json", ds_bad)
            idx = cr.build_record_index(repo)
            findings = cr.validate_cross_references(idx, repo_root=repo)
            _assert_has_finding(self, findings, severity="ERROR", code="INVALID_REFERENCE_VALUE", path_contains="DS-BAD.json")


# ---------------------------------------------------------------------------
# GROUP E — Model References
# ---------------------------------------------------------------------------


class TestModelReferences(unittest.TestCase):
    """GROUP E: Model lineage, training history, eval refs, Decision 2, review."""

    def test_e01_random_init_null_parent_and_valid_lineage_chain(self) -> None:
        cr = _load_cross_refs()
        with tempfile.TemporaryDirectory() as td:
            repo = _make_repo(Path(td))
            _write_record(repo, "model", "MDL-BASE.json", _mk_model("MDL-BASE", parent_model_id=None, init_method="random_init"))
            _write_record(repo, "model", "MDL-CHILD-A.json", _mk_model("MDL-CHILD-A", parent_model_id="MDL-BASE", init_method="continued_from_marcus_checkpoint"))
            _write_record(repo, "model", "MDL-CHILD-B.json", _mk_model("MDL-CHILD-B", parent_model_id="MDL-BASE", init_method="fine_tuned_from_marcus_checkpoint"))
            _write_record(repo, "model", "MDL-GRAND.json", _mk_model("MDL-GRAND", parent_model_id="MDL-CHILD-A", init_method="fine_tuned_from_marcus_checkpoint"))
            idx = cr.build_record_index(repo)
            self.assertEqual(cr.validate_cross_references(idx, repo_root=repo), [])

    def test_e02_missing_parent_model_rejected(self) -> None:
        cr = _load_cross_refs()
        with tempfile.TemporaryDirectory() as td:
            repo = _make_repo(Path(td))
            _write_record(repo, "model", "MDL-ORPHAN.json", _mk_model("MDL-ORPHAN", parent_model_id="MDL-GHOST", init_method="continued_from_marcus_checkpoint"))
            idx = cr.build_record_index(repo)
            findings = cr.validate_cross_references(idx, repo_root=repo)
            _assert_only_codes(self, findings, {"MISSING_MODEL_REF"})
            _assert_has_finding(self, findings, severity="ERROR", code="MISSING_MODEL_REF", path_contains="MDL-ORPHAN.json", msg_contains="MDL-GHOST")

    def test_e03_model_self_parent_rejected(self) -> None:
        cr = _load_cross_refs()
        with tempfile.TemporaryDirectory() as td:
            repo = _make_repo(Path(td))
            _write_record(repo, "model", "MDL-SELF.json", _mk_model("MDL-SELF", parent_model_id="MDL-SELF", init_method="continued_from_marcus_checkpoint"))
            idx = cr.build_record_index(repo)
            findings = cr.validate_cross_references(idx, repo_root=repo)
            _assert_only_codes(self, findings, {"MODEL_SELF_PARENT"})
            _assert_has_finding(self, findings, severity="ERROR", code="MODEL_SELF_PARENT", path_contains="MDL-SELF.json")

    def test_e04_model_two_node_and_three_node_lineage_cycles(self) -> None:
        cr = _load_cross_refs()
        with tempfile.TemporaryDirectory() as td:
            repo = _make_repo(Path(td))
            _write_record(repo, "model", "MDL-A.json", _mk_model("MDL-A", parent_model_id="MDL-B", init_method="continued_from_marcus_checkpoint"))
            _write_record(repo, "model", "MDL-B.json", _mk_model("MDL-B", parent_model_id="MDL-A", init_method="continued_from_marcus_checkpoint"))
            idx = cr.build_record_index(repo)
            findings = cr.validate_cross_references(idx, repo_root=repo)
            _assert_only_codes(self, findings, {"MODEL_LINEAGE_CYCLE"})

        with tempfile.TemporaryDirectory() as td:
            repo = _make_repo(Path(td))
            _write_record(repo, "model", "MDL-1.json", _mk_model("MDL-1", parent_model_id="MDL-2", init_method="continued_from_marcus_checkpoint"))
            _write_record(repo, "model", "MDL-2.json", _mk_model("MDL-2", parent_model_id="MDL-3", init_method="continued_from_marcus_checkpoint"))
            _write_record(repo, "model", "MDL-3.json", _mk_model("MDL-3", parent_model_id="MDL-1", init_method="continued_from_marcus_checkpoint"))
            idx = cr.build_record_index(repo)
            findings = cr.validate_cross_references(idx, repo_root=repo)
            _assert_only_codes(self, findings, {"MODEL_LINEAGE_CYCLE"})

    def test_e05_training_history_experiment_and_checkpoint_refs(self) -> None:
        cr = _load_cross_refs()
        with tempfile.TemporaryDirectory() as td:
            repo = _make_repo(Path(td))
            _write_record(repo, "dataset", "DS-TEST-01.json", _mk_dataset("DS-TEST-01"))
            _write_record(repo, "experiment", "EXP-900.json", _mk_experiment("EXP-900", dataset_ids=["DS-TEST-01"]))
            _write_record(repo, "checkpoint", "CKPT-TEST-01.json", _mk_checkpoint("CKPT-TEST-01", model_id="MDL-OK", experiment_id="EXP-900"))
            _write_record(
                repo,
                "model",
                "MDL-OK.json",
                _mk_model("MDL-OK", training_history=[{"experiment_id": "EXP-900", "stage": "pretrain", "checkpoint_id": "CKPT-TEST-01"}]),
            )
            _write_record(
                repo,
                "model",
                "MDL-BAD.json",
                _mk_model("MDL-BAD", training_history=[{"experiment_id": "EXP-999", "stage": "pretrain", "checkpoint_id": "CKPT-MISSING"}]),
            )
            idx = cr.build_record_index(repo)
            findings = cr.validate_cross_references(idx, repo_root=repo)
            _assert_only_codes(self, findings, {"MISSING_EXPERIMENT_REF", "MISSING_CHECKPOINT_REF"})
            _assert_has_finding(self, findings, severity="ERROR", code="MISSING_EXPERIMENT_REF", path_contains="MDL-BAD.json", msg_contains="EXP-999")
            _assert_has_finding(self, findings, severity="ERROR", code="MISSING_CHECKPOINT_REF", path_contains="MDL-BAD.json", msg_contains="CKPT-MISSING")

    def test_e06_evaluation_refs_valid_evidence_and_experiment_and_missing(self) -> None:
        cr = _load_cross_refs()
        with tempfile.TemporaryDirectory() as td:
            repo = _make_repo(Path(td))
            _write_record(repo, "dataset", "DS-TEST-01.json", _mk_dataset("DS-TEST-01"))
            _write_record(repo, "evidence", "EV-900.json", _mk_evidence("EV-900", associated_refs=["MDL-OK"]))
            _write_record(repo, "experiment", "EXP-900.json", _mk_experiment("EXP-900", status="completed", dataset_ids=["DS-TEST-01"], evidence_ids=["EV-900"]))
            _write_record(repo, "model", "MDL-OK.json", _mk_model("MDL-OK", evaluation_refs=["EV-900", "EXP-900"]))
            _write_record(repo, "model", "MDL-BAD.json", _mk_model("MDL-BAD", evaluation_refs=["EV-999", "EXP-999"]))
            idx = cr.build_record_index(repo)
            findings = cr.validate_cross_references(idx, repo_root=repo)
            _assert_code_counts(self, findings, {"MISSING_EVALUATION_REF": 2})
            _assert_has_finding(self, findings, severity="ERROR", code="MISSING_EVALUATION_REF", path_contains="MDL-BAD.json", msg_contains="EV-999")
            _assert_has_finding(self, findings, severity="ERROR", code="MISSING_EVALUATION_REF", path_contains="MDL-BAD.json", msg_contains="EXP-999")

    def test_e07_invalid_experiment_evaluation_vs_historical_lineage_decision2(self) -> None:
        """Owner-approved Decision 2 (extension beyond SPEC-001)."""
        cr = _load_cross_refs()
        with tempfile.TemporaryDirectory() as td:
            repo = _make_repo(Path(td))
            _write_record(repo, "dataset", "DS-TEST-01.json", _mk_dataset("DS-TEST-01"))
            _write_raw(repo, ".brain/failures/FAIL-900.md", "# Invalidated run\n")
            _write_record(repo, "evidence", "EV-900.json", _mk_evidence("EV-900", associated_refs=["MDL-HIST"]))
            _write_record(repo, "experiment", "EXP-900.json", _mk_experiment("EXP-900", status="invalid", dataset_ids=["DS-TEST-01"], failure_report_ref=".brain/failures/FAIL-900.md"))
            # Legitimate historical provenance in training_history is ALLOWED.
            _write_record(repo, "model", "MDL-HIST.json", _mk_model("MDL-HIST", training_history=[{"experiment_id": "EXP-900", "stage": "pretrain"}]))
            # Using invalid EXP-900 as evaluation_refs (alone or mixed) is REJECTED.
            _write_record(repo, "model", "MDL-EVAL-BAD.json", _mk_model("MDL-EVAL-BAD", evaluation_refs=["EV-900", "EXP-900"]))
            idx = cr.build_record_index(repo)
            findings = cr.validate_cross_references(idx, repo_root=repo)
            _assert_only_codes(self, findings, {"INVALID_EXPERIMENT_EVALUATION_REF"})
            _assert_has_finding(self, findings, severity="ERROR", code="INVALID_EXPERIMENT_EVALUATION_REF", path_contains="MDL-EVAL-BAD.json", msg_contains="EXP-900")
            self.assertFalse(any("MDL-HIST.json" in f["path"] for f in findings))

    def test_e08_released_model_independent_review_ref(self) -> None:
        cr = _load_cross_refs()
        with tempfile.TemporaryDirectory() as td:
            repo = _make_repo(Path(td))
            _write_record(repo, "dataset", "DS-TEST-01.json", _mk_dataset("DS-TEST-01"))
            _write_record(repo, "evidence", "EV-900.json", _mk_evidence("EV-900", associated_refs=["MDL-OK"]))
            _write_record(repo, "experiment", "EXP-900.json", _mk_experiment("EXP-900", status="completed", dataset_ids=["DS-TEST-01"], evidence_ids=["EV-900"]))
            _write_record(repo, "review", "REV-900.json", _mk_review("REV-900", verdict="pass", is_independent=True, supporting_evidence_ids=["EV-900"]))
            _write_record(repo, "review", "REV-901.json", _mk_review("REV-901", verdict="changes_requested", is_independent=True, supporting_evidence_ids=["EV-900"]))
            _write_record(
                repo,
                "model",
                "MDL-OK.json",
                _mk_model("MDL-OK", status="released", training_history=[{"experiment_id": "EXP-900", "stage": "pretrain"}], evaluation_refs=["EV-900"], independent_review_id="REV-900"),
            )
            _write_record(
                repo,
                "model",
                "MDL-BAD-VERDICT.json",
                _mk_model("MDL-BAD-VERDICT", status="released", training_history=[{"experiment_id": "EXP-900", "stage": "pretrain"}], evaluation_refs=["EV-900"], independent_review_id="REV-901"),
            )
            _write_record(
                repo,
                "model",
                "MDL-NO-REV.json",
                _mk_model("MDL-NO-REV", status="released", training_history=[{"experiment_id": "EXP-900", "stage": "pretrain"}], evaluation_refs=["EV-900"], independent_review_id="REV-999"),
            )
            idx = cr.build_record_index(repo)
            findings = cr.validate_cross_references(idx, repo_root=repo)
            _assert_only_codes(self, findings, {"NON_PASSING_REVIEW_REF", "MISSING_REVIEW_REF"})
            _assert_has_finding(self, findings, severity="ERROR", code="NON_PASSING_REVIEW_REF", path_contains="MDL-BAD-VERDICT.json", msg_contains="REV-901")
            _assert_has_finding(self, findings, severity="ERROR", code="MISSING_REVIEW_REF", path_contains="MDL-NO-REV.json", msg_contains="REV-999")


# ---------------------------------------------------------------------------
# GROUP F — Evidence Associations
# ---------------------------------------------------------------------------


class TestEvidenceAssociations(unittest.TestCase):
    """GROUP F: Polymorphic evidence.associated_refs, Decisions 3 & 5."""

    def test_f01_valid_associations_across_all_supported_types(self) -> None:
        cr = _load_cross_refs()
        with tempfile.TemporaryDirectory() as td:
            repo = _make_repo(Path(td), with_optional_dirs=True)
            _write_record(repo, "phase", "P10.json", _mk_phase("P10", task_ids=["TASK-777"]))
            _write_record(repo, "dataset", "DS-TEST-01.json", _mk_dataset("DS-TEST-01"))
            _write_record(repo, "model", "MDL-TEST-01.json", _mk_model("MDL-TEST-01"))
            _write_record(repo, "experiment", "EXP-900.json", _mk_experiment("EXP-900", dataset_ids=["DS-TEST-01"]))
            _write_record(repo, "review", "REV-900.json", _mk_review("REV-900"))
            _write_record(repo, "decision", "ADR-900.json", _mk_decision("ADR-900"))
            _write_record(repo, "checkpoint", "CKPT-TEST-01.json", _mk_checkpoint("CKPT-TEST-01"))
            ev = _mk_evidence(
                "EV-900",
                associated_refs=["P10", "TASK-777", "EXP-900", "DS-TEST-01", "MDL-TEST-01", "REV-900", "ADR-900", "CKPT-TEST-01"],
            )
            _write_record(repo, "evidence", "EV-900.json", ev)
            idx = cr.build_record_index(repo)
            self.assertEqual(cr.validate_cross_references(idx, repo_root=repo), [])

    def test_f02_repeated_task_id_disambiguation_and_missing_task_decision3(self) -> None:
        """Owner-approved Decision 3: ambiguous TASK vs disambiguated vs missing in phase."""
        cr = _load_cross_refs()
        with tempfile.TemporaryDirectory() as td:
            repo = _make_repo(Path(td))
            _write_record(repo, "phase", "P10.json", _mk_phase("P10", task_ids=["TASK-001"]))
            _write_record(repo, "phase", "P11.json", _mk_phase("P11", task_ids=["TASK-001"]))
            # Ambiguous TASK-001 with no phase disambiguation -> ERROR
            _write_record(repo, "evidence", "EV-901-AMB.json", _mk_evidence("EV-901-AMB", associated_refs=["TASK-001"]))
            # Explicitly disambiguated with P10 -> ALLOWED
            _write_record(repo, "evidence", "EV-902-OK.json", _mk_evidence("EV-902-OK", associated_refs=["P10", "TASK-001"]))
            # Explicit P10 does NOT contain TASK-777 -> ERROR MISSING_TASK_IN_PHASE
            _write_record(repo, "evidence", "EV-903-MISS.json", _mk_evidence("EV-903-MISS", associated_refs=["P10", "TASK-777"]))
            idx = cr.build_record_index(repo)
            findings = cr.validate_cross_references(idx, repo_root=repo)
            _assert_code_counts(self, findings, {"AMBIGUOUS_ASSOCIATED_REF": 1, "MISSING_TASK_IN_PHASE": 1})
            _assert_has_finding(self, findings, severity="ERROR", code="AMBIGUOUS_ASSOCIATED_REF", path_contains="EV-901-AMB.json", msg_contains="TASK-001")
            _assert_has_finding(self, findings, severity="ERROR", code="MISSING_TASK_IN_PHASE", path_contains="EV-903-MISS.json", msg_contains="TASK-777")
            self.assertFalse(any("EV-902-OK.json" in f["path"] for f in findings))

    def test_f03_advisory_association_unpopulated_vs_populated_type_decision3(self) -> None:
        """Owner-approved Decision 3: machine-readable incomplete WARNING vs populated ERROR."""
        cr = _load_cross_refs()
        # Unpopulated datasets dir -> WARNING with machine-readable incomplete code.
        with tempfile.TemporaryDirectory() as td:
            repo = _make_repo(Path(td))
            _write_record(repo, "evidence", "EV-900.json", _mk_evidence("EV-900", associated_refs=["DS-FUTURE-01"], verification_status="recorded"))
            idx = cr.build_record_index(repo)
            findings = cr.validate_cross_references(idx, repo_root=repo)
            _assert_code_counts(self, findings, {}, severity="ERROR")
            _assert_code_counts(self, findings, {"UNPOPULATED_TARGET_TYPE": 1}, severity="WARNING")
            w = _assert_has_finding(self, findings, severity="WARNING", code="UNPOPULATED_TARGET_TYPE", path_contains="EV-900.json", msg_contains="DS-FUTURE-01")
            self.assertIn(w["code"], cr.INCOMPLETE_WARNING_CODES)

        # Populated datasets dir -> ERROR MISSING_ASSOCIATED_REF.
        with tempfile.TemporaryDirectory() as td:
            repo = _make_repo(Path(td))
            _write_record(repo, "dataset", "DS-OTHER-01.json", _mk_dataset("DS-OTHER-01"))
            _write_record(repo, "evidence", "EV-900.json", _mk_evidence("EV-900", associated_refs=["DS-FUTURE-01"], verification_status="recorded"))
            idx = cr.build_record_index(repo)
            findings = cr.validate_cross_references(idx, repo_root=repo)
            _assert_code_counts(self, findings, {"MISSING_ASSOCIATED_REF": 1}, severity="ERROR")
            _assert_code_counts(self, findings, {}, severity="WARNING")
            _assert_has_finding(self, findings, severity="ERROR", code="MISSING_ASSOCIATED_REF", path_contains="EV-900.json", msg_contains="DS-FUTURE-01")

    def test_f04_unsupported_associated_refs_not_bypassed_decision5(self) -> None:
        """Owner-approved Decision 5: current evidence.schema.json patterns enforced verbatim."""
        cr = _load_cross_refs()
        with tempfile.TemporaryDirectory() as td:
            repo = _make_repo(Path(td))
            _write_record(repo, "phase", "P10.json", _mk_phase("P10", task_ids=["TASK-005A"]))
            _write_record(repo, "evidence", "EV-900.json", _mk_evidence("EV-900", associated_refs=["UD-001", "TASK-005A", "NOT-AN-ID"]))
            idx = cr.build_record_index(repo)
            findings = cr.validate_cross_references(idx, repo_root=repo)
            for bad in ("UD-001", "TASK-005A", "NOT-AN-ID"):
                _assert_has_finding(self, findings, severity="ERROR", code="INVALID_ASSOCIATED_REF", path_contains="EV-900.json", msg_contains=bad)

    def test_f05_mandatory_completion_evidence_unresolved_association_rejected(self) -> None:
        cr = _load_cross_refs()
        with tempfile.TemporaryDirectory() as td:
            repo = _make_repo(Path(td))
            _write_record(repo, "evidence", "EV-900.json", _mk_evidence("EV-900", associated_refs=["DS-FUTURE-01"], verification_status="verified"))
            _write_record(repo, "phase", "P10.json", _mk_phase("P10", status="completed", evidence_ids=["EV-900"], independent_review_required=False))
            idx = cr.build_record_index(repo)
            findings = cr.validate_cross_references(idx, repo_root=repo)
            _assert_code_counts(self, findings, {"UNRELATED_EVIDENCE_REF": 1}, severity="ERROR")
            _assert_code_counts(self, findings, {"UNPOPULATED_TARGET_TYPE": 1}, severity="WARNING")
            _assert_has_finding(self, findings, severity="ERROR", code="UNRELATED_EVIDENCE_REF", path_contains="P10.json", msg_contains="EV-900")
            w = _assert_has_finding(self, findings, severity="WARNING", code="UNPOPULATED_TARGET_TYPE", path_contains="EV-900.json", msg_contains="DS-FUTURE-01")
            self.assertIn(w["code"], cr.INCOMPLETE_WARNING_CODES)


# ---------------------------------------------------------------------------
# GROUP G — Review References
# ---------------------------------------------------------------------------


class TestReviewReferences(unittest.TestCase):
    """GROUP G: Review supporting evidence, verdicts, duplicates, independence."""

    def test_g01_review_supporting_evidence_valid_and_missing(self) -> None:
        cr = _load_cross_refs()
        with tempfile.TemporaryDirectory() as td:
            repo = _make_repo(Path(td))
            _write_record(repo, "phase", "P10.json", _mk_phase("P10"))
            _write_record(repo, "evidence", "EV-900.json", _mk_evidence("EV-900", associated_refs=["P10"]))
            _write_record(repo, "review", "REV-901-OK.json", _mk_review("REV-901-OK", supporting_evidence_ids=["EV-900"]))
            _write_record(repo, "review", "REV-902-MISS.json", _mk_review("REV-902-MISS", supporting_evidence_ids=["EV-999"]))
            idx = cr.build_record_index(repo)
            findings = cr.validate_cross_references(idx, repo_root=repo)
            _assert_code_counts(self, findings, {"MISSING_REVIEW_EVIDENCE_REF": 1})
            _assert_has_finding(self, findings, severity="ERROR", code="MISSING_REVIEW_EVIDENCE_REF", path_contains="REV-902-MISS.json", msg_contains="EV-999")
            self.assertFalse(any("REV-901-OK.json" in f["path"] for f in findings))

    def test_g02_passing_review_rejects_unverified_evidence(self) -> None:
        cr = _load_cross_refs()
        for bad_ev in ("draft", "recorded", "disputed", "invalidated"):
            with self.subTest(ev_status=bad_ev), tempfile.TemporaryDirectory() as td:
                repo = _make_repo(Path(td))
                _write_record(repo, "phase", "P10.json", _mk_phase("P10"))
                _write_record(repo, "evidence", "EV-900.json", _mk_evidence("EV-900", associated_refs=["P10"], verification_status=bad_ev))
                _write_record(repo, "review", "REV-900.json", _mk_review("REV-900", verdict="pass", supporting_evidence_ids=["EV-900"]))
                idx = cr.build_record_index(repo)
                findings = cr.validate_cross_references(idx, repo_root=repo)
                _assert_only_codes(self, findings, {"UNVERIFIED_REVIEW_EVIDENCE_REF"})
                _assert_has_finding(self, findings, severity="ERROR", code="UNVERIFIED_REVIEW_EVIDENCE_REF", path_contains="REV-900.json", msg_contains="EV-900")

    def test_g03_non_passing_review_with_recorded_evidence_allowed(self) -> None:
        cr = _load_cross_refs()
        for verdict in ("pending", "pass_with_conditions", "changes_requested", "fail"):
            with self.subTest(verdict=verdict), tempfile.TemporaryDirectory() as td:
                repo = _make_repo(Path(td))
                _write_record(repo, "phase", "P10.json", _mk_phase("P10"))
                _write_record(repo, "evidence", "EV-900.json", _mk_evidence("EV-900", associated_refs=["P10"], verification_status="recorded"))
                _write_record(repo, "review", "REV-900.json", _mk_review("REV-900", verdict=verdict, supporting_evidence_ids=["EV-900"]))
                idx = cr.build_record_index(repo)
                self.assertEqual(cr.validate_cross_references(idx, repo_root=repo), [])

    def test_g04_duplicate_supporting_evidence_target_flagged_ambiguous(self) -> None:
        cr = _load_cross_refs()
        with tempfile.TemporaryDirectory() as td:
            repo = _make_repo(Path(td))
            _write_record(repo, "phase", "P10.json", _mk_phase("P10"))
            _write_record(repo, "evidence", "EV-900.json", _mk_evidence("EV-900", associated_refs=["P10"]))
            _write_record(repo, "evidence", "EV-900-DUP.json", _mk_evidence("EV-900", associated_refs=["P10"]))
            _write_record(repo, "review", "REV-900.json", _mk_review("REV-900", supporting_evidence_ids=["EV-900"]))
            idx = cr.build_record_index(repo)
            findings = cr.validate_cross_references(idx, repo_root=repo)
            _assert_code_counts(self, findings, {"DUPLICATE_RECORD_ID": 1, "AMBIGUOUS_REFERENCE": 1})
            _assert_has_finding(self, findings, severity="ERROR", code="AMBIGUOUS_REFERENCE", path_contains="REV-900.json", msg_contains="EV-900")

    def test_g05_completed_phase_review_independence_enforced(self) -> None:
        """Dual-layer validation: semantic independence + structural target eligibility.

        A `pass` review with `is_independent=False` violates both:
        1. Semantic independence validation (`NON_INDEPENDENT_REVIEW_REF`).
        2. Structural target eligibility (`SCHEMA_INVALID_TARGET`, review.schema.json allOf).
        """
        cr = _load_cross_refs()
        with tempfile.TemporaryDirectory() as td:
            repo = _make_repo(Path(td))
            _write_record(repo, "evidence", "EV-900.json", _mk_evidence("EV-900", associated_refs=["P10"]))
            _write_record(repo, "review", "REV-900.json", _mk_review("REV-900", verdict="pass", is_independent=False, supporting_evidence_ids=["EV-900"]))
            _write_record(repo, "phase", "P10.json", _mk_phase("P10", status="completed", evidence_ids=["EV-900"], review_ids=["REV-900"]))
            idx = cr.build_record_index(repo)
            findings = cr.validate_cross_references(idx, repo_root=repo)
            _assert_code_counts(
                self,
                findings,
                {
                    "NON_INDEPENDENT_REVIEW_REF": 1,
                    "SCHEMA_INVALID_TARGET": 1,
                },
            )
            _assert_has_finding(self, findings, severity="ERROR", code="NON_INDEPENDENT_REVIEW_REF", path_contains="P10.json", msg_contains="REV-900")
            _assert_has_finding(self, findings, severity="ERROR", code="SCHEMA_INVALID_TARGET", path_contains="P10.json", msg_contains="REV-900")


# ---------------------------------------------------------------------------
# GROUP H — Decision References
# ---------------------------------------------------------------------------


class TestDecisionReferences(unittest.TestCase):
    """GROUP H: Decision supersession normalization, cycles, evidence FKs."""

    def test_h01_valid_supersession_chain_with_reciprocal_metadata(self) -> None:
        """Reciprocal superseded_by + superseded_decisions MUST NOT create a false cycle."""
        cr = _load_cross_refs()
        with tempfile.TemporaryDirectory() as td:
            repo = _make_repo(Path(td))
            _write_record(repo, "evidence", "EV-900.json", _mk_evidence("EV-900", associated_refs=["ADR-902"]))
            _write_record(repo, "decision", "ADR-900.json", _mk_decision("ADR-900", status="superseded", superseded_by="ADR-901"))
            _write_record(repo, "decision", "ADR-901.json", _mk_decision("ADR-901", status="superseded", superseded_decisions=["ADR-900"], superseded_by="ADR-902"))
            _write_record(repo, "decision", "ADR-902.json", _mk_decision("ADR-902", status="accepted", superseded_decisions=["ADR-901"], evidence_ids=["EV-900"]))
            idx = cr.build_record_index(repo)
            self.assertEqual(cr.validate_cross_references(idx, repo_root=repo), [])

    def test_h02_missing_decision_and_missing_evidence_refs(self) -> None:
        cr = _load_cross_refs()
        with tempfile.TemporaryDirectory() as td:
            repo = _make_repo(Path(td))
            _write_record(repo, "decision", "ADR-900.json", _mk_decision("ADR-900", status="superseded", superseded_by="ADR-998", superseded_decisions=["ADR-999"], evidence_ids=["EV-999"]))
            idx = cr.build_record_index(repo)
            findings = cr.validate_cross_references(idx, repo_root=repo)
            _assert_code_counts(self, findings, {"MISSING_DECISION_REF": 2, "MISSING_EVIDENCE_REF": 1})
            _assert_has_finding(self, findings, severity="ERROR", code="MISSING_DECISION_REF", path_contains="ADR-900.json", msg_contains="ADR-998")
            _assert_has_finding(self, findings, severity="ERROR", code="MISSING_DECISION_REF", path_contains="ADR-900.json", msg_contains="ADR-999")
            _assert_has_finding(self, findings, severity="ERROR", code="MISSING_EVIDENCE_REF", path_contains="ADR-900.json", msg_contains="EV-999")

    def test_h03_decision_self_supersession_rejected(self) -> None:
        cr = _load_cross_refs()
        with tempfile.TemporaryDirectory() as td:
            repo = _make_repo(Path(td))
            _write_record(repo, "decision", "ADR-900.json", _mk_decision("ADR-900", status="superseded", superseded_by="ADR-900"))
            idx = cr.build_record_index(repo)
            findings = cr.validate_cross_references(idx, repo_root=repo)
            _assert_only_codes(self, findings, {"DECISION_SELF_SUPERSESSION"})

    def test_h04_decision_two_node_and_three_node_cycles_rejected(self) -> None:
        cr = _load_cross_refs()
        with tempfile.TemporaryDirectory() as td:
            repo = _make_repo(Path(td))
            _write_record(repo, "decision", "ADR-900.json", _mk_decision("ADR-900", status="superseded", superseded_by="ADR-901"))
            _write_record(repo, "decision", "ADR-901.json", _mk_decision("ADR-901", status="superseded", superseded_by="ADR-900"))
            idx = cr.build_record_index(repo)
            _assert_only_codes(self, cr.validate_cross_references(idx, repo_root=repo), {"DECISION_SUPERSESSION_CYCLE"})

        with tempfile.TemporaryDirectory() as td:
            repo = _make_repo(Path(td))
            _write_record(repo, "decision", "ADR-900.json", _mk_decision("ADR-900", status="superseded", superseded_by="ADR-901"))
            _write_record(repo, "decision", "ADR-901.json", _mk_decision("ADR-901", status="superseded", superseded_by="ADR-902"))
            _write_record(repo, "decision", "ADR-902.json", _mk_decision("ADR-902", status="superseded", superseded_by="ADR-900"))
            idx = cr.build_record_index(repo)
            _assert_only_codes(self, cr.validate_cross_references(idx, repo_root=repo), {"DECISION_SUPERSESSION_CYCLE"})


# ---------------------------------------------------------------------------
# GROUP I — Checkpoint References
# ---------------------------------------------------------------------------


class TestCheckpointReferences(unittest.TestCase):
    """GROUP I: Checkpoint model, experiment, recovery evidence, failure report."""

    def test_i01_valid_checkpoint_refs_and_corrupt_with_failure_report(self) -> None:
        cr = _load_cross_refs()
        with tempfile.TemporaryDirectory() as td:
            repo = _make_repo(Path(td))
            _write_record(repo, "dataset", "DS-TEST-01.json", _mk_dataset("DS-TEST-01"))
            _write_record(repo, "model", "MDL-TEST-01.json", _mk_model("MDL-TEST-01"))
            _write_record(repo, "experiment", "EXP-900.json", _mk_experiment("EXP-900", dataset_ids=["DS-TEST-01"]))
            _write_record(repo, "evidence", "EV-900.json", _mk_evidence("EV-900", associated_refs=["CKPT-OK"]))
            _write_raw(repo, ".brain/failures/FAIL-CKPT.md", "# Corrupt checkpoint\n")
            _write_record(repo, "checkpoint", "CKPT-OK.json", _mk_checkpoint("CKPT-OK", recovery_evidence_id="EV-900"))
            _write_record(repo, "checkpoint", "CKPT-CORRUPT.json", _mk_checkpoint("CKPT-CORRUPT", status="corrupt", failure_report_ref=".brain/failures/FAIL-CKPT.md"))
            idx = cr.build_record_index(repo)
            self.assertEqual(cr.validate_cross_references(idx, repo_root=repo), [])

    def test_i02_missing_model_experiment_and_recovery_evidence(self) -> None:
        cr = _load_cross_refs()
        with tempfile.TemporaryDirectory() as td:
            repo = _make_repo(Path(td))
            _write_record(repo, "checkpoint", "CKPT-BAD.json", _mk_checkpoint("CKPT-BAD", model_id="MDL-NO", experiment_id="EXP-999", recovery_evidence_id="EV-999"))
            idx = cr.build_record_index(repo)
            findings = cr.validate_cross_references(idx, repo_root=repo)
            _assert_code_counts(self, findings, {"MISSING_MODEL_REF": 1, "MISSING_EXPERIMENT_REF": 1, "MISSING_EVIDENCE_REF": 1})
            _assert_has_finding(self, findings, severity="ERROR", code="MISSING_MODEL_REF", path_contains="CKPT-BAD.json", msg_contains="MDL-NO")
            _assert_has_finding(self, findings, severity="ERROR", code="MISSING_EXPERIMENT_REF", path_contains="CKPT-BAD.json", msg_contains="EXP-999")
            _assert_has_finding(self, findings, severity="ERROR", code="MISSING_EVIDENCE_REF", path_contains="CKPT-BAD.json", msg_contains="EV-999")

    def test_i03_corrupt_checkpoint_missing_failure_report_and_traversal(self) -> None:
        cr = _load_cross_refs()
        with tempfile.TemporaryDirectory() as td:
            repo = _make_repo(Path(td))
            _write_record(repo, "dataset", "DS-TEST-01.json", _mk_dataset("DS-TEST-01"))
            _write_record(repo, "model", "MDL-TEST-01.json", _mk_model("MDL-TEST-01"))
            _write_record(repo, "experiment", "EXP-900.json", _mk_experiment("EXP-900", dataset_ids=["DS-TEST-01"]))
            _write_record(repo, "checkpoint", "CKPT-MISS.json", _mk_checkpoint("CKPT-MISS", status="corrupt", failure_report_ref=".brain/failures/NONE.md"))
            _write_record(repo, "checkpoint", "CKPT-ESC.json", _mk_checkpoint("CKPT-ESC", status="corrupt", failure_report_ref="../outside.md"))
            idx = cr.build_record_index(repo)
            findings = cr.validate_cross_references(idx, repo_root=repo)
            _assert_code_counts(self, findings, {"FAILURE_REPORT_MISSING": 1, "PATH_TRAVERSAL_BLOCKED": 1})
            _assert_has_finding(self, findings, severity="ERROR", code="FAILURE_REPORT_MISSING", path_contains="CKPT-MISS.json")
            _assert_has_finding(self, findings, severity="ERROR", code="PATH_TRAVERSAL_BLOCKED", path_contains="CKPT-ESC.json")


# ---------------------------------------------------------------------------
# GROUP J — Defensive Validation
# ---------------------------------------------------------------------------


class TestDefensiveCrossRefs(unittest.TestCase):
    """GROUP J: Malformed inputs, determinism, no uncontrolled exceptions."""

    def test_j01_malformed_field_types_no_crash(self) -> None:
        cr = _load_cross_refs()
        bad_vals: list[Any] = [None, "", [], {}, 123]
        with tempfile.TemporaryDirectory() as td:
            repo = _make_repo(Path(td))
            for i, bv in enumerate(bad_vals):
                p = _mk_phase(f"P{20 + i}")
                p["evidence_ids"] = bv
                p["review_ids"] = bv
                p["dependencies"] = bv
                _write_record(repo, "phase", f"P{20 + i}.json", p)
                m = _mk_model(f"MDL-B{i}")
                m["parent_model_id"] = bv
                m["evaluation_refs"] = bv
                _write_record(repo, "model", f"MDL-B{i}.json", m)
                e = _mk_experiment(f"EXP-{920 + i}")
                e["dataset_refs"] = bv
                e["phase_id"] = bv
                _write_record(repo, "experiment", f"EXP-{920 + i}.json", e)
            idx = cr.build_record_index(repo)
            findings = cr.validate_cross_references(idx, repo_root=repo)
            self.assertTrue(all(isinstance(f, dict) and {"severity", "category", "code", "path", "message"} <= set(f.keys()) for f in findings))
            self.assertTrue(any(f["severity"] == "ERROR" for f in findings))

    def test_j02_multiple_simultaneous_findings_and_deterministic_sort(self) -> None:
        cr = _load_cross_refs()
        with tempfile.TemporaryDirectory() as td:
            repo = _make_repo(Path(td))
            _write_record(repo, "phase", "P10.json", _mk_phase("P10", dependencies=["P90", "P91"], optional_dependencies=["P92"]))
            _write_record(repo, "checkpoint", "CKPT-BAD.json", _mk_checkpoint("CKPT-BAD", model_id="MDL-NO", experiment_id="EXP-999"))
            idx = cr.build_record_index(repo)
            f1 = cr.validate_cross_references(idx, repo_root=repo)
            f2 = cr.validate_cross_references(idx, repo_root=repo)
            self.assertEqual(f1, f2)
            self.assertGreaterEqual(len(f1), 5)
            sort_keys = [(f["severity"], f["category"], f["code"], f["path"], f["message"]) for f in f1]
            self.assertEqual(sort_keys, sorted(sort_keys))

    def test_j03_unresolved_refs_never_satisfy_mandatory_completion(self) -> None:
        cr = _load_cross_refs()
        with tempfile.TemporaryDirectory() as td:
            repo = _make_repo(Path(td))
            _write_record(repo, "phase", "P10.json", _mk_phase("P10", status="completed", evidence_ids=["EV-999"], review_ids=["REV-999"]))
            idx = cr.build_record_index(repo)
            findings = cr.validate_cross_references(idx, repo_root=repo)
            _assert_code_counts(self, findings, {"MISSING_EVIDENCE_REF": 1, "MISSING_REVIEW_REF": 1})


# ---------------------------------------------------------------------------
# GROUP K — Fixture Isolation & Future Compatibility
# ---------------------------------------------------------------------------


class TestFixtureIsolationAndScalability(unittest.TestCase):
    """GROUP K: Dynamic growth, deep chains (no recursion error), idempotency."""

    def test_k01_many_completed_phases_and_growing_record_counts(self) -> None:
        cr = _load_cross_refs()
        with tempfile.TemporaryDirectory() as td:
            repo = _make_repo(Path(td))
            for n in range(10, 16):
                pid = f"P{n}"
                ev = f"EV-{900 + n}"
                rv = f"REV-{900 + n}"
                _write_record(repo, "evidence", f"{ev}.json", _mk_evidence(ev, associated_refs=[pid]))
                _write_record(repo, "review", f"{rv}.json", _mk_review(rv, supporting_evidence_ids=[ev]))
                _write_record(repo, "phase", f"{pid}.json", _mk_phase(pid, status="completed", evidence_ids=[ev], review_ids=[rv]))
            idx = cr.build_record_index(repo)
            self.assertEqual(idx.load_errors, [])
            self.assertEqual(cr.validate_cross_references(idx, repo_root=repo), [])

    def test_k02_disconnected_components_and_shared_targets(self) -> None:
        cr = _load_cross_refs()
        with tempfile.TemporaryDirectory() as td:
            repo = _make_repo(Path(td))
            _write_record(repo, "dataset", "DS-SHARED.json", _mk_dataset("DS-SHARED"))
            _write_record(repo, "evidence", "EV-904-SHARED.json", _mk_evidence("EV-904-SHARED", associated_refs=["P10", "P11"]))
            _write_record(repo, "phase", "P10.json", _mk_phase("P10", status="completed", evidence_ids=["EV-904-SHARED"], independent_review_required=False))
            _write_record(repo, "phase", "P11.json", _mk_phase("P11", status="completed", evidence_ids=["EV-904-SHARED"], independent_review_required=False))
            _write_record(repo, "experiment", "EXP-901.json", _mk_experiment("EXP-901", dataset_ids=["DS-SHARED"]))
            _write_record(repo, "experiment", "EXP-902.json", _mk_experiment("EXP-902", dataset_ids=["DS-SHARED"]))
            idx = cr.build_record_index(repo)
            self.assertEqual(cr.validate_cross_references(idx, repo_root=repo), [])

    def test_k03_deep_lineage_and_decision_chain_no_recursion_error(self) -> None:
        """1,200-node chains exceed default recursion limit (1,000) -> iterative check."""
        cr = _load_cross_refs()
        depth = 1200
        with tempfile.TemporaryDirectory() as td:
            repo = _make_repo(Path(td))
            for i in range(depth):
                mid = f"MDL-D{i:04d}"
                parent = None if i == 0 else f"MDL-D{i - 1:04d}"
                method = "random_init" if i == 0 else "continued_from_marcus_checkpoint"
                _write_record(repo, "model", f"{mid}.json", _mk_model(mid, parent_model_id=parent, init_method=method))
                did = f"ADR-{i:04d}"
                sup_by = f"ADR-{i + 1:04d}" if i < depth - 1 else None
                st = "superseded" if sup_by else "accepted"
                _write_record(repo, "decision", f"{did}.json", _mk_decision(did, status=st, superseded_by=sup_by))
            idx = cr.build_record_index(repo)
            self.assertEqual(idx.load_errors, [])
            self.assertEqual(cr.validate_cross_references(idx, repo_root=repo), [])

    def test_k04_large_synthetic_reference_set_idempotent_and_read_only(self) -> None:
        cr = _load_cross_refs()
        with tempfile.TemporaryDirectory() as td:
            repo = _make_repo(Path(td))
            _write_record(repo, "dataset", "DS-BULK.json", _mk_dataset("DS-BULK"))
            _write_record(repo, "model", "MDL-BULK.json", _mk_model("MDL-BULK"))
            for i in range(150):
                eid = f"EXP-{1000 + i}"
                cid = f"CKPT-B{i:04d}"
                _write_record(repo, "experiment", f"{eid}.json", _mk_experiment(eid, dataset_ids=["DS-BULK"], model_id="MDL-BULK", checkpoint_ids=[cid]))
                _write_record(repo, "checkpoint", f"{cid}.json", _mk_checkpoint(cid, model_id="MDL-BULK", experiment_id=eid))
            idx = cr.build_record_index(repo)
            snap = copy.deepcopy(idx.by_type)
            r1 = cr.validate_cross_references(idx, repo_root=repo)
            r2 = cr.validate_cross_references(idx, repo_root=repo)
            self.assertEqual(r1, [])
            self.assertEqual(r1, r2)
            self.assertEqual(idx.by_type, snap)


# ---------------------------------------------------------------------------
# TASK-002C-2-R1 — Fail-Closed Failure Reports (Defect A) & Schema Eligibility (Defect B)
# ---------------------------------------------------------------------------


class TestFailureReportRootFailClosedR1(unittest.TestCase):
    """Defect A: Failure-report validation must never silently skip when repo_root omitted."""

    def test_r1_a01_missing_failure_report_failed_exp_without_explicit_root(self) -> None:
        cr = _load_cross_refs()
        with tempfile.TemporaryDirectory() as td:
            repo = _make_repo(Path(td))
            _write_record(repo, "dataset", "DS-TEST-01.json", _mk_dataset("DS-TEST-01"))
            _write_record(
                repo,
                "experiment",
                "EXP-900.json",
                _mk_experiment("EXP-900", status="failed", dataset_ids=["DS-TEST-01"], failure_report_ref=".brain/failures/missing.md"),
            )
            idx = cr.build_record_index(repo)
            findings = cr.validate_cross_references(idx)  # repo_root intentionally omitted
            _assert_code_counts(self, findings, {"FAILURE_REPORT_MISSING": 1})
            _assert_has_finding(self, findings, severity="ERROR", code="FAILURE_REPORT_MISSING", path_contains="EXP-900.json")

    def test_r1_a02_existing_failure_report_failed_exp_without_explicit_root(self) -> None:
        cr = _load_cross_refs()
        with tempfile.TemporaryDirectory() as td:
            repo = _make_repo(Path(td))
            _write_record(repo, "dataset", "DS-TEST-01.json", _mk_dataset("DS-TEST-01"))
            _write_raw(repo, ".brain/failures/FAIL-900.md", "# Failure\n")
            _write_record(
                repo,
                "experiment",
                "EXP-900.json",
                _mk_experiment("EXP-900", status="failed", dataset_ids=["DS-TEST-01"], failure_report_ref=".brain/failures/FAIL-900.md"),
            )
            idx = cr.build_record_index(repo)
            self.assertEqual(cr.validate_cross_references(idx), [])

    def test_r1_a03_invalid_experiment_missing_failure_report_without_explicit_root(self) -> None:
        cr = _load_cross_refs()
        with tempfile.TemporaryDirectory() as td:
            repo = _make_repo(Path(td))
            _write_record(repo, "dataset", "DS-TEST-01.json", _mk_dataset("DS-TEST-01"))
            _write_record(
                repo,
                "experiment",
                "EXP-900.json",
                _mk_experiment("EXP-900", status="invalid", dataset_ids=["DS-TEST-01"], failure_report_ref=".brain/failures/missing_inv.md"),
            )
            idx = cr.build_record_index(repo)
            findings = cr.validate_cross_references(idx)
            _assert_code_counts(self, findings, {"FAILURE_REPORT_MISSING": 1})
            _assert_has_finding(self, findings, severity="ERROR", code="FAILURE_REPORT_MISSING", path_contains="EXP-900.json")

    def test_r1_a04_corrupt_checkpoint_missing_failure_report_without_explicit_root(self) -> None:
        cr = _load_cross_refs()
        with tempfile.TemporaryDirectory() as td:
            repo = _make_repo(Path(td))
            _write_record(repo, "dataset", "DS-TEST-01.json", _mk_dataset("DS-TEST-01"))
            _write_record(repo, "model", "MDL-TEST-01.json", _mk_model("MDL-TEST-01"))
            _write_record(repo, "experiment", "EXP-900.json", _mk_experiment("EXP-900", dataset_ids=["DS-TEST-01"]))
            _write_record(
                repo,
                "checkpoint",
                "CKPT-CORRUPT.json",
                _mk_checkpoint("CKPT-CORRUPT", status="corrupt", failure_report_ref=".brain/failures/missing_ckpt.md"),
            )
            idx = cr.build_record_index(repo)
            findings = cr.validate_cross_references(idx)
            _assert_code_counts(self, findings, {"FAILURE_REPORT_MISSING": 1})
            _assert_has_finding(self, findings, severity="ERROR", code="FAILURE_REPORT_MISSING", path_contains="CKPT-CORRUPT.json")

    def test_r1_a05_explicit_root_vs_indexed_root_mismatch_rejected(self) -> None:
        cr = _load_cross_refs()
        with tempfile.TemporaryDirectory() as td1, tempfile.TemporaryDirectory() as td2:
            repo_a = _make_repo(Path(td1))
            repo_b = _make_repo(Path(td2))
            _write_record(repo_a, "dataset", "DS-TEST-01.json", _mk_dataset("DS-TEST-01"))
            _write_raw(repo_a, ".brain/failures/FAIL-A.md", "# A\n")
            _write_record(
                repo_a,
                "experiment",
                "EXP-900.json",
                _mk_experiment("EXP-900", status="failed", dataset_ids=["DS-TEST-01"], failure_report_ref=".brain/failures/FAIL-A.md"),
            )
            idx = cr.build_record_index(repo_a)
            findings = cr.validate_cross_references(idx, repo_root=repo_b)
            _assert_code_counts(self, findings, {"REPO_ROOT_MISMATCH": 1})

    def test_r1_a06_root_unavailable_for_required_failure_check_fails_closed(self) -> None:
        cr = _load_cross_refs()
        with tempfile.TemporaryDirectory() as td:
            repo = _make_repo(Path(td))
            _write_record(repo, "dataset", "DS-TEST-01.json", _mk_dataset("DS-TEST-01"))
            _write_record(
                repo,
                "experiment",
                "EXP-900.json",
                _mk_experiment("EXP-900", status="failed", dataset_ids=["DS-TEST-01"], failure_report_ref=".brain/failures/missing.md"),
            )
            idx = cr.build_record_index(repo)
            idx.repo_root = None  # Simulate unrooted / manually built index
            findings = cr.validate_cross_references(idx)
            _assert_code_counts(self, findings, {"FAILURE_REPORT_UNVERIFIABLE": 1})
            _assert_has_finding(self, findings, severity="ERROR", code="FAILURE_REPORT_UNVERIFIABLE", path_contains="EXP-900.json")

    def test_r1_a07_no_applicable_failure_check_does_not_error_without_root(self) -> None:
        cr = _load_cross_refs()
        with tempfile.TemporaryDirectory() as td:
            repo = _make_repo(Path(td))
            _write_record(repo, "phase", "P10.json", _mk_phase("P10"))
            idx = cr.build_record_index(repo)
            idx.repo_root = None
            self.assertEqual(cr.validate_cross_references(idx), [])

    def test_r1_a08_validation_from_different_cwd_uses_indexed_root(self) -> None:
        import os

        cr = _load_cross_refs()
        with tempfile.TemporaryDirectory() as td1, tempfile.TemporaryDirectory() as td2:
            repo = _make_repo(Path(td1))
            _write_record(repo, "dataset", "DS-TEST-01.json", _mk_dataset("DS-TEST-01"))
            _write_raw(repo, ".brain/failures/FAIL-900.md", "# ok\n")
            _write_record(
                repo,
                "experiment",
                "EXP-900.json",
                _mk_experiment("EXP-900", status="failed", dataset_ids=["DS-TEST-01"], failure_report_ref=".brain/failures/FAIL-900.md"),
            )
            idx = cr.build_record_index(repo)
            old_cwd = os.getcwd()
            try:
                os.chdir(td2)
                self.assertEqual(cr.validate_cross_references(idx), [])
            finally:
                os.chdir(old_cwd)

    def test_r1_a09_failure_report_containment_without_explicit_root(self) -> None:
        cr = _load_cross_refs()
        with tempfile.TemporaryDirectory() as td:
            repo = _make_repo(Path(td))
            _write_record(repo, "dataset", "DS-TEST-01.json", _mk_dataset("DS-TEST-01"))
            _write_raw(repo, "OUTSIDE_FAILURES.md", "# wrong dir\n")
            _write_record(
                repo,
                "experiment",
                "EXP-900.json",
                _mk_experiment("EXP-900", status="failed", dataset_ids=["DS-TEST-01"], failure_report_ref="OUTSIDE_FAILURES.md"),
            )
            idx = cr.build_record_index(repo)
            findings = cr.validate_cross_references(idx)
            _assert_code_counts(self, findings, {"PATH_TRAVERSAL_BLOCKED": 1})
            _assert_has_finding(self, findings, severity="ERROR", code="PATH_TRAVERSAL_BLOCKED", path_contains="EXP-900.json")


class TestSchemaEligibilityR1(unittest.TestCase):
    """Defect B: Schema-invalid targets must never satisfy completion/review/eval/verification."""

    def test_r1_b01_completed_phase_rejects_schema_invalid_verified_evidence(self) -> None:
        cr = _load_cross_refs()
        with tempfile.TemporaryDirectory() as td:
            repo = _make_repo(Path(td))
            # Exact Codex reproduction: missing 10 required schema fields.
            bad_ev = {
                "record_type": "evidence",
                "id": "EV-900",
                "verification_status": "verified",
                "associated_refs": ["P10"],
            }
            _write_record(repo, "evidence", "EV-900.json", bad_ev)
            _write_record(
                repo,
                "phase",
                "P10.json",
                _mk_phase("P10", status="completed", evidence_ids=["EV-900"], independent_review_required=False),
            )
            idx = cr.build_record_index(repo)
            findings = cr.validate_cross_references(idx, repo_root=repo)
            _assert_code_counts(self, findings, {"SCHEMA_INVALID_TARGET": 1})
            _assert_has_finding(self, findings, severity="ERROR", code="SCHEMA_INVALID_TARGET", path_contains="P10.json", msg_contains="EV-900")

    def test_r1_b02_passing_review_rejects_schema_invalid_evidence(self) -> None:
        cr = _load_cross_refs()
        with tempfile.TemporaryDirectory() as td:
            repo = _make_repo(Path(td))
            _write_record(repo, "phase", "P10.json", _mk_phase("P10"))
            _write_record(
                repo,
                "evidence",
                "EV-900.json",
                {"record_type": "evidence", "id": "EV-900", "verification_status": "verified", "associated_refs": ["P10"]},
            )
            _write_record(repo, "review", "REV-900.json", _mk_review("REV-900", verdict="pass", supporting_evidence_ids=["EV-900"]))
            idx = cr.build_record_index(repo)
            findings = cr.validate_cross_references(idx, repo_root=repo)
            _assert_code_counts(self, findings, {"SCHEMA_INVALID_TARGET": 1})
            _assert_has_finding(self, findings, severity="ERROR", code="SCHEMA_INVALID_TARGET", path_contains="REV-900.json", msg_contains="EV-900")

    def test_r1_b03_completed_experiment_rejects_schema_invalid_evidence(self) -> None:
        cr = _load_cross_refs()
        with tempfile.TemporaryDirectory() as td:
            repo = _make_repo(Path(td))
            _write_record(repo, "dataset", "DS-TEST-01.json", _mk_dataset("DS-TEST-01"))
            _write_record(
                repo,
                "evidence",
                "EV-900.json",
                {"record_type": "evidence", "id": "EV-900", "verification_status": "verified", "associated_refs": ["EXP-900"]},
            )
            _write_record(
                repo,
                "experiment",
                "EXP-900.json",
                _mk_experiment("EXP-900", status="completed", dataset_ids=["DS-TEST-01"], evidence_ids=["EV-900"]),
            )
            idx = cr.build_record_index(repo)
            findings = cr.validate_cross_references(idx, repo_root=repo)
            _assert_code_counts(self, findings, {"SCHEMA_INVALID_TARGET": 1})
            _assert_has_finding(self, findings, severity="ERROR", code="SCHEMA_INVALID_TARGET", path_contains="EXP-900.json", msg_contains="EV-900")

    def test_r1_b04_completed_phase_rejects_schema_invalid_mandatory_review(self) -> None:
        cr = _load_cross_refs()
        with tempfile.TemporaryDirectory() as td:
            repo = _make_repo(Path(td))
            _write_record(repo, "evidence", "EV-900.json", _mk_evidence("EV-900", associated_refs=["P10"]))
            bad_rev = {
                "record_type": "review",
                "id": "REV-900",
                "verdict": "pass",
                "independent_review": {"is_independent": True, "declaration": "x"},
                "supporting_evidence_ids": ["EV-900"],
            }
            _write_record(repo, "review", "REV-900.json", bad_rev)
            _write_record(
                repo,
                "phase",
                "P10.json",
                _mk_phase("P10", status="completed", evidence_ids=["EV-900"], review_ids=["REV-900"]),
            )
            idx = cr.build_record_index(repo)
            findings = cr.validate_cross_references(idx, repo_root=repo)
            _assert_code_counts(self, findings, {"SCHEMA_INVALID_TARGET": 1})
            _assert_has_finding(self, findings, severity="ERROR", code="SCHEMA_INVALID_TARGET", path_contains="P10.json", msg_contains="REV-900")

    def test_r1_b05_model_rejects_schema_invalid_evaluation_target(self) -> None:
        cr = _load_cross_refs()
        with tempfile.TemporaryDirectory() as td:
            repo = _make_repo(Path(td))
            _write_record(
                repo,
                "evidence",
                "EV-900.json",
                {"record_type": "evidence", "id": "EV-900", "verification_status": "verified", "associated_refs": ["MDL-TEST-01"]},
            )
            _write_record(repo, "model", "MDL-TEST-01.json", _mk_model("MDL-TEST-01", evaluation_refs=["EV-900"]))
            idx = cr.build_record_index(repo)
            findings = cr.validate_cross_references(idx, repo_root=repo)
            _assert_code_counts(self, findings, {"SCHEMA_INVALID_TARGET": 1})
            _assert_has_finding(self, findings, severity="ERROR", code="SCHEMA_INVALID_TARGET", path_contains="MDL-TEST-01.json", msg_contains="EV-900")

    def test_r1_b06_missing_structural_validation_info_fails_closed(self) -> None:
        """Fail closed with two distinct ERRORs when check_schema=False.

        Emits SCHEMA_ELIGIBILITY_UNVERIFIED because EV-900 lacks structural and
        operational validation metadata for P10.json, and INCOMPLETE_SCHEMA_SET
        because schema validation was not completed across the required set.
        """
        cr = _load_cross_refs()
        with tempfile.TemporaryDirectory() as td:
            repo = _make_repo(Path(td))
            _write_record(repo, "evidence", "EV-900.json", _mk_evidence("EV-900", associated_refs=["P10"]))
            _write_record(
                repo,
                "phase",
                "P10.json",
                _mk_phase("P10", status="completed", evidence_ids=["EV-900"], independent_review_required=False),
            )
            idx = cr.build_record_index(repo, check_schema=False)
            findings = cr.validate_cross_references(idx, repo_root=repo)
            _assert_code_counts(self, findings, {"SCHEMA_ELIGIBILITY_UNVERIFIED": 1, "INCOMPLETE_SCHEMA_SET": 1})
            _assert_has_finding(self, findings, severity="ERROR", code="SCHEMA_ELIGIBILITY_UNVERIFIED", path_contains="P10.json", msg_contains="EV-900")
            _assert_has_finding(self, findings, severity="ERROR", code="INCOMPLETE_SCHEMA_SET", path_contains=".brain/schemas")

    def test_r1_b07_valid_schema_conforming_mandatory_targets_pass(self) -> None:
        cr = _load_cross_refs()
        with tempfile.TemporaryDirectory() as td:
            repo = _make_repo(Path(td))
            _write_record(repo, "dataset", "DS-TEST-01.json", _mk_dataset("DS-TEST-01"))
            _write_record(repo, "model", "MDL-TEST-01.json", _mk_model("MDL-TEST-01", evaluation_refs=["EV-900"]))
            _write_record(repo, "experiment", "EXP-900.json", _mk_experiment("EXP-900", status="completed", phase_id="P10", dataset_ids=["DS-TEST-01"], evidence_ids=["EV-900"]))
            _write_record(repo, "evidence", "EV-900.json", _mk_evidence("EV-900", associated_refs=["P10", "EXP-900", "MDL-TEST-01"]))
            _write_record(repo, "review", "REV-900.json", _mk_review("REV-900", verdict="pass", supporting_evidence_ids=["EV-900"]))
            _write_record(repo, "phase", "P10.json", _mk_phase("P10", status="completed", evidence_ids=["EV-900"], review_ids=["REV-900"]))
            idx = cr.build_record_index(repo)
            self.assertTrue(idx.schema_checked)
            self.assertEqual(cr.validate_cross_references(idx, repo_root=repo), [])

    def test_r1_b08_mixed_valid_and_schema_invalid_evidence(self) -> None:
        cr = _load_cross_refs()
        with tempfile.TemporaryDirectory() as td:
            repo = _make_repo(Path(td))
            _write_record(repo, "evidence", "EV-900.json", _mk_evidence("EV-900", associated_refs=["P10"]))
            _write_record(
                repo,
                "evidence",
                "EV-901.json",
                {"record_type": "evidence", "id": "EV-901", "verification_status": "verified", "associated_refs": ["P10"]},
            )
            _write_record(
                repo,
                "phase",
                "P10.json",
                _mk_phase("P10", status="completed", evidence_ids=["EV-900", "EV-901"], independent_review_required=False),
            )
            idx = cr.build_record_index(repo)
            findings = cr.validate_cross_references(idx, repo_root=repo)
            _assert_code_counts(self, findings, {"SCHEMA_INVALID_TARGET": 1})
            _assert_has_finding(self, findings, severity="ERROR", code="SCHEMA_INVALID_TARGET", path_contains="P10.json", msg_contains="EV-901")

    def test_r1_b09_duplicate_id_valid_and_invalid_tracked_separately(self) -> None:
        cr = _load_cross_refs()
        with tempfile.TemporaryDirectory() as td:
            repo = _make_repo(Path(td))
            _write_record(repo, "evidence", "EV-900.json", _mk_evidence("EV-900", associated_refs=["P10"]))
            _write_record(
                repo,
                "evidence",
                "EV-900-BAD.json",
                {"record_type": "evidence", "id": "EV-900", "verification_status": "verified", "associated_refs": ["P10"]},
            )
            _write_record(
                repo,
                "phase",
                "P10.json",
                _mk_phase("P10", status="completed", evidence_ids=["EV-900"], independent_review_required=False),
            )
            idx = cr.build_record_index(repo)
            self.assertTrue(idx.schema_validity[".brain/evidence/EV-900.json"])
            self.assertFalse(idx.schema_validity[".brain/evidence/EV-900-BAD.json"])
            findings = cr.validate_cross_references(idx, repo_root=repo)
            _assert_code_counts(self, findings, {"DUPLICATE_RECORD_ID": 1, "AMBIGUOUS_REFERENCE": 1})

    def test_r1_b10_historical_evidence_preserved_without_false_positive(self) -> None:
        cr = _load_cross_refs()
        with tempfile.TemporaryDirectory() as td:
            repo = _make_repo(Path(td))
            _write_record(repo, "phase", "P00.json", _mk_phase("P00", status="historically_reported_completed"))
            _write_record(repo, "evidence", "EV-900.json", _mk_evidence("EV-900", associated_refs=["P00"], verification_status="recorded"))
            idx = cr.build_record_index(repo)
            self.assertEqual(cr.validate_cross_references(idx, repo_root=repo), [])

    def test_r1_b11_no_mutation_of_input_records_during_schema_eligibility_check(self) -> None:
        cr = _load_cross_refs()
        with tempfile.TemporaryDirectory() as td:
            repo = _make_repo(Path(td))
            _write_record(
                repo,
                "evidence",
                "EV-900.json",
                {"record_type": "evidence", "id": "EV-900", "verification_status": "verified", "associated_refs": ["P10"]},
            )
            _write_record(
                repo,
                "phase",
                "P10.json",
                _mk_phase("P10", status="completed", evidence_ids=["EV-900"], independent_review_required=False),
            )
            idx = cr.build_record_index(repo)
            snap = copy.deepcopy(idx.by_type)
            _ = cr.validate_cross_references(idx, repo_root=repo)
            self.assertEqual(idx.by_type, snap)

    def test_r1_b12_checkpoint_recovery_verification_rejects_schema_invalid_evidence(self) -> None:
        cr = _load_cross_refs()
        with tempfile.TemporaryDirectory() as td:
            repo = _make_repo(Path(td))
            _write_record(repo, "dataset", "DS-TEST-01.json", _mk_dataset("DS-TEST-01"))
            _write_record(repo, "model", "MDL-TEST-01.json", _mk_model("MDL-TEST-01"))
            _write_record(repo, "experiment", "EXP-900.json", _mk_experiment("EXP-900", dataset_ids=["DS-TEST-01"]))
            _write_record(
                repo,
                "evidence",
                "EV-900.json",
                {"record_type": "evidence", "id": "EV-900", "verification_status": "verified", "associated_refs": ["CKPT-TEST-01"]},
            )
            _write_record(repo, "checkpoint", "CKPT-TEST-01.json", _mk_checkpoint("CKPT-TEST-01", recovery_evidence_id="EV-900"))
            idx = cr.build_record_index(repo)
            findings = cr.validate_cross_references(idx, repo_root=repo)
            _assert_code_counts(self, findings, {"SCHEMA_INVALID_TARGET": 1})
            _assert_has_finding(self, findings, severity="ERROR", code="SCHEMA_INVALID_TARGET", path_contains="CKPT-TEST-01.json", msg_contains="EV-900")


# ---------------------------------------------------------------------------
# TASK-002C-3-R1 — Operational Consistency, Schema Completeness, Identity & Graph
# ---------------------------------------------------------------------------


class TestOperationalEligibilityC3R1(unittest.TestCase):
    """AUDIT-01: Shared operational validation consistency across mandatory sites."""

    def test_c3r1_01_example_id_ev000_rejected_for_completed_phase(self) -> None:
        cr = _load_cross_refs()
        with tempfile.TemporaryDirectory() as td:
            repo = _make_repo(Path(td))
            _write_record(repo, "evidence", "EV-000.json", _mk_evidence("EV-000", associated_refs=["P10"]))
            _write_record(repo, "phase", "P10.json", _mk_phase("P10", status="completed", evidence_ids=["EV-000"], independent_review_required=False))
            idx = cr.build_record_index(repo)
            self.assertFalse(idx.operational_validity[".brain/evidence/EV-000.json"])
            self.assertTrue(idx.structural_validity[".brain/evidence/EV-000.json"])
            findings = cr.validate_cross_references(idx, repo_root=repo)
            _assert_code_counts(self, findings, {"INELIGIBLE_OPERATIONAL_TARGET": 1})
            _assert_has_finding(self, findings, severity="ERROR", code="INELIGIBLE_OPERATIONAL_TARGET", path_contains="P10.json", msg_contains="EV-000")

    def test_c3r1_02_reserved_example_ids_rejected_across_applicable_types(self) -> None:
        cr = _load_cross_refs()
        with tempfile.TemporaryDirectory() as td:
            repo = _make_repo(Path(td))
            _write_record(repo, "evidence", "EV-000.json", _mk_evidence("EV-000", associated_refs=["P10"]))
            _write_record(repo, "review", "REV-000.json", _mk_review("REV-000", supporting_evidence_ids=["EV-900"]))
            _write_record(repo, "evidence", "EV-900.json", _mk_evidence("EV-900", associated_refs=["P10"]))
            _write_record(repo, "experiment", "EXP-000.json", _mk_experiment("EXP-000", status="completed", dataset_ids=["DS-EXAMPLE-01"], evidence_ids=["EV-900"]))
            _write_record(repo, "dataset", "DS-EXAMPLE-01.json", _mk_dataset("DS-EXAMPLE-01"))
            _write_record(repo, "model", "MDL-EXAMPLE-001.json", _mk_model("MDL-EXAMPLE-001", evaluation_refs=["EXP-000"]))
            _write_record(repo, "checkpoint", "CKPT-EXAMPLE-000.json", _mk_checkpoint("CKPT-EXAMPLE-000", model_id="MDL-EXAMPLE-001", experiment_id="EXP-000"))
            _write_record(repo, "decision", "ADR-000.json", _mk_decision("ADR-000"))
            _write_record(repo, "phase", "P99.json", _mk_phase("P99", task_ids=["TASK-000"]))
            idx = cr.build_record_index(repo)
            for rel in (
                ".brain/evidence/EV-000.json",
                ".brain/reviews/REV-000.json",
                ".brain/experiments/EXP-000.json",
                ".brain/datasets/DS-EXAMPLE-01.json",
                ".brain/models/MDL-EXAMPLE-001.json",
                ".brain/checkpoints/CKPT-EXAMPLE-000.json",
                ".brain/decisions/ADR-000.json",
                ".brain/phases/P99.json",
            ):
                with self.subTest(rel=rel):
                    self.assertFalse(idx.operational_validity[rel])
            # Valid EV-900 remains operationally valid.
            self.assertTrue(idx.operational_validity[".brain/evidence/EV-900.json"])

    def test_c3r1_03_placeholder_markers_nested_list_and_utf8(self) -> None:
        cr = _load_cross_refs()
        with tempfile.TemporaryDirectory() as td:
            repo = _make_repo(Path(td))
            ev_colon = _mk_evidence("EV-901", associated_refs=["P10"])
            ev_colon["execution_command"] = "REPLACE: command"
            ev_angle = _mk_evidence("EV-902", associated_refs=["P10"])
            ev_angle["notes"] = "<REPLACE_NOTE>"
            ev_nested = _mk_evidence("EV-903", associated_refs=["P10"])
            ev_nested["result"] = {"outcome": "pass", "summary": "ok", "excerpt": "nested REPLACE: inside"}
            ev_list = _mk_evidence("EV-904", associated_refs=["P10"])
            ev_list["artifacts"] = [{"path": "a.txt", "sha256": "a" * 64, "description": "<REPLACE_DESC>"}]
            ev_utf8 = _mk_evidence("EV-905", associated_refs=["P10"])
            ev_utf8["notes"] = "हिंदी अनुसंधान — valid UTF-8 text"
            for eid, rec in (("EV-901", ev_colon), ("EV-902", ev_angle), ("EV-903", ev_nested), ("EV-904", ev_list), ("EV-905", ev_utf8)):
                _write_record(repo, "evidence", f"{eid}.json", rec)
            _write_record(
                repo,
                "phase",
                "P10.json",
                _mk_phase("P10", status="completed", evidence_ids=["EV-901", "EV-902", "EV-903", "EV-904", "EV-905"], independent_review_required=False),
            )
            idx = cr.build_record_index(repo)
            self.assertTrue(idx.operational_validity[".brain/evidence/EV-905.json"])
            for eid in ("EV-901", "EV-902", "EV-903", "EV-904"):
                self.assertFalse(idx.operational_validity[f".brain/evidence/{eid}.json"])
            findings = cr.validate_cross_references(idx, repo_root=repo)
            _assert_code_counts(self, findings, {"INELIGIBLE_OPERATIONAL_TARGET": 4})

    def test_c3r1_04_placeholder_ineligible_across_all_mandatory_sites(self) -> None:
        cr = _load_cross_refs()
        with tempfile.TemporaryDirectory() as td:
            repo = _make_repo(Path(td))
            ev_bad = _mk_evidence("EV-901", associated_refs=["P10", "EXP-900", "MDL-REL", "CKPT-TEST-01"])
            ev_bad["execution_command"] = "REPLACE: real command"
            rv_bad = _mk_review("REV-901", verdict="pass", supporting_evidence_ids=["EV-901"])
            rv_bad["notes"] = "<REPLACE_REVIEW>"
            _write_record(repo, "evidence", "EV-901.json", ev_bad)
            _write_record(repo, "review", "REV-901.json", rv_bad)
            _write_record(repo, "dataset", "DS-TEST-01.json", _mk_dataset("DS-TEST-01"))
            _write_record(repo, "experiment", "EXP-900.json", _mk_experiment("EXP-900", status="completed", phase_id="P10", dataset_ids=["DS-TEST-01"], evidence_ids=["EV-901"]))
            _write_record(
                repo,
                "model",
                "MDL-REL.json",
                _mk_model("MDL-REL", status="released", training_history=[{"experiment_id": "EXP-900", "stage": "pretrain"}], evaluation_refs=["EV-901"], independent_review_id="REV-901"),
            )
            _write_record(repo, "checkpoint", "CKPT-TEST-01.json", _mk_checkpoint("CKPT-TEST-01", model_id="MDL-REL", experiment_id="EXP-900", recovery_evidence_id="EV-901"))
            _write_record(repo, "phase", "P10.json", _mk_phase("P10", status="completed", evidence_ids=["EV-901"], review_ids=["REV-901"]))
            idx = cr.build_record_index(repo)
            findings = cr.validate_cross_references(idx, repo_root=repo)
            # Sites: P10->EV-901, P10->REV-901, REV-901->EV-901, EXP-900->EV-901, MDL-REL->EV-901, MDL-REL->REV-901, CKPT->EV-901 (7 sites)
            _assert_code_counts(self, findings, {"INELIGIBLE_OPERATIONAL_TARGET": 7})

    def test_c3r1_05_mixed_valid_and_placeholder_targets_plus_unchecked_index(self) -> None:
        cr = _load_cross_refs()
        with tempfile.TemporaryDirectory() as td:
            repo = _make_repo(Path(td))
            _write_record(repo, "evidence", "EV-900.json", _mk_evidence("EV-900", associated_refs=["P10"]))
            ev_bad = _mk_evidence("EV-901", associated_refs=["P10"])
            ev_bad["notes"] = "REPLACE: note"
            _write_record(repo, "evidence", "EV-901.json", ev_bad)
            _write_record(repo, "phase", "P10.json", _mk_phase("P10", status="completed", evidence_ids=["EV-900", "EV-901"], independent_review_required=False))
            idx = cr.build_record_index(repo)
            findings = cr.validate_cross_references(idx, repo_root=repo)
            _assert_code_counts(self, findings, {"INELIGIBLE_OPERATIONAL_TARGET": 1})
            _assert_has_finding(self, findings, severity="ERROR", code="INELIGIBLE_OPERATIONAL_TARGET", path_contains="P10.json", msg_contains="EV-901")

            idx_un = cr.build_record_index(repo, check_schema=False)
            self.assertFalse(idx_un.schema_set_complete)
            f_un = cr.validate_cross_references(idx_un, repo_root=repo)
            _assert_has_finding(self, f_un, severity="ERROR", code="INCOMPLETE_SCHEMA_SET")
            _assert_has_finding(self, f_un, severity="ERROR", code="SCHEMA_ELIGIBILITY_UNVERIFIED", path_contains="P10.json", msg_contains="EV-900")


class TestSchemaSetCompletenessC3R1(unittest.TestCase):
    """AUDIT-03: Required schema-set completeness independent of populated dirs."""

    def test_c3r1_06_seven_schemas_omitted_unpopulated_dataset_fails_closed(self) -> None:
        from controller import schema_loading as sl

        cr = _load_cross_refs()
        schemas = sl.load_schemas(REPO_ROOT)
        seven = {k: v for k, v in schemas.items() if k != "dataset"}
        with tempfile.TemporaryDirectory() as td:
            repo = _make_repo(Path(td))
            idx = cr.build_record_index(repo, schemas=seven)
            self.assertFalse(idx.schema_set_complete)
            self.assertFalse(idx.schema_checked)
            _assert_has_finding(self, idx.load_errors, severity="ERROR", code="MISSING_SCHEMA", msg_contains="dataset")
            findings = cr.validate_cross_references(idx, repo_root=repo)
            _assert_code_counts(self, findings, {"INCOMPLETE_SCHEMA_SET": 1})

    def test_c3r1_07_empty_schema_dict_and_missing_populated_type(self) -> None:
        from controller import schema_loading as sl

        cr = _load_cross_refs()
        schemas = sl.load_schemas(REPO_ROOT)
        with tempfile.TemporaryDirectory() as td:
            repo = _make_repo(Path(td))
            _write_record(repo, "phase", "P10.json", _mk_phase("P10"))
            idx_empty = cr.build_record_index(repo, schemas={})
            self.assertFalse(idx_empty.schema_set_complete)
            self.assertEqual(len([f for f in idx_empty.load_errors if f["code"] == "MISSING_SCHEMA"]), 8)
            _assert_code_counts(self, cr.validate_cross_references(idx_empty, repo_root=repo), {"INCOMPLETE_SCHEMA_SET": 1})

            seven = {k: v for k, v in schemas.items() if k != "phase"}
            idx_part = cr.build_record_index(repo, schemas=seven)
            self.assertFalse(idx_part.schema_set_complete)
            _assert_has_finding(self, idx_part.load_errors, severity="ERROR", code="MISSING_SCHEMA", msg_contains="phase")
            _assert_has_finding(self, cr.validate_cross_references(idx_part, repo_root=repo), severity="ERROR", code="INCOMPLETE_SCHEMA_SET")

    def test_c3r1_08_invalid_schema_and_external_ref_in_supplied_schemas(self) -> None:
        from unittest import mock
        import socket
        from controller import schema_loading as sl

        cr = _load_cross_refs()
        schemas = sl.load_schemas(REPO_ROOT)
        bad_root = dict(schemas)
        bad_root["dataset"] = []  # type: ignore[assignment]
        ext = json.loads(json.dumps(schemas))
        ext["model"]["properties"]["id"] = {"$ref": "https://example.invalid/remote.json"}

        with tempfile.TemporaryDirectory() as td:
            repo = _make_repo(Path(td))
            idx_br = cr.build_record_index(repo, schemas=bad_root)
            self.assertFalse(idx_br.schema_set_complete)
            _assert_has_finding(self, idx_br.load_errors, severity="ERROR", code="INVALID_SCHEMA_TYPE")

            with (
                mock.patch("urllib.request.urlopen", side_effect=AssertionError("Network forbidden")),
                mock.patch.object(socket, "create_connection", side_effect=AssertionError("Socket forbidden")),
                mock.patch.object(socket.socket, "connect", side_effect=AssertionError("Socket forbidden")),
            ):
                idx_ext = cr.build_record_index(repo, schemas=ext)
            self.assertFalse(idx_ext.schema_set_complete)
            _assert_has_finding(self, idx_ext.load_errors, severity="ERROR", code="EXTERNAL_SCHEMA_REF")

    def test_c3r1_09_complete_supplied_schema_set_passes(self) -> None:
        from controller import schema_loading as sl

        cr = _load_cross_refs()
        schemas = sl.load_schemas(REPO_ROOT)
        with tempfile.TemporaryDirectory() as td:
            repo = _make_repo(Path(td))
            _write_record(repo, "phase", "P10.json", _mk_phase("P10"))
            idx = cr.build_record_index(repo, schemas=schemas)
            self.assertTrue(idx.schema_set_complete)
            self.assertTrue(idx.schema_checked)
            self.assertEqual(idx.load_errors, [])
            self.assertEqual(cr.validate_cross_references(idx, repo_root=repo), [])


class TestFilenameIdentityEligibilityC3R1(unittest.TestCase):
    """AUDIT-04: FILENAME_ID_MISMATCH disqualifies mandatory target eligibility."""

    def test_c3r1_10_filename_mismatch_evidence_disqualified_for_phase_and_review(self) -> None:
        cr = _load_cross_refs()
        with tempfile.TemporaryDirectory() as td:
            repo = _make_repo(Path(td))
            _write_record(repo, "evidence", "EV-902.json", _mk_evidence("EV-901", associated_refs=["P10"]))
            _write_record(repo, "review", "REV-900.json", _mk_review("REV-900", verdict="pass", supporting_evidence_ids=["EV-901"]))
            _write_record(repo, "phase", "P10.json", _mk_phase("P10", status="completed", evidence_ids=["EV-901"], review_ids=["REV-900"]))
            idx = cr.build_record_index(repo)
            self.assertTrue(idx.structural_validity[".brain/evidence/EV-902.json"])
            self.assertFalse(idx.identity_validity[".brain/evidence/EV-902.json"])
            self.assertFalse(idx.operational_validity[".brain/evidence/EV-902.json"])
            _assert_has_finding(self, idx.load_errors, severity="ERROR", code="FILENAME_ID_MISMATCH", path_contains="EV-902.json")
            findings = cr.validate_cross_references(idx, repo_root=repo)
            _assert_code_counts(self, findings, {"INELIGIBLE_TARGET_IDENTITY": 2})
            _assert_has_finding(self, findings, severity="ERROR", code="INELIGIBLE_TARGET_IDENTITY", path_contains="P10.json", msg_contains="EV-901")
            _assert_has_finding(self, findings, severity="ERROR", code="INELIGIBLE_TARGET_IDENTITY", path_contains="REV-900.json", msg_contains="EV-901")

    def test_c3r1_11_filename_mismatch_review_and_experiment_eval_disqualified(self) -> None:
        cr = _load_cross_refs()
        with tempfile.TemporaryDirectory() as td:
            repo = _make_repo(Path(td))
            _write_record(repo, "evidence", "EV-900.json", _mk_evidence("EV-900", associated_refs=["P10", "MDL-REL"]))
            _write_record(repo, "dataset", "DS-TEST-01.json", _mk_dataset("DS-TEST-01"))
            _write_record(repo, "experiment", "EXP-999-WRONG.json", _mk_experiment("EXP-900", status="completed", dataset_ids=["DS-TEST-01"], evidence_ids=["EV-900"]))
            _write_record(repo, "review", "REV-999-WRONG.json", _mk_review("REV-900", verdict="pass", supporting_evidence_ids=["EV-900"]))
            _write_record(
                repo,
                "model",
                "MDL-REL.json",
                _mk_model("MDL-REL", status="released", training_history=[{"experiment_id": "EXP-900", "stage": "pretrain"}], evaluation_refs=["EXP-900"], independent_review_id="REV-900"),
            )
            _write_record(repo, "phase", "P10.json", _mk_phase("P10", status="completed", evidence_ids=["EV-900"], review_ids=["REV-900"]))
            idx = cr.build_record_index(repo)
            findings = cr.validate_cross_references(idx, repo_root=repo)
            # P10->REV-900, MDL-REL->EXP-900, MDL-REL->REV-900
            _assert_code_counts(self, findings, {"INELIGIBLE_TARGET_IDENTITY": 3})
            _assert_has_finding(self, findings, severity="ERROR", code="INELIGIBLE_TARGET_IDENTITY", path_contains="P10.json", msg_contains="REV-900")
            _assert_has_finding(self, findings, severity="ERROR", code="INELIGIBLE_TARGET_IDENTITY", path_contains="MDL-REL.json", msg_contains="EXP-900")
            _assert_has_finding(self, findings, severity="ERROR", code="INELIGIBLE_TARGET_IDENTITY", path_contains="MDL-REL.json", msg_contains="REV-900")

    def test_c3r1_12_filename_mismatch_checkpoint_recovery_and_dup_preserved(self) -> None:
        cr = _load_cross_refs()
        with tempfile.TemporaryDirectory() as td:
            repo = _make_repo(Path(td))
            _write_record(repo, "evidence", "EV-900.json", _mk_evidence("EV-900", associated_refs=["P10"]))
            _write_record(repo, "evidence", "EV-900-COPY.json", _mk_evidence("EV-900", associated_refs=["P10"]))
            _write_record(repo, "phase", "P10.json", _mk_phase("P10", status="completed", evidence_ids=["EV-900"], independent_review_required=False))
            idx = cr.build_record_index(repo)
            self.assertEqual(len(idx.by_type["evidence"]["EV-900"]), 2)
            self.assertTrue(idx.identity_validity[".brain/evidence/EV-900.json"])
            self.assertFalse(idx.identity_validity[".brain/evidence/EV-900-COPY.json"])
            findings = cr.validate_cross_references(idx, repo_root=repo)
            _assert_code_counts(self, findings, {"DUPLICATE_RECORD_ID": 1, "AMBIGUOUS_REFERENCE": 1})


class TestGraphWitnessPropertiesC3R1(unittest.TestCase):
    """AUDIT-02: Genuine deterministic witnesses & no acyclic false positives."""

    def test_c3r1_13_overlapping_cycles_witness_validity_and_determinism(self) -> None:
        cr = _load_cross_refs()
        adj = {
            "IN": {"A"},
            "A": {"B", "C"},
            "B": {"A", "OUT"},
            "C": {"B"},
            "OUT": set(),
            "X": {"Y"},
            "Y": {"Z"},
            "Z": set(),
        }
        w1 = cr._find_cycles_iterative(adj)
        w2 = cr._find_cycles_iterative(adj)
        self.assertEqual(w1, w2)
        self.assertTrue(len(w1) >= 1)
        for cyc in w1:
            self.assertTrue(len(cyc) >= 2)
            for i in range(len(cyc)):
                self.assertIn(cyc[(i + 1) % len(cyc)], adj[cyc[i]])
            for acyc in ("IN", "OUT", "X", "Y", "Z"):
                self.assertNotIn(acyc, cyc)


def _reorder_dict_keys(obj: Any) -> Any:
    """Recursively return a deep copy with dictionary keys in reversed order."""
    if isinstance(obj, dict):
        return {k: _reorder_dict_keys(obj[k]) for k in reversed(list(obj.keys()))}
    if isinstance(obj, list):
        return [_reorder_dict_keys(item) for item in obj]
    return obj


class TestAuthoritativeSchemaIntegrityC3R2(unittest.TestCase):
    """AUDIT-05: Authoritative MARCUS-1 schema contract integrity."""

    def _load_auth(self) -> dict[str, dict[str, Any]]:
        from controller import schema_loading as sl

        return sl.load_schemas(REPO_ROOT)

    def _assert_contract_rejected(
        self,
        schemas: dict[str, Any],
        *,
        expected_code: str,
        path_contains: str,
    ) -> None:
        cr = _load_cross_refs()
        with tempfile.TemporaryDirectory() as td:
            repo = _make_repo(Path(td))
            _write_record(repo, "evidence", "EV-900.json", _mk_evidence("EV-900", associated_refs=["P10"]))
            _write_record(
                repo,
                "phase",
                "P10.json",
                _mk_phase("P10", status="completed", evidence_ids=["EV-900"], independent_review_required=False),
            )
            idx = cr.build_record_index(repo, schemas=schemas)
            self.assertFalse(idx.schema_set_complete)
            self.assertFalse(idx.schema_checked)
            _assert_has_finding(self, idx.load_errors, severity="ERROR", code=expected_code, path_contains=path_contains)
            findings = cr.validate_cross_references(idx, repo_root=repo)
            _assert_has_finding(self, findings, severity="ERROR", code="INCOMPLETE_SCHEMA_SET", path_contains=".brain/schemas")
            _assert_has_finding(self, findings, severity="ERROR", code="SCHEMA_ELIGIBILITY_UNVERIFIED", path_contains="P10.json", msg_contains="EV-900")

    def test_c3r2_01_empty_evidence_schema_and_missing_exec_command_rejected(self) -> None:
        cr = _load_cross_refs()
        schemas = self._load_auth()
        schemas["evidence"] = {}
        with tempfile.TemporaryDirectory() as td:
            repo = _make_repo(Path(td))
            ev = _mk_evidence("EV-900", associated_refs=["P10"])
            ev.pop("execution_command", None)
            _write_record(repo, "evidence", "EV-900.json", ev)
            _write_record(
                repo,
                "phase",
                "P10.json",
                _mk_phase("P10", status="completed", evidence_ids=["EV-900"], independent_review_required=False),
            )
            idx = cr.build_record_index(repo, schemas=schemas)
            self.assertFalse(idx.schema_set_complete)
            self.assertFalse(idx.schema_checked)
            _assert_has_finding(self, idx.load_errors, severity="ERROR", code="SCHEMA_CONTRACT_MISMATCH", path_contains="evidence.schema.json")
            findings = cr.validate_cross_references(idx, repo_root=repo)
            _assert_code_counts(self, findings, {"INCOMPLETE_SCHEMA_SET": 1, "SCHEMA_ELIGIBILITY_UNVERIFIED": 1})
            _assert_has_finding(self, findings, severity="ERROR", code="INCOMPLETE_SCHEMA_SET", path_contains=".brain/schemas")
            _assert_has_finding(self, findings, severity="ERROR", code="SCHEMA_ELIGIBILITY_UNVERIFIED", path_contains="P10.json", msg_contains="EV-900")

    def test_c3r2_02_permissive_boolean_schemas_rejected(self) -> None:
        for val in (True, False):
            with self.subTest(schema_val=val):
                schemas = self._load_auth()
                schemas["evidence"] = val  # type: ignore[assignment]
                self._assert_contract_rejected(schemas, expected_code="INVALID_SCHEMA_TYPE", path_contains="evidence.schema.json")

    def test_c3r2_03_same_id_with_weakened_body_and_removed_required_rejected(self) -> None:
        schemas = self._load_auth()
        weak = copy.deepcopy(schemas)
        weak["evidence"]["required"] = ["id"]
        self.assertEqual(weak["evidence"]["$id"], schemas["evidence"]["$id"])
        self._assert_contract_rejected(weak, expected_code="SCHEMA_CONTRACT_MISMATCH", path_contains="evidence.schema.json")

        removed = copy.deepcopy(schemas)
        removed["evidence"]["required"].remove("execution_command")
        self._assert_contract_rejected(removed, expected_code="SCHEMA_CONTRACT_MISMATCH", path_contains="evidence.schema.json")

    def test_c3r2_04_nested_constraint_and_additional_properties_and_record_type_rejected(self) -> None:
        base = self._load_auth()

        nested = copy.deepcopy(base)
        nested["evidence"]["properties"]["verification_status"]["enum"].append("unverified_custom")
        self._assert_contract_rejected(nested, expected_code="SCHEMA_CONTRACT_MISMATCH", path_contains="evidence.schema.json")

        addl = copy.deepcopy(base)
        addl["evidence"]["additionalProperties"] = True
        self._assert_contract_rejected(addl, expected_code="SCHEMA_CONTRACT_MISMATCH", path_contains="evidence.schema.json")

        rtype = copy.deepcopy(base)
        rtype["evidence"]["properties"]["record_type"]["const"] = "dataset"
        self._assert_contract_rejected(rtype, expected_code="SCHEMA_CONTRACT_MISMATCH", path_contains="evidence.schema.json")

    def test_c3r2_05_swapped_schemas_wrong_dialect_and_wrong_id_rejected(self) -> None:
        base = self._load_auth()

        swapped = copy.deepcopy(base)
        swapped["evidence"], swapped["dataset"] = swapped["dataset"], swapped["evidence"]
        self._assert_contract_rejected(swapped, expected_code="SCHEMA_CONTRACT_MISMATCH", path_contains="evidence.schema.json")

        dialect = copy.deepcopy(base)
        dialect["evidence"]["$schema"] = "https://json-schema.org/draft-07/schema#"
        self._assert_contract_rejected(dialect, expected_code="SCHEMA_CONTRACT_MISMATCH", path_contains="evidence.schema.json")

        bad_id = copy.deepcopy(base)
        bad_id["evidence"]["$id"] = "https://example.invalid/marcus/evidence.schema.json"
        self._assert_contract_rejected(bad_id, expected_code="SCHEMA_CONTRACT_MISMATCH", path_contains="evidence.schema.json")

    def test_c3r2_06_bool_vs_int_substitution_detected_in_schema_body(self) -> None:
        base = self._load_auth()
        mut = copy.deepcopy(base)
        mut["evidence"]["properties"]["verification_status"]["enum"] = [True]
        # Replace against an authoritative schema containing integer 1 via mock.
        auth_with_int = copy.deepcopy(base)
        auth_with_int["evidence"]["properties"]["verification_status"]["enum"] = [1]
        from unittest import mock
        from controller import schema_loading as sl

        self.assertFalse(sl.json_strict_equal(mut["evidence"], auth_with_int["evidence"]))
        with mock.patch("controller.cross_refs.load_schemas", return_value=auth_with_int):
            self._assert_contract_rejected(mut, expected_code="SCHEMA_CONTRACT_MISMATCH", path_contains="evidence.schema.json")

    def test_c3r2_07_authentic_deepcopy_and_reordered_keys_accepted(self) -> None:
        cr = _load_cross_refs()
        base = self._load_auth()
        deep = copy.deepcopy(base)
        reordered = _reorder_dict_keys(base)
        for label, mapping in (("authentic", base), ("deepcopy", deep), ("reordered", reordered)):
            with self.subTest(variant=label), tempfile.TemporaryDirectory() as td:
                repo = _make_repo(Path(td))
                _write_record(repo, "evidence", "EV-900.json", _mk_evidence("EV-900", associated_refs=["P10"]))
                _write_record(
                    repo,
                    "phase",
                    "P10.json",
                    _mk_phase("P10", status="completed", evidence_ids=["EV-900"], independent_review_required=False),
                )
                idx = cr.build_record_index(repo, schemas=mapping)
                self.assertTrue(idx.schema_set_complete)
                self.assertTrue(idx.schema_checked)
                self.assertEqual(idx.load_errors, [])
                self.assertEqual(cr.validate_cross_references(idx, repo_root=repo), [])

    def test_c3r2_08_supplied_mutation_does_not_affect_authoritative_or_subsequent_calls(self) -> None:
        cr = _load_cross_refs()
        mut = self._load_auth()
        mut["evidence"]["required"].remove("execution_command")
        with tempfile.TemporaryDirectory() as td:
            repo = _make_repo(Path(td))
            _write_record(repo, "phase", "P10.json", _mk_phase("P10"))
            idx_bad = cr.build_record_index(repo, schemas=mut)
            self.assertFalse(idx_bad.schema_set_complete)
            idx_ok = cr.build_record_index(repo)
            self.assertTrue(idx_ok.schema_set_complete)
            self.assertTrue(idx_ok.schema_checked)
            self.assertEqual(idx_ok.load_errors, [])

    def test_c3r2_09_partial_set_missing_authoritative_and_offline_external_ref(self) -> None:
        from unittest import mock
        import socket

        cr = _load_cross_refs()
        base = self._load_auth()
        seven = {k: v for k, v in base.items() if k != "dataset"}
        self._assert_contract_rejected(seven, expected_code="MISSING_SCHEMA", path_contains="dataset.schema.json")

        # Temp repo with incomplete .brain/schemas directory makes authoritative source unavailable.
        with tempfile.TemporaryDirectory() as td:
            repo = _make_repo(Path(td))
            (repo / ".brain" / "schemas").mkdir(parents=True, exist_ok=True)
            _write_record(repo, "phase", "P10.json", _mk_phase("P10"))
            idx_unavail = cr.build_record_index(repo, schemas=copy.deepcopy(base))
            self.assertFalse(idx_unavail.schema_set_complete)
            self.assertFalse(idx_unavail.schema_checked)
            _assert_has_finding(self, idx_unavail.load_errors, severity="ERROR", code="AUTHORITATIVE_SCHEMA_UNAVAILABLE", path_contains=".brain/schemas")
            _assert_has_finding(self, cr.validate_cross_references(idx_unavail, repo_root=repo), severity="ERROR", code="INCOMPLETE_SCHEMA_SET")

        # Malformed external $ref never triggers network access.
        ext = copy.deepcopy(base)
        ext["model"]["properties"]["id"] = {"$ref": "https://example.invalid/remote.json"}
        with (
            mock.patch("urllib.request.urlopen", side_effect=AssertionError("Network forbidden")),
            mock.patch.object(socket, "create_connection", side_effect=AssertionError("Socket forbidden")),
            mock.patch.object(socket.socket, "connect", side_effect=AssertionError("Socket forbidden")),
        ):
            self._assert_contract_rejected(ext, expected_code="EXTERNAL_SCHEMA_REF", path_contains="model.schema.json")

    def test_c3r2_10_live_repository_remains_authoritatively_valid(self) -> None:
        cr = _load_cross_refs()
        idx = cr.build_record_index(REPO_ROOT)
        self.assertTrue(idx.schema_set_complete)
        self.assertTrue(idx.schema_checked)
        self.assertEqual(idx.load_errors, [])
        self.assertEqual(cr.validate_cross_references(idx, repo_root=REPO_ROOT), [])


class TestDefensiveSchemaKeysC3R2(unittest.TestCase):
    """AUDIT-06: Defensive validation of supplied schema mapping keys."""

    def _base(self) -> dict[str, Any]:
        from controller import schema_loading as sl

        return sl.load_schemas(REPO_ROOT)

    def test_c3r2_11_single_malformed_keys_handled_without_type_error(self) -> None:
        cr = _load_cross_refs()
        cases = [
            ("int_key", 123, "INVALID_SCHEMA_KEY"),
            ("bool_true_key", True, "INVALID_SCHEMA_KEY"),
            ("bool_false_key", False, "INVALID_SCHEMA_KEY"),
            ("none_key", None, "INVALID_SCHEMA_KEY"),
            ("empty_key", "", "INVALID_SCHEMA_KEY"),
            ("whitespace_key", "   \t ", "INVALID_SCHEMA_KEY"),
            ("tuple_key", ("phase",), "INVALID_SCHEMA_KEY"),
            ("unsupported_str_key", "unknown_type", "UNSUPPORTED_SCHEMA_TYPE"),
        ]
        for label, bad_key, expected_code in cases:
            with self.subTest(case=label), tempfile.TemporaryDirectory() as td:
                repo = _make_repo(Path(td))
                mapping: dict[Any, Any] = dict(self._base())
                mapping[bad_key] = {}
                before_keys = list(mapping.keys())
                idx1 = cr.build_record_index(repo, schemas=mapping)
                idx2 = cr.build_record_index(repo, schemas=mapping)
                self.assertEqual(list(mapping.keys()), before_keys)
                self.assertFalse(idx1.schema_set_complete)
                self.assertFalse(idx1.schema_checked)
                self.assertEqual(idx1.load_errors, idx2.load_errors)
                _assert_has_finding(self, idx1.load_errors, severity="ERROR", code=expected_code, path_contains=".brain/schemas")
                findings = cr.validate_cross_references(idx1, repo_root=repo)
                _assert_has_finding(self, findings, severity="ERROR", code="INCOMPLETE_SCHEMA_SET", path_contains=".brain/schemas")

    def test_c3r2_12_mixed_heterogeneous_keys_and_no_repr_or_fs_leak(self) -> None:
        from unittest import mock

        cr = _load_cross_refs()
        secret_sentinel = "SENSITIVE_KEY_TOKEN_DO_NOT_LEAK"
        mapping: dict[Any, Any] = dict(self._base())
        mapping[123] = {}
        mapping[None] = {}
        mapping[secret_sentinel] = {}
        mapping[("bad", "key")] = {}
        mapping[""] = {}

        with tempfile.TemporaryDirectory() as td:
            repo = _make_repo(Path(td))
            with mock.patch("controller.cross_refs.resolve_safe", side_effect=AssertionError("Must not probe FS from malformed key")):
                idx = cr.build_record_index(repo, schemas=mapping)
            self.assertFalse(idx.schema_set_complete)
            self.assertFalse(idx.schema_checked)
            self.assertEqual(len([f for f in idx.load_errors if f["code"] == "INVALID_SCHEMA_KEY"]), 4)
            self.assertEqual(len([f for f in idx.load_errors if f["code"] == "UNSUPPORTED_SCHEMA_TYPE"]), 1)
            joined = json.dumps(idx.load_errors)
            self.assertNotIn(secret_sentinel, joined)
            self.assertNotIn("123", joined)


if __name__ == "__main__":
    unittest.main()
