#!/usr/bin/env python3
"""TDD RED tests for MARCUS-1 P08 DAG validation and dependency readiness.

Status: TDD RED baseline (`TASK-003B-1-R1`). Production module
`.brain/controller/readiness.py` does NOT exist yet.

Contract & Governance Attribution:
- [APPROVED REQUIREMENT] Frozen SPEC-001 v1.0.0 (Sec. 05, 06.2, 06.3, 14, 22)
  and owner-approved OD-1 (`2027-01-02`):
  * Direct mandatory dependency readiness, transitive historical verification
    completeness, and execution authorization remain strictly separated.
  * Only direct mandatory dependencies with `status == "completed"` satisfy
    verified completion automatically. Direct `historically_reported_completed`
    dependencies do NOT satisfy verified completion (OD-1 Option A: strict;
    blocks P10, P12, P17 while surfacing explicit diagnostics).
  * Owner-approved closures of P06 and P07 remain recognized; transitive
    `P00`-`P05` ancestors emit deterministic historical warnings.
  * `deferred` phases never appear in `eligible`; with `include_deferred=True`
    they appear only in `deferred_advisory`.
  * Eligible ordering is deterministic: `(tier_priority, phase_id)` with
    `CORE: 0, REL: 1, OPT: 2, FUT: 3`.
  * Readiness is strictly advisory (`advisory_only=True`, `authorized=False`).
- [EXISTING REUSED INTERFACE] Reuses `validate_governance` helpers
  (`kahns_topological_sort`, `longest_chain`, `mandatory_ancestors`, `Finding`)
  and `controller.cross_refs` (`RecordIndex`, `validate_cross_references`)
  without duplicating operational eligibility rules or modifying existing modules.
- [PROPOSED INTERFACE] Exact function names and dict shapes below are proposed
  contracts for `controller.readiness` (not literally prescribed by SPEC-001):
  * `TIER_PRIORITY: dict[str, int] = {"CORE": 0, "REL": 1, "OPT": 2, "FUT": 3}`
  * `evaluate_dag(source: dict[str, dict[str, Any]] | RecordIndex) -> dict[str, Any]`
      Keys: `valid`, `nodes`, `mandatory_edges`, `optional_edges`, `topo_order`,
      `unresolved_nodes`, `mandatory_cycle_members`, `combined_cycle_members`,
      `mandatory_cycles`, `combined_cycles`, `longest_mandatory_chain`,
      `mandatory_ancestors_map`, `findings`.
  * `evaluate_phase_readiness(phase_id: str, source: dict[str, dict[str, Any]] | RecordIndex) -> dict[str, Any]`
      Keys: `phase_id`, `status`, `release_tier`, `dag_valid`, `record_valid`,
      `direct_mandatory`, `direct_optional`, `direct_blockers`,
      `blocked_by_historical_direct`, `transitive_historical_ancestors`,
      `historical_warning`, `ancestry_verification` (`"fully_verified"` |
      `"historical_unverified"` | `"unknown"`), `dependencies_satisfied`,
      `eligible_to_start`, `advisory_only` (`True`), `authorized` (`False`),
      `findings`.
  * `list_next_phases(source: dict[str, dict[str, Any]] | RecordIndex, *, tier: str | None = None, include_deferred: bool = False) -> dict[str, Any]`
      Keys: `dag_valid`, `eligible`, `deferred_advisory`, `blocked`,
      `historical_warning`, `advisory_only` (`True`), `authorized` (`False`),
      `findings`. Raises `ValueError` for unknown `tier`.
- `direct_blockers` vs `blocked_by_historical_direct` contract (`R1-01`):
  * `direct_blockers` contains ALL unsatisfied direct mandatory dependencies
    (missing, non-`completed` ordinary statuses, and direct
    `historically_reported_completed` dependencies under OD-1 Option A),
    deduplicated and sorted lexicographically by phase ID.
  * `blocked_by_historical_direct` is the sorted, deduplicated subset of
    `direct_blockers` whose status is `historically_reported_completed`.
- Reduced synthetic topology notice (`R1-01`):
  * `_synthetic_historical_chain()` is an intentionally reduced 13-node
    topology (`P00`-`P08`, `P10`, `P12`, `P16`, `P17`), NOT the full 60-phase
    live graph. Live `P16.json` depends on `["P14", "P15"]`; those nodes are
    omitted in the reduced fixture, where `P16` has `dependencies=[]` to
    isolate `P17`'s three live mandatory dependencies `["P03", "P12", "P16"]`.
- Operational verification layers & `RecordIndex` interface gap (`R1-03`):
  * Distinguish four layers explicitly:
    1. Schema-valid individual record (`validate_record()`).
    2. Referentially consistent record collection (`validate_cross_references()`).
    3. Operationally eligible `RecordIndex` entry (`structural_validity`,
       `identity_validity`, `operational_validity`, `schema_checked`,
       `schema_set_complete`).
    4. Dependency-ready phase (`evaluate_phase_readiness()` / `list_next_phases()`).
  * Interface gap: `build_record_index()` does NOT run
    `validate_cross_references(index)`. A `RecordIndex` alone proves per-record
    schema/identity/operational validity and duplicate-key status, NOT that a
    completed phase's referenced `EV-*`/`REV-*` records exist, are verified, are
    unambiguously associated, or pass review rules.
  * Proposed solution for `TASK-003B-2` (no production API change here, no
    second authoritative index): when `source` is a `RecordIndex`,
    `readiness.py` should either invoke `controller.cross_refs.validate_cross_references(source)`
    directly (and/or accept an optional precomputed `cross_ref_findings`
    argument) and expose explicit `cross_refs_checked` / `cross_ref_valid`
    status fields so callers never conflate structural validity with completed
    semantic cross-reference verification.
- Algorithmic complexity notes (`R1-05`):
  * Standard Kahn topological sort: `O(V + E)` time, `O(V + E)` space.
  * Standard SCC discovery (iterative Tarjan/Kosaraju): `O(V + E)` time.
  * Single mandatory ancestor traversal (`mandatory_ancestors`): `O(V + E)` time.
  * Repeated independent ancestor traversals for all `V` vertices:
    `O(V * (V + E))` worst-case time.
  * Materialized `mandatory_ancestors_map`: `O(V^2)` worst-case output space.
  * Additional deterministic sorting costs: sorting adjacency/queues/nodes/
    findings adds `O(E log V)` / `O(V log V)` / `O(F log F)` (and sorting each
    materialized ancestor set adds up to `O(V^2 log V)` worst-case).
  * Existing validator-specific overhead (unchanged in `validate_governance.py`):
    `kahns_topological_sort()` evaluates
    `sorted(n for n in nodes if n not in set(order))`, rebuilding `set(order)`
    on every node iteration (`O(V^2)` instead of `O(V)`).
  * Concrete scale illustration: a 60-vertex linear chain has `59` direct
    mandatory edges (`60 - 1`) but `1,770` transitive ancestor relationships
    (`60 * 59 / 2 = 1770`).
- Side-effect isolation caveat (`R1-04C`):
  * Python-level `unittest.mock` guards verify covered Python call paths only;
    they do NOT provide operating-system sandbox isolation.
- [UNRESOLVED] No CLI flags, disk/budget checks, approvals, or SHA-256 hashing
  are implemented or tested in this increment.

Proposed stable diagnostic codes:
- Graph structure: `SELF_DEPENDENCY`, `SELF_OPTIONAL_DEPENDENCY`,
  `DUPLICATE_DEPENDENCY`, `DUPLICATE_OPTIONAL_DEPENDENCY`, `DEPENDENCY_OVERLAP`,
  `MISSING_DEPENDENCY`, `MISSING_OPTIONAL_DEPENDENCY`, `INVALID_PHASE_ID`,
  `INVALID_DEPENDENCY_VALUE`, `INVALID_DEPENDENCY_CONTAINER`,
  `DUPLICATE_PHASE_ID`, `INVALID_PHASE_STATUS`, `MISSING_PHASE_STATUS`,
  `CIRCULAR_DEPENDENCY`, `OPTIONAL_CIRCULAR_DEPENDENCY`, `UNRESOLVED_TOPO_NODE`
- Historical & operational: `HISTORICAL_DIRECT_DEPENDENCY` (WARNING),
  `HISTORICAL_UNVERIFIED_ANCESTOR` (WARNING), `SCHEMA_INVALID_PHASE`,
  `AMBIGUOUS_PHASE_RECORD`, `SCHEMA_ELIGIBILITY_UNVERIFIED`,
  `INCOMPLETE_SCHEMA_SET`, `PHASE_NOT_FOUND`
- Reused upstream `schema_loading` / `cross_refs` codes expected in operational
  integration scenarios: `UNSUPPORTED_SCHEMA_VERSION`, `MISSING_SCHEMA`,
  `MISSING_EVIDENCE_REF`, `UNRELATED_EVIDENCE_REF`, `SCHEMA_INVALID_TARGET`,
  `AMBIGUOUS_REFERENCE`, `UNVERIFIED_COMPLETION_EVIDENCE`,
  `NON_PASSING_REVIEW_REF`, `NON_INDEPENDENT_REVIEW_REF`,
  `UNVERIFIED_REVIEW_EVIDENCE_REF`, `UNRELATED_REVIEW_EVIDENCE_REF`

Uses lazy imports so `unittest` discovers every individual test method even
before `.brain/controller/readiness.py` exists (RED phase).

Run with project .venv Python:
    .\\.venv\\Scripts\\python.exe -B -m unittest discover -s .brain/controller/tests -p "test_readiness.py" -v
"""

from __future__ import annotations

import builtins
import contextlib
import copy
import io
import json
import os
import random
import shutil
import socket
import subprocess
import sys
import tempfile
import unittest
import urllib.request
from collections import Counter, deque
from pathlib import Path
from types import ModuleType
from typing import Any
from unittest import mock

REPO_ROOT = Path(__file__).resolve().parents[3]
BRAIN_DIR = REPO_ROOT / ".brain"

if str(BRAIN_DIR) not in sys.path:
    sys.path.insert(0, str(BRAIN_DIR))

_PROHIBITED_IMPORTS: frozenset[str] = frozenset(
    {"torch", "cuda", "transformers", "safetensors", "datasets", "sentencepiece"}
)


def _load_readiness() -> ModuleType:
    """Lazy import so unittest discovers every test before readiness.py exists."""
    from controller import readiness  # type: ignore[attr-defined]

    return readiness


def _node(
    pid: str,
    *,
    deps: Any = None,
    opts: Any = None,
    status: Any = "planned",
    tier: str = "CORE",
    title: str | None = None,
    evidence_verified: bool = False,
) -> dict[str, Any]:
    """Minimal pure in-memory phase graph node (NOT full operational schema)."""
    rec: dict[str, Any] = {
        "id": pid,
        "title": title or f"Synthetic {pid}",
        "status": status,
        "release_tier": tier,
        "dependencies": [] if deps is None else deps,
        "optional_dependencies": [] if opts is None else opts,
    }
    if status == "historically_reported_completed":
        rec["historical_completion"] = {
            "reported_source": "synthetic historical record",
            "evidence_verified": evidence_verified,
        }
    return rec


def _mk_schema_phase(
    pid: str,
    *,
    deps: list[str] | None = None,
    opts: list[str] | None = None,
    status: str = "planned",
    tier: str = "CORE",
    title: str | None = None,
    evidence_ids: list[str] | None = None,
    review_ids: list[str] | None = None,
    independent_review_required: bool = False,
    schema_version: str = "1.1.0",
) -> dict[str, Any]:
    """Build a phase dict conforming strictly to `.brain/schemas/phase.schema.json` v1.1.0."""
    phase: dict[str, Any] = {
        "schema_version": schema_version,
        "record_type": "phase",
        "id": pid,
        "title": title or f"Operational synthetic phase {pid}",
        "release_tier": tier,
        "objectives": [f"Objective for {pid}."],
        "dependencies": list(deps or ()),
        "optional_dependencies": list(opts or ()),
        "status": status,
        "tasks": [
            {
                "task_id": "TASK-001",
                "title": f"Task for {pid}",
                "status": "completed" if status == "completed" else "planned",
            }
        ],
        "acceptance_criteria": [f"Criteria for {pid}."],
        "required_evidence": [f"Evidence for {pid}."],
        "learning_objectives": [f"Learning objective for {pid}."],
        "review_requirements": {
            "independent_review_required": independent_review_required,
            "owner_approval_required": False,
        },
        "completion_conditions": [
            {"description": f"Condition for {pid}", "met": status == "completed"}
        ],
    }
    if status == "completed":
        phase["started_at"] = "2027-01-01T10:00:00Z"
        phase["completed_at"] = "2027-01-01T12:00:00Z"
        phase["evidence_ids"] = list(evidence_ids if evidence_ids is not None else ["EV-9001"])
    elif evidence_ids is not None:
        phase["evidence_ids"] = list(evidence_ids)
    if review_ids is not None:
        phase["review_ids"] = list(review_ids)
    if status == "historically_reported_completed":
        phase["historical_completion"] = {
            "reported_source": "Pre-governance claim",
            "evidence_verified": False,
        }
    return phase


def _mk_schema_evidence(
    ev_id: str,
    *,
    associated_refs: list[str],
    verification_status: str = "verified",
    verified_by: str | None = "synthetic-reviewer",
    verified_at: str | None = "2027-01-01T12:30:00Z",
    outcome: str = "pass",
    schema_version: str = "1.0.0",
) -> dict[str, Any]:
    """Build a synthetic evidence dict conforming to `.brain/schemas/evidence.schema.json`."""
    ev: dict[str, Any] = {
        "schema_version": schema_version,
        "record_type": "evidence",
        "id": ev_id,
        "title": f"Synthetic evidence {ev_id}",
        "associated_refs": list(associated_refs),
        "evidence_type": "unit_test",
        "execution_command": "synthetic-check --offline",
        "environment": {
            "os": "Synthetic-OS",
            "python_executable": "synthetic-python",
            "python_version": "3.12.16",
        },
        "timestamp": "2027-01-01T12:00:00Z",
        "result": {
            "outcome": outcome,
            "exit_code": 0 if outcome == "pass" else 1,
            "summary": f"Synthetic outcome {outcome} for {ev_id}.",
        },
        "artifacts": [],
        "verification_status": verification_status,
    }
    if verification_status == "verified":
        if verified_by is not None:
            ev["verified_by"] = verified_by
        if verified_at is not None:
            ev["verified_at"] = verified_at
    else:
        ev["verified_by"] = None
        ev["verified_at"] = None
    return ev


def _mk_schema_review(
    rev_id: str,
    *,
    supporting_evidence_ids: list[str],
    verdict: str = "pass",
    is_independent: bool = True,
    schema_version: str = "1.0.0",
    required_corrections: list[str] | None = None,
) -> dict[str, Any]:
    """Build a synthetic review dict conforming to `.brain/schemas/review.schema.json`."""
    corrections = list(required_corrections or ())
    if verdict in ("changes_requested", "fail") and not corrections:
        corrections = ["Synthetic required correction."]
    return {
        "schema_version": schema_version,
        "record_type": "review",
        "id": rev_id,
        "scope": f"Synthetic review scope for {rev_id}",
        "reviewer": {
            "identity_or_role": "Synthetic Independent Reviewer",
            "kind": "separate_agent",
        },
        "independent_review": {
            "is_independent": is_independent,
            "declaration": "Synthetic independence declaration.",
        },
        "reviewed_revision": {
            "git_commit": "a1b2c3d4e5f60718293a4b5c6d7e8f9012345678",
            "branch": "synthetic/branch",
        },
        "verification_methods": ["Synthetic verification method"],
        "findings": [],
        "supporting_evidence_ids": list(supporting_evidence_ids),
        "verdict": verdict,
        "required_corrections": corrections,
        "reviewed_at": "2027-01-01T13:00:00Z",
    }


def _write_operational_completed_phase(
    repo: Path,
    pid: str,
    *,
    deps: list[str] | None = None,
    opts: list[str] | None = None,
    tier: str = "CORE",
    ev_id: str = "EV-9001",
    ev_refs: list[str] | None = None,
    ev_status: str = "verified",
    ev_verified_by: str | None = "synthetic-reviewer",
    ev_verified_at: str | None = "2027-01-01T12:30:00Z",
    write_evidence: bool = True,
    review_id: str | None = None,
    review_verdict: str = "pass",
    review_independent: bool = True,
    review_supporting_ev_ids: list[str] | None = None,
    independent_review_required: bool = False,
    schema_version: str = "1.1.0",
) -> None:
    """Write a completed phase plus optional matching synthetic evidence/review."""
    if write_evidence:
        _write_json(
            repo / f".brain/evidence/{ev_id}.json",
            _mk_schema_evidence(
                ev_id,
                associated_refs=ev_refs if ev_refs is not None else [pid],
                verification_status=ev_status,
                verified_by=ev_verified_by,
                verified_at=ev_verified_at,
            ),
        )
    rev_ids: list[str] | None = None
    if review_id is not None:
        rev_ids = [review_id]
        _write_json(
            repo / f".brain/reviews/{review_id}.json",
            _mk_schema_review(
                review_id,
                supporting_evidence_ids=(
                    review_supporting_ev_ids if review_supporting_ev_ids is not None else [ev_id]
                ),
                verdict=review_verdict,
                is_independent=review_independent,
            ),
        )
    _write_json(
        repo / f".brain/phases/{pid}.json",
        _mk_schema_phase(
            pid,
            deps=deps,
            opts=opts,
            status="completed",
            tier=tier,
            evidence_ids=[ev_id],
            review_ids=rev_ids,
            independent_review_required=independent_review_required or (review_id is not None),
            schema_version=schema_version,
        ),
    )


def _synthetic_historical_chain(
    *,
    p03_status: str = "historically_reported_completed",
    p08_status: str = "planned",
    p12_status: str = "planned",
    p16_status: str = "planned",
) -> dict[str, dict[str, Any]]:
    """Reduced 13-node synthetic topology mirroring key live dependencies.

    NOTE: Intentionally omits `P14`/`P15` (so synthetic `P16` has `deps=[]`),
    while preserving live `P17` mandatory dependencies `["P03", "P12", "P16"]`.
    """
    return {
        "P00": _node("P00", status="historically_reported_completed"),
        "P01": _node("P01", deps=["P00"], status="historically_reported_completed"),
        "P02": _node("P02", deps=["P01"], status="historically_reported_completed"),
        "P03": _node("P03", deps=["P02"], status=p03_status),
        "P04": _node("P04", deps=["P01", "P02"], status="historically_reported_completed"),
        "P05": _node("P05", deps=["P00"], status="historically_reported_completed"),
        "P06": _node("P06", deps=["P00", "P01", "P02", "P03", "P04", "P05"], status="completed"),
        "P07": _node("P07", deps=["P06"], status="completed"),
        "P08": _node("P08", deps=["P06", "P07"], status=p08_status),
        "P10": _node("P10", deps=["P03", "P04", "P06"], status="planned"),
        "P12": _node("P12", deps=["P02"], status=p12_status),
        "P16": _node("P16", deps=[], status=p16_status),
        "P17": _node("P17", deps=["P03", "P12", "P16"], status="planned"),
    }


def _snapshot_record_index(idx: Any) -> dict[str, Any]:
    """Build a deterministic deep snapshot of observable `RecordIndex` state."""
    by_type_snap: list[tuple[str, list[tuple[str, list[tuple[str, dict[str, Any]]]]]]] = []
    for rtype in sorted(idx.by_type.keys()):
        bucket = idx.by_type[rtype]
        id_snaps: list[tuple[str, list[tuple[str, dict[str, Any]]]]] = []
        for rid in sorted(bucket.keys()):
            entries_snap = [
                (e.rel_path, copy.deepcopy(e.data))
                for e in bucket[rid]
            ]
            id_snaps.append((rid, entries_snap))
        by_type_snap.append((rtype, id_snaps))
    return {
        "by_type": by_type_snap,
        "task_owners": copy.deepcopy(idx.task_owners),
        "duplicate_keys": sorted(idx.duplicate_keys),
        "load_errors": copy.deepcopy(idx.load_errors),
        "repo_root": str(idx.repo_root) if idx.repo_root is not None else None,
        "schema_set_complete": idx.schema_set_complete,
        "schema_checked": idx.schema_checked,
        "schema_validity": copy.deepcopy(idx.schema_validity),
        "structural_validity": copy.deepcopy(idx.structural_validity),
        "identity_validity": copy.deepcopy(idx.identity_validity),
        "operational_validity": copy.deepcopy(idx.operational_validity),
        "schema_error_counts": copy.deepcopy(idx.schema_error_counts),
        "_id_to_types": copy.deepcopy(idx._id_to_types),
    }


def _is_write_mode(mode: Any) -> bool:
    return isinstance(mode, str) and any(ch in mode for ch in ("w", "a", "x", "+"))


@contextlib.contextmanager
def _side_effect_guards() -> Any:
    """Block network, subprocess, FS write, and prohibited ML/GPU imports.

    Python-level mocks cover intercepted Python call paths only; they do not
    provide operating-system sandbox isolation.
    """
    real_open = builtins.open
    real_io_open = io.open
    real_import = builtins.__import__
    write_attempts: list[tuple[str, Any]] = []
    prohibited_imports: list[str] = []
    before_modules = set(sys.modules.keys())

    def _guarded_open(file: Any, mode: str = "r", *args: Any, **kwargs: Any) -> Any:
        if _is_write_mode(mode):
            write_attempts.append(("builtins.open", mode))
            raise AssertionError(f"Filesystem write mode forbidden via builtins.open: {mode!r}")
        return real_open(file, mode, *args, **kwargs)

    def _guarded_io_open(file: Any, mode: str = "r", *args: Any, **kwargs: Any) -> Any:
        if _is_write_mode(mode):
            write_attempts.append(("io.open", mode))
            raise AssertionError(f"Filesystem write mode forbidden via io.open: {mode!r}")
        return real_io_open(file, mode, *args, **kwargs)

    def _guarded_import(
        name: str,
        globals_: Any = None,
        locals_: Any = None,
        fromlist: Any = (),
        level: int = 0,
    ) -> Any:
        root_pkg = name.split(".", 1)[0]
        if root_pkg in _PROHIBITED_IMPORTS:
            prohibited_imports.append(name)
            raise AssertionError(f"Prohibited ML/GPU import attempted: {name!r}")
        return real_import(name, globals_, locals_, fromlist, level)

    with contextlib.ExitStack() as stack:
        mocks: dict[str, mock.Mock] = {
            "urlopen": stack.enter_context(
                mock.patch.object(urllib.request, "urlopen", side_effect=AssertionError("Network forbidden"))
            ),
            "create_connection": stack.enter_context(
                mock.patch.object(socket, "create_connection", side_effect=AssertionError("Socket forbidden"))
            ),
            "socket_connect": stack.enter_context(
                mock.patch.object(socket.socket, "connect", side_effect=AssertionError("Socket connect forbidden"))
            ),
            "socket_connect_ex": stack.enter_context(
                mock.patch.object(socket.socket, "connect_ex", side_effect=AssertionError("Socket connect_ex forbidden"))
            ),
            "subprocess_run": stack.enter_context(
                mock.patch.object(subprocess, "run", side_effect=AssertionError("Subprocess run forbidden"))
            ),
            "subprocess_popen": stack.enter_context(
                mock.patch.object(subprocess, "Popen", side_effect=AssertionError("Subprocess Popen forbidden"))
            ),
            "os_system": stack.enter_context(
                mock.patch.object(os, "system", side_effect=AssertionError("os.system forbidden"))
            ),
            "path_write_text": stack.enter_context(
                mock.patch.object(Path, "write_text", side_effect=AssertionError("Path.write_text forbidden"))
            ),
            "path_write_bytes": stack.enter_context(
                mock.patch.object(Path, "write_bytes", side_effect=AssertionError("Path.write_bytes forbidden"))
            ),
            "path_touch": stack.enter_context(
                mock.patch.object(Path, "touch", side_effect=AssertionError("Path.touch forbidden"))
            ),
            "path_mkdir": stack.enter_context(
                mock.patch.object(Path, "mkdir", side_effect=AssertionError("Path.mkdir forbidden"))
            ),
            "path_unlink": stack.enter_context(
                mock.patch.object(Path, "unlink", side_effect=AssertionError("Path.unlink forbidden"))
            ),
            "path_rename": stack.enter_context(
                mock.patch.object(Path, "rename", side_effect=AssertionError("Path.rename forbidden"))
            ),
            "path_replace": stack.enter_context(
                mock.patch.object(Path, "replace", side_effect=AssertionError("Path.replace forbidden"))
            ),
        }
        stack.enter_context(mock.patch.object(builtins, "open", _guarded_open))
        stack.enter_context(mock.patch.object(io, "open", _guarded_io_open))
        stack.enter_context(mock.patch.object(builtins, "__import__", _guarded_import))
        yield {
            "mocks": mocks,
            "write_attempts": write_attempts,
            "prohibited_imports": prohibited_imports,
            "before_modules": before_modules,
        }


def _codes(findings: list[dict[str, str]], *, severity: str | None = None) -> set[str]:
    return {f["code"] for f in findings if severity is None or f["severity"] == severity}


def _code_counts(findings: list[dict[str, str]], *, severity: str = "ERROR") -> Counter[str]:
    return Counter(f["code"] for f in findings if f["severity"] == severity)


def _write_json(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")


# ---------------------------------------------------------------------------
# Group A — Basic Graph Validity
# ---------------------------------------------------------------------------


class TestBasicGraphValidityA(unittest.TestCase):
    """A01-A10: Valid DAG topologies produce complete deterministic ordering."""

    def test_a01_single_node_graph(self) -> None:
        rd = _load_readiness()
        res = rd.evaluate_dag({"P00": _node("P00")})
        self.assertTrue(res["valid"])
        self.assertEqual(res["nodes"], ["P00"])
        self.assertEqual(res["topo_order"], ["P00"])
        self.assertEqual(res["mandatory_edges"], [])
        self.assertEqual(res["optional_edges"], [])
        self.assertEqual(res["findings"], [])

    def test_a02_linear_dependency_chain(self) -> None:
        rd = _load_readiness()
        g = {
            "P01": _node("P01"),
            "P02": _node("P02", deps=["P01"]),
            "P03": _node("P03", deps=["P02"]),
        }
        res = rd.evaluate_dag(g)
        self.assertTrue(res["valid"])
        self.assertEqual(res["topo_order"], ["P01", "P02", "P03"])
        self.assertEqual(res["mandatory_edges"], [("P01", "P02"), ("P02", "P03")])
        self.assertEqual(res["findings"], [])

    def test_a03_diamond_dependency_graph(self) -> None:
        rd = _load_readiness()
        g = {
            "P00": _node("P00"),
            "P01": _node("P01", deps=["P00"]),
            "P02": _node("P02", deps=["P00"]),
            "P03": _node("P03", deps=["P01", "P02"]),
        }
        res = rd.evaluate_dag(g)
        self.assertTrue(res["valid"])
        order = res["topo_order"]
        self.assertEqual(len(order), 4)
        self.assertEqual(len(set(order)), 4)
        self.assertLess(order.index("P00"), order.index("P01"))
        self.assertLess(order.index("P00"), order.index("P02"))
        self.assertLess(order.index("P01"), order.index("P03"))
        self.assertLess(order.index("P02"), order.index("P03"))

    def test_a04_multiple_independent_roots(self) -> None:
        rd = _load_readiness()
        g = {
            "P00": _node("P00"),
            "P10": _node("P10"),
            "P20": _node("P20", deps=["P00", "P10"]),
        }
        res = rd.evaluate_dag(g)
        self.assertTrue(res["valid"])
        self.assertEqual(set(res["topo_order"]), {"P00", "P10", "P20"})
        self.assertEqual(res["findings"], [])

    def test_a05_disconnected_valid_components(self) -> None:
        rd = _load_readiness()
        g = {
            "P00": _node("P00"),
            "P01": _node("P01", deps=["P00"]),
            "P50": _node("P50"),
            "P51": _node("P51", deps=["P50"]),
        }
        res = rd.evaluate_dag(g)
        self.assertTrue(res["valid"])
        self.assertEqual(len(res["topo_order"]), 4)
        self.assertLess(res["topo_order"].index("P00"), res["topo_order"].index("P01"))
        self.assertLess(res["topo_order"].index("P50"), res["topo_order"].index("P51"))

    def test_a06_multiple_terminal_phases(self) -> None:
        rd = _load_readiness()
        g = {
            "P00": _node("P00"),
            "P01": _node("P01", deps=["P00"]),
            "P02": _node("P02", deps=["P00"]),
        }
        res = rd.evaluate_dag(g)
        self.assertTrue(res["valid"])
        self.assertEqual(res["topo_order"][0], "P00")
        self.assertEqual(set(res["topo_order"][1:]), {"P01", "P02"})

    def test_a07_empty_graph(self) -> None:
        rd = _load_readiness()
        res = rd.evaluate_dag({})
        self.assertTrue(res["valid"])
        self.assertEqual(res["nodes"], [])
        self.assertEqual(res["topo_order"], [])
        self.assertEqual(res["longest_mandatory_chain"], [])
        self.assertEqual(res["findings"], [])

    def test_a08_non_contiguous_phase_ids(self) -> None:
        rd = _load_readiness()
        g = {
            "P02": _node("P02"),
            "P42": _node("P42", deps=["P02"]),
            "P105": _node("P105", deps=["P42"]),
        }
        res = rd.evaluate_dag(g)
        self.assertTrue(res["valid"])
        self.assertEqual(res["topo_order"], ["P02", "P42", "P105"])

    def test_a09_multiple_prerequisites(self) -> None:
        rd = _load_readiness()
        g = {
            "P00": _node("P00"),
            "P01": _node("P01"),
            "P02": _node("P02"),
            "P03": _node("P03", deps=["P02", "P00", "P01"], opts=[]),
        }
        res = rd.evaluate_dag(g)
        self.assertTrue(res["valid"])
        self.assertEqual(res["topo_order"][-1], "P03")
        self.assertEqual(len(res["mandatory_edges"]), 3)

    def test_a10_input_permutation_invariance(self) -> None:
        rd = _load_readiness()
        base = [
            ("P00", _node("P00")),
            ("P01", _node("P01", deps=["P00"])),
            ("P02", _node("P02", deps=["P00"])),
            ("P03", _node("P03", deps=["P01", "P02"])),
            ("P04", _node("P04", deps=["P03"])),
        ]
        r_fwd = rd.evaluate_dag(dict(base))
        r_rev = rd.evaluate_dag(dict(reversed(base)))
        self.assertEqual(r_fwd, r_rev)


# ---------------------------------------------------------------------------
# Group B — Invalid Graph Structure
# ---------------------------------------------------------------------------


class TestInvalidGraphStructureB(unittest.TestCase):
    """Malformed edges, containers, IDs, duplicates, and operational failures."""

    def test_b01_mandatory_self_dependency(self) -> None:
        rd = _load_readiness()
        res = rd.evaluate_dag({"P01": _node("P01", deps=["P01"])})
        self.assertFalse(res["valid"])
        self.assertIn("SELF_DEPENDENCY", _codes(res["findings"], severity="ERROR"))

    def test_b02_optional_self_dependency(self) -> None:
        rd = _load_readiness()
        res = rd.evaluate_dag({"P01": _node("P01", opts=["P01"])})
        self.assertFalse(res["valid"])
        self.assertIn("SELF_OPTIONAL_DEPENDENCY", _codes(res["findings"], severity="ERROR"))

    def test_b03_duplicate_mandatory_and_optional_edges(self) -> None:
        rd = _load_readiness()
        g_m = {"P00": _node("P00"), "P01": _node("P01", deps=["P00", "P00"])}
        res_m = rd.evaluate_dag(g_m)
        self.assertFalse(res_m["valid"])
        self.assertIn("DUPLICATE_DEPENDENCY", _codes(res_m["findings"], severity="ERROR"))

        g_o = {"P00": _node("P00"), "P01": _node("P01", opts=["P00", "P00"])}
        res_o = rd.evaluate_dag(g_o)
        self.assertFalse(res_o["valid"])
        self.assertIn("DUPLICATE_OPTIONAL_DEPENDENCY", _codes(res_o["findings"], severity="ERROR"))

    def test_b04_mandatory_optional_overlap(self) -> None:
        rd = _load_readiness()
        g = {"P00": _node("P00"), "P01": _node("P01", deps=["P00"], opts=["P00"])}
        res = rd.evaluate_dag(g)
        self.assertFalse(res["valid"])
        self.assertIn("DEPENDENCY_OVERLAP", _codes(res["findings"], severity="ERROR"))

    def test_b05_missing_mandatory_and_optional_targets(self) -> None:
        rd = _load_readiness()
        res_m = rd.evaluate_dag({"P01": _node("P01", deps=["P99"])})
        self.assertFalse(res_m["valid"])
        self.assertIn("MISSING_DEPENDENCY", _codes(res_m["findings"], severity="ERROR"))

        res_o = rd.evaluate_dag({"P01": _node("P01", opts=["P99"])})
        self.assertFalse(res_o["valid"])
        self.assertIn("MISSING_OPTIONAL_DEPENDENCY", _codes(res_o["findings"], severity="ERROR"))

    def test_b06_invalid_phase_id_keys(self) -> None:
        rd = _load_readiness()
        for bad_id in ("", "   ", "P8", "phase_1", 123):
            with self.subTest(bad_id=bad_id):
                res = rd.evaluate_dag({bad_id: _node(str(bad_id))})  # type: ignore[dict-item]
                self.assertFalse(res["valid"])
                self.assertIn("INVALID_PHASE_ID", _codes(res["findings"], severity="ERROR"))

    def test_b07_malformed_dependency_element_values_no_typeerror(self) -> None:
        rd = _load_readiness()
        bad_vals: list[tuple[str, Any]] = [
            ("empty_str", [""]),
            ("whitespace", ["   "]),
            ("none", [None]),
            ("bool", [True]),
            ("int", [42]),
            ("list", [[]]),
            ("dict", [{}]),
            ("mixed", ["P00", []]),
        ]
        for field in ("deps", "opts"):
            for label, val in bad_vals:
                with self.subTest(field=field, case=label):
                    kw = {field: val}
                    g = {"P00": _node("P00"), "P01": _node("P01", **kw)}
                    res = rd.evaluate_dag(g)
                    self.assertFalse(res["valid"])
                    self.assertIn("INVALID_DEPENDENCY_VALUE", _codes(res["findings"], severity="ERROR"))

    def test_b08_malformed_dependency_container_types(self) -> None:
        rd = _load_readiness()
        for field in ("deps", "opts"):
            for label, bad_container in (("str", "P00"), ("dict", {}), ("int", 7)):
                with self.subTest(field=field, container=label):
                    kw = {field: bad_container}
                    g = {"P00": _node("P00"), "P01": _node("P01", **kw)}
                    res = rd.evaluate_dag(g)
                    self.assertFalse(res["valid"])
                    self.assertIn("INVALID_DEPENDENCY_CONTAINER", _codes(res["findings"], severity="ERROR"))

    def test_b09_duplicate_schema_invalid_and_ambiguous_phase_records_via_index(self) -> None:
        rd = _load_readiness()
        from controller import cross_refs as cr

        with tempfile.TemporaryDirectory() as td:
            repo = Path(td)
            _write_json(
                repo / ".brain/evidence/EV-9000.json",
                _mk_schema_evidence("EV-9000", associated_refs=["P00"]),
            )
            _write_json(
                repo / ".brain/phases/P00-A.json",
                _mk_schema_phase("P00", status="completed", evidence_ids=["EV-9000"]),
            )
            _write_json(repo / ".brain/phases/P00-B.json", _mk_schema_phase("P00", status="planned"))
            _write_json(repo / ".brain/phases/P01.json", _mk_schema_phase("P01", deps=["P00"]))
            idx = cr.build_record_index(repo)
            res = rd.evaluate_dag(idx)
            self.assertFalse(res["valid"])
            errs = _codes(res["findings"], severity="ERROR")
            self.assertIn("DUPLICATE_PHASE_ID", errs)


# ---------------------------------------------------------------------------
# Group C — Cycles & Cycle-Member vs Unresolved-Node Distinction
# ---------------------------------------------------------------------------


class TestCyclesC(unittest.TestCase):
    """Distinguish proven cycle members from downstream unresolved Kahn nodes."""

    def test_c01_two_node_mandatory_cycle(self) -> None:
        rd = _load_readiness()
        g = {"P01": _node("P01", deps=["P02"]), "P02": _node("P02", deps=["P01"])}
        res = rd.evaluate_dag(g)
        self.assertFalse(res["valid"])
        self.assertIn("CIRCULAR_DEPENDENCY", _codes(res["findings"], severity="ERROR"))
        self.assertEqual(res["mandatory_cycle_members"], ["P01", "P02"])

    def test_c02_three_node_cycle_with_downstream_and_upstream(self) -> None:
        rd = _load_readiness()
        # Upstream P09 -> cycle (P10 -> P11 -> P12 -> P10) -> downstream P13 -> P14
        g = {
            "P09": _node("P09"),
            "P10": _node("P10", deps=["P09", "P12"]),
            "P11": _node("P11", deps=["P10"]),
            "P12": _node("P12", deps=["P11"]),
            "P13": _node("P13", deps=["P12"]),
            "P14": _node("P14", deps=["P13"]),
        }
        res = rd.evaluate_dag(g)
        self.assertFalse(res["valid"])
        self.assertIn("CIRCULAR_DEPENDENCY", _codes(res["findings"], severity="ERROR"))
        self.assertEqual(res["mandatory_cycle_members"], ["P10", "P11", "P12"])
        self.assertEqual(res["unresolved_nodes"], ["P10", "P11", "P12", "P13", "P14"])
        self.assertNotIn("P13", res["mandatory_cycle_members"])
        self.assertNotIn("P14", res["mandatory_cycle_members"])
        self.assertNotIn("P09", res["mandatory_cycle_members"])

    def test_c03_longer_mandatory_cycle(self) -> None:
        rd = _load_readiness()
        ids = [f"P{i:02d}" for i in range(10, 16)]
        g = {ids[i]: _node(ids[i], deps=[ids[(i - 1) % len(ids)]]) for i in range(len(ids))}
        res = rd.evaluate_dag(g)
        self.assertFalse(res["valid"])
        self.assertEqual(res["mandatory_cycle_members"], ids)

    def test_c04_optional_only_cycle(self) -> None:
        rd = _load_readiness()
        g = {"P01": _node("P01", opts=["P02"]), "P02": _node("P02", opts=["P01"])}
        res = rd.evaluate_dag(g)
        self.assertFalse(res["valid"])
        errs = _codes(res["findings"], severity="ERROR")
        self.assertNotIn("CIRCULAR_DEPENDENCY", errs)
        self.assertIn("OPTIONAL_CIRCULAR_DEPENDENCY", errs)
        self.assertEqual(res["combined_cycle_members"], ["P01", "P02"])

    def test_c05_mixed_mandatory_optional_cycle(self) -> None:
        rd = _load_readiness()
        g = {"P01": _node("P01", deps=["P02"]), "P02": _node("P02", opts=["P01"])}
        res = rd.evaluate_dag(g)
        self.assertFalse(res["valid"])
        errs = _codes(res["findings"], severity="ERROR")
        self.assertNotIn("CIRCULAR_DEPENDENCY", errs)
        self.assertIn("OPTIONAL_CIRCULAR_DEPENDENCY", errs)
        self.assertEqual(res["combined_cycle_members"], ["P01", "P02"])

    def test_c06_multiple_independent_cycles_and_disconnected_cycle(self) -> None:
        rd = _load_readiness()
        g = {
            "P00": _node("P00"),
            "P01": _node("P01", deps=["P02"]),
            "P02": _node("P02", deps=["P01"]),
            "P20": _node("P20", deps=["P21"]),
            "P21": _node("P21", deps=["P20"]),
        }
        res = rd.evaluate_dag(g)
        self.assertFalse(res["valid"])
        self.assertEqual(res["mandatory_cycle_members"], ["P01", "P02", "P20", "P21"])
        self.assertNotIn("P00", res["mandatory_cycle_members"])

    def test_c07_valid_diamond_has_no_cycle(self) -> None:
        rd = _load_readiness()
        g = {
            "P00": _node("P00"),
            "P01": _node("P01", deps=["P00"]),
            "P02": _node("P02", deps=["P00"]),
            "P03": _node("P03", deps=["P01", "P02"]),
        }
        res = rd.evaluate_dag(g)
        self.assertTrue(res["valid"])
        self.assertEqual(res["mandatory_cycle_members"], [])
        self.assertEqual(res["combined_cycle_members"], [])
        self.assertEqual(res["unresolved_nodes"], [])

    def test_c08_deep_synthetic_chain_no_recursion_error(self) -> None:
        rd = _load_readiness()
        n = 150
        g: dict[str, dict[str, Any]] = {"P000": _node("P000")}
        for i in range(1, n):
            g[f"P{i:03d}"] = _node(f"P{i:03d}", deps=[f"P{i - 1:03d}"])
        res = rd.evaluate_dag(g)
        self.assertTrue(res["valid"])
        self.assertEqual(len(res["topo_order"]), n)
        self.assertEqual(len(res["longest_mandatory_chain"]), n)


# ---------------------------------------------------------------------------
# Group D — Direct Mandatory & Optional Dependency Readiness
# ---------------------------------------------------------------------------


class TestDirectReadinessD(unittest.TestCase):
    """Only `completed` direct mandatory dependencies satisfy verified readiness."""

    def test_d01_no_mandatory_deps_ready(self) -> None:
        rd = _load_readiness()
        res = rd.evaluate_phase_readiness("P10", {"P10": _node("P10", status="planned")})
        self.assertTrue(res["dependencies_satisfied"])
        self.assertTrue(res["eligible_to_start"])
        self.assertTrue(res["advisory_only"])
        self.assertFalse(res["authorized"])

    def test_d02_all_phase_schema_statuses_as_direct_mandatory_dep(self) -> None:
        rd = _load_readiness()
        statuses = (
            "planned",
            "active",
            "blocked",
            "in_review",
            "historically_reported_completed",
            "completed",
            "deferred",
        )
        for dep_status in statuses:
            with self.subTest(dep_status=dep_status):
                g = {
                    "P01": _node("P01", status=dep_status),
                    "P02": _node("P02", deps=["P01"], status="planned"),
                }
                res = rd.evaluate_phase_readiness("P02", g)
                if dep_status == "completed":
                    self.assertTrue(res["dependencies_satisfied"])
                    self.assertTrue(res["eligible_to_start"])
                    self.assertEqual(res["direct_blockers"], [])
                else:
                    self.assertFalse(res["dependencies_satisfied"])
                    self.assertFalse(res["eligible_to_start"])
                    self.assertIn("P01", res["direct_blockers"])

    def test_d03_mixed_completed_and_active_deps_blocked(self) -> None:
        rd = _load_readiness()
        g = {
            "P01": _node("P01", status="completed"),
            "P02": _node("P02", status="active"),
            "P03": _node("P03", deps=["P01", "P02"], status="planned"),
        }
        res = rd.evaluate_phase_readiness("P03", g)
        self.assertFalse(res["dependencies_satisfied"])
        self.assertEqual(res["direct_blockers"], ["P02"])

    def test_d04_missing_mandatory_dep_not_ready(self) -> None:
        rd = _load_readiness()
        res = rd.evaluate_phase_readiness("P02", {"P02": _node("P02", deps=["P99"], status="planned")})
        self.assertFalse(res["dag_valid"])
        self.assertFalse(res["dependencies_satisfied"])
        self.assertFalse(res["eligible_to_start"])

    def test_d05_optional_incomplete_deferred_historical_do_not_block(self) -> None:
        rd = _load_readiness()
        for opt_status in ("planned", "active", "deferred", "historically_reported_completed"):
            with self.subTest(opt_status=opt_status):
                g = {
                    "P01": _node("P01", status="completed"),
                    "P02": _node("P02", status=opt_status),
                    "P03": _node("P03", deps=["P01"], opts=["P02"], status="planned"),
                }
                res = rd.evaluate_phase_readiness("P03", g)
                self.assertTrue(res["dependencies_satisfied"])
                self.assertTrue(res["eligible_to_start"])
                self.assertEqual(res["direct_blockers"], [])


# ---------------------------------------------------------------------------
# Group E — Historical Semantics (Approved OD-1 Option A: Strict)
# ---------------------------------------------------------------------------


class TestHistoricalSemanticsE(unittest.TestCase):
    """E01-E17: Strict separation of direct vs transitive historical P00-P05."""

    def test_e01_to_e05_p06_p07_recognized_and_planned_p08_ready_with_warnings(self) -> None:
        rd = _load_readiness()
        g = _synthetic_historical_chain(p08_status="planned")
        r6 = rd.evaluate_phase_readiness("P06", g)
        r7 = rd.evaluate_phase_readiness("P07", g)
        r8 = rd.evaluate_phase_readiness("P08", g)
        self.assertEqual(r6["status"], "completed")
        self.assertEqual(r7["status"], "completed")
        self.assertTrue(r8["dependencies_satisfied"])
        self.assertTrue(r8["eligible_to_start"])
        self.assertTrue(r8["historical_warning"])
        self.assertEqual(r8["ancestry_verification"], "historical_unverified")
        self.assertNotEqual(r8["ancestry_verification"], "fully_verified")
        self.assertEqual(r8["transitive_historical_ancestors"], ["P00", "P01", "P02", "P03", "P04", "P05"])
        self.assertEqual(r8["blocked_by_historical_direct"], [])
        self.assertFalse(r8["authorized"])
        self.assertIn("HISTORICAL_UNVERIFIED_ANCESTOR", _codes(r8["findings"], severity="WARNING"))

    def test_e06_to_e08_direct_historical_blocks_p10_p12_p17(self) -> None:
        rd = _load_readiness()
        g = _synthetic_historical_chain(p08_status="planned")
        r10 = rd.evaluate_phase_readiness("P10", g)
        r12 = rd.evaluate_phase_readiness("P12", g)
        r17 = rd.evaluate_phase_readiness("P17", g)
        self.assertFalse(r10["eligible_to_start"])
        self.assertEqual(r10["blocked_by_historical_direct"], ["P03", "P04"])
        self.assertEqual(r10["direct_blockers"], ["P03", "P04"])
        self.assertFalse(r12["eligible_to_start"])
        self.assertEqual(r12["blocked_by_historical_direct"], ["P02"])
        self.assertEqual(r12["direct_blockers"], ["P02"])
        self.assertFalse(r17["eligible_to_start"])
        self.assertEqual(r17["direct_mandatory"], ["P03", "P12", "P16"])
        self.assertEqual(r17["blocked_by_historical_direct"], ["P03"])
        self.assertEqual(r17["direct_blockers"], ["P03", "P12", "P16"])
        self.assertEqual(len(r17["direct_blockers"]), len(set(r17["direct_blockers"])))
        self.assertEqual(r17["direct_blockers"], sorted(r17["direct_blockers"]))
        self.assertFalse(r17["authorized"])

    def test_e09_and_e13_historical_ancestors_deduplicated_and_deterministic(self) -> None:
        rd = _load_readiness()
        g = _synthetic_historical_chain(p08_status="planned")
        r1 = rd.evaluate_phase_readiness("P08", g)
        r2 = rd.evaluate_phase_readiness("P08", dict(reversed(list(g.items()))))
        self.assertEqual(r1["transitive_historical_ancestors"], r2["transitive_historical_ancestors"])
        self.assertEqual(
            len(r1["transitive_historical_ancestors"]),
            len(set(r1["transitive_historical_ancestors"])),
        )
        self.assertEqual(r1["findings"], r2["findings"])

    def test_e10_optional_only_historical_ancestor_does_not_block(self) -> None:
        rd = _load_readiness()
        g = {
            "P00": _node("P00", status="historically_reported_completed"),
            "P01": _node("P01", status="completed"),
            "P02": _node("P02", deps=["P01"], opts=["P00"], status="planned"),
        }
        res = rd.evaluate_phase_readiness("P02", g)
        self.assertTrue(res["dependencies_satisfied"])
        self.assertTrue(res["eligible_to_start"])
        self.assertEqual(res["blocked_by_historical_direct"], [])
        self.assertEqual(res["transitive_historical_ancestors"], [])

    def test_e11_and_e12_no_implicit_waiver_and_evidence_verified_false_visible(self) -> None:
        rd = _load_readiness()
        g = _synthetic_historical_chain(p08_status="planned")
        nxt = rd.list_next_phases(g)
        eligible_ids = [item["phase_id"] for item in nxt["eligible"]]
        self.assertEqual(eligible_ids, ["P08", "P16"])
        self.assertNotIn("P10", eligible_ids)
        self.assertNotIn("P12", eligible_ids)
        self.assertNotIn("P17", eligible_ids)
        self.assertTrue(nxt["historical_warning"])
        self.assertIn("evidence_verified", json.dumps(nxt["findings"]).lower())

    def test_e14_p17_p12_completed_p16_incomplete(self) -> None:
        rd = _load_readiness()
        g = _synthetic_historical_chain(p12_status="completed", p16_status="planned")
        r17 = rd.evaluate_phase_readiness("P17", g)
        self.assertFalse(r17["dependencies_satisfied"])
        self.assertFalse(r17["eligible_to_start"])
        self.assertEqual(r17["direct_blockers"], ["P03", "P16"])
        self.assertEqual(r17["blocked_by_historical_direct"], ["P03"])
        self.assertFalse(r17["authorized"])

    def test_e15_p17_p16_completed_p12_incomplete(self) -> None:
        rd = _load_readiness()
        g = _synthetic_historical_chain(p12_status="planned", p16_status="completed")
        r17 = rd.evaluate_phase_readiness("P17", g)
        self.assertFalse(r17["dependencies_satisfied"])
        self.assertFalse(r17["eligible_to_start"])
        self.assertEqual(r17["direct_blockers"], ["P03", "P12"])
        self.assertEqual(r17["blocked_by_historical_direct"], ["P03"])
        self.assertFalse(r17["authorized"])

    def test_e16_p17_both_p12_p16_completed_p03_historical(self) -> None:
        rd = _load_readiness()
        g = _synthetic_historical_chain(p12_status="completed", p16_status="completed")
        r17 = rd.evaluate_phase_readiness("P17", g)
        self.assertFalse(r17["dependencies_satisfied"])
        self.assertFalse(r17["eligible_to_start"])
        self.assertEqual(r17["direct_blockers"], ["P03"])
        self.assertEqual(r17["blocked_by_historical_direct"], ["P03"])
        self.assertFalse(r17["authorized"])

    def test_e17_p17_all_direct_prerequisites_verified_completed(self) -> None:
        rd = _load_readiness()
        g = _synthetic_historical_chain(
            p03_status="completed",
            p12_status="completed",
            p16_status="completed",
        )
        r17 = rd.evaluate_phase_readiness("P17", g)
        self.assertTrue(r17["dependencies_satisfied"])
        self.assertTrue(r17["eligible_to_start"])
        self.assertEqual(r17["direct_blockers"], [])
        self.assertEqual(r17["blocked_by_historical_direct"], [])
        self.assertTrue(r17["historical_warning"])
        self.assertEqual(r17["ancestry_verification"], "historical_unverified")
        self.assertEqual(r17["transitive_historical_ancestors"], ["P00", "P01", "P02"])
        self.assertFalse(r17["authorized"])


# ---------------------------------------------------------------------------
# Group F — Status vs Eligibility vs Authorization
# ---------------------------------------------------------------------------


class TestStatusAndEligibilityF(unittest.TestCase):
    """Only `planned` + satisfied deps are eligible; never grants authorization."""

    def test_f01_non_planned_statuses_never_eligible(self) -> None:
        rd = _load_readiness()
        non_eligible = (
            "active",
            "completed",
            "blocked",
            "in_review",
            "historically_reported_completed",
            "deferred",
            "unknown_status",
            None,
        )
        for st in non_eligible:
            with self.subTest(status=st):
                g = {
                    "P01": _node("P01", status="completed"),
                    "P02": _node("P02", deps=["P01"], status=st),
                }
                res = rd.evaluate_phase_readiness("P02", g)
                self.assertFalse(res["eligible_to_start"])
                self.assertFalse(res["authorized"])
                if st in ("unknown_status", None):
                    errs = _codes(res["findings"], severity="ERROR")
                    self.assertTrue(
                        "INVALID_PHASE_STATUS" in errs or "MISSING_PHASE_STATUS" in errs,
                        f"Expected status error for {st!r}, got {errs}",
                    )

    def test_f02_synthetic_active_p08_not_eligible_with_warnings(self) -> None:
        rd = _load_readiness()
        g = _synthetic_historical_chain(p08_status="active")
        r8 = rd.evaluate_phase_readiness("P08", g)
        nxt = rd.list_next_phases(g)
        self.assertEqual(r8["status"], "active")
        self.assertTrue(r8["dependencies_satisfied"])
        self.assertTrue(r8["historical_warning"])
        self.assertFalse(r8["eligible_to_start"])
        self.assertFalse(r8["authorized"])
        self.assertNotIn("P08", [item["phase_id"] for item in nxt["eligible"]])

    def test_f03_synthetic_completed_p08_recognized_not_re_eligible(self) -> None:
        rd = _load_readiness()
        g = _synthetic_historical_chain(p08_status="completed")
        r8 = rd.evaluate_phase_readiness("P08", g)
        nxt = rd.list_next_phases(g)
        self.assertEqual(r8["status"], "completed")
        self.assertTrue(r8["historical_warning"])
        self.assertEqual(r8["ancestry_verification"], "historical_unverified")
        self.assertFalse(r8["eligible_to_start"])
        self.assertFalse(r8["authorized"])
        self.assertNotIn("P08", [item["phase_id"] for item in nxt["eligible"]])

    def test_f04_live_p08_operational_integration_status_agnostic(self) -> None:
        rd = _load_readiness()
        from controller import cross_refs as cr

        phases_dir = REPO_ROOT / ".brain" / "phases"
        raw_phases: dict[str, dict[str, Any]] = {}
        for pfile in sorted(phases_dir.glob("P*.json")):
            data = json.loads(pfile.read_text(encoding="utf-8"))
            if isinstance(data, dict) and isinstance(data.get("id"), str):
                raw_phases[data["id"]] = data
        self.assertIn("P08", raw_phases)
        live_p08 = raw_phases["P08"]
        live_status = live_p08.get("status")
        live_deps = sorted(live_p08.get("dependencies", []))

        # Independent BFS over live mandatory ancestry (does not call readiness.py)
        seen: set[str] = set()
        q: deque[str] = deque(live_deps)
        while q:
            cur = q.popleft()
            if cur in seen or cur not in raw_phases:
                continue
            seen.add(cur)
            for dep in raw_phases[cur].get("dependencies", []):
                if isinstance(dep, str) and dep not in seen:
                    q.append(dep)
        expected_hist = sorted(
            pid for pid in seen if raw_phases[pid].get("status") == "historically_reported_completed"
        )

        idx = cr.build_record_index(REPO_ROOT)
        r8 = rd.evaluate_phase_readiness("P08", idx)
        self.assertEqual(r8["phase_id"], "P08")
        self.assertEqual(r8["status"], live_status)
        self.assertEqual(sorted(r8["direct_mandatory"]), live_deps)
        self.assertEqual(r8["historical_warning"], bool(expected_hist))
        self.assertEqual(r8["transitive_historical_ancestors"], expected_hist)
        self.assertFalse(r8["authorized"])
        if live_status != "planned":
            self.assertFalse(r8["eligible_to_start"])
            nxt = rd.list_next_phases(idx)
            self.assertNotIn("P08", [item["phase_id"] for item in nxt["eligible"]])


# ---------------------------------------------------------------------------
# Group G — `next` Command Semantics
# ---------------------------------------------------------------------------


class TestNextCommandSemanticsG(unittest.TestCase):
    """Deterministic tier/ID ordering, filtering, deferred separation, advisory_only."""

    def test_g01_tier_priority_and_phase_id_tie_break(self) -> None:
        rd = _load_readiness()
        g = {
            "P30": _node("P30", tier="FUT"),
            "P20": _node("P20", tier="OPT"),
            "P15": _node("P15", tier="REL"),
            "P10": _node("P10", tier="CORE"),
            "P05": _node("P05", tier="CORE"),
            "P12": _node("P12", tier="REL"),
        }
        nxt = rd.list_next_phases(g)
        self.assertEqual(
            [item["phase_id"] for item in nxt["eligible"]],
            ["P05", "P10", "P12", "P15", "P20", "P30"],
        )
        self.assertTrue(nxt["advisory_only"])
        self.assertFalse(nxt["authorized"])

    def test_g02_tier_filter_and_unknown_tier_rejected(self) -> None:
        rd = _load_readiness()
        g = {
            "P01": _node("P01", tier="CORE"),
            "P02": _node("P02", tier="OPT"),
            "P03": _node("P03", tier="REL"),
        }
        self.assertEqual([x["phase_id"] for x in rd.list_next_phases(g, tier="OPT")["eligible"]], ["P02"])
        with self.assertRaises(ValueError):
            rd.list_next_phases(g, tier="INVALID_TIER")

    def test_g03_deferred_hidden_by_default_and_separated_when_included(self) -> None:
        rd = _load_readiness()
        g = {
            "P01": _node("P01", status="completed"),
            "P02": _node("P02", deps=["P01"], status="deferred", tier="CORE"),
            "P03": _node("P03", deps=["P01"], status="planned", tier="REL"),
        }
        default_res = rd.list_next_phases(g)
        self.assertEqual([x["phase_id"] for x in default_res["eligible"]], ["P03"])
        self.assertEqual(default_res["deferred_advisory"], [])

        inc_res = rd.list_next_phases(g, include_deferred=True)
        self.assertEqual([x["phase_id"] for x in inc_res["eligible"]], ["P03"])
        self.assertEqual([x["phase_id"] for x in inc_res["deferred_advisory"]], ["P02"])
        self.assertNotIn("P02", [x["phase_id"] for x in inc_res["eligible"]])

    def test_g04_empty_eligible_and_no_duplicates_and_order_independence(self) -> None:
        rd = _load_readiness()
        items = [
            ("P01", _node("P01", status="completed")),
            ("P02", _node("P02", deps=["P01"], status="active")),
        ]
        r1 = rd.list_next_phases(dict(items))
        r2 = rd.list_next_phases(dict(reversed(items)))
        self.assertEqual(r1["eligible"], [])
        self.assertEqual(r1, r2)


# ---------------------------------------------------------------------------
# Group H — Ancestors & Critical Paths
# ---------------------------------------------------------------------------


class TestAncestorsAndCriticalPathsH(unittest.TestCase):
    """Transitive ancestors, diamond dedup, optional exclusion, longest chain."""

    def test_h01_diamond_ancestors_and_optional_exclusion(self) -> None:
        rd = _load_readiness()
        g = {
            "P00": _node("P00"),
            "P01": _node("P01", deps=["P00"]),
            "P02": _node("P02", deps=["P00"]),
            "P09": _node("P09"),
            "P03": _node("P03", deps=["P01", "P02"], opts=["P09"]),
        }
        res = rd.evaluate_dag(g)
        self.assertEqual(res["mandatory_ancestors_map"]["P03"], ["P00", "P01", "P02"])
        self.assertNotIn("P09", res["mandatory_ancestors_map"]["P03"])

    def test_h02_longest_chain_matches_validate_governance_tie_break(self) -> None:
        rd = _load_readiness()
        g = {
            "P01": _node("P01"),
            "P02": _node("P02", deps=["P01"]),
            "P03": _node("P03"),
            "P04": _node("P04", deps=["P03"]),
        }
        res = rd.evaluate_dag(g)
        # Reuses validate_governance.longest_chain: max(topo_order, key=(dist, node))
        self.assertEqual(res["longest_mandatory_chain"], ["P03", "P04"])

    def test_h03_cyclic_graph_critical_path_safe(self) -> None:
        rd = _load_readiness()
        g = {"P01": _node("P01", deps=["P02"]), "P02": _node("P02", deps=["P01"])}
        res = rd.evaluate_dag(g)
        self.assertFalse(res["valid"])
        self.assertEqual(res["longest_mandatory_chain"], [])


# ---------------------------------------------------------------------------
# Group I — Operational RecordIndex Integration & Schema-Version Guards
# ---------------------------------------------------------------------------


class TestOperationalIntegrationI(unittest.TestCase):
    """Positive fixtures pass schema + xref; negative fixtures fail closed."""

    def test_i01_valid_operational_phases_via_record_index(self) -> None:
        rd = _load_readiness()
        from controller import cross_refs as cr

        with tempfile.TemporaryDirectory() as td:
            repo = Path(td)
            _write_operational_completed_phase(repo, "P00", ev_id="EV-9001")
            _write_json(repo / ".brain/phases/P01.json", _mk_schema_phase("P01", deps=["P00"], status="planned"))
            idx = cr.build_record_index(repo)
            self.assertTrue(idx.schema_set_complete)
            self.assertEqual(idx.load_errors, [])
            self.assertEqual(cr.validate_cross_references(idx), [])
            res = rd.evaluate_phase_readiness("P01", idx)
            self.assertTrue(res["dag_valid"])
            self.assertTrue(res["record_valid"])
            self.assertTrue(res["dependencies_satisfied"])
            self.assertTrue(res["eligible_to_start"])
            self.assertFalse(res["authorized"])

    def test_i02_schema_invalid_completed_dep_cannot_satisfy_readiness(self) -> None:
        rd = _load_readiness()
        from controller import cross_refs as cr

        with tempfile.TemporaryDirectory() as td:
            repo = Path(td)
            _write_json(
                repo / ".brain/evidence/EV-9001.json",
                _mk_schema_evidence("EV-9001", associated_refs=["P00"]),
            )
            bad = _mk_schema_phase("P00", status="completed", evidence_ids=["EV-9001"])
            bad.pop("completed_at", None)  # isolated schema violation on completed phase
            _write_json(repo / ".brain/phases/P00.json", bad)
            _write_json(repo / ".brain/phases/P01.json", _mk_schema_phase("P01", deps=["P00"], status="planned"))
            idx = cr.build_record_index(repo)
            res = rd.evaluate_phase_readiness("P01", idx)
            self.assertFalse(res["eligible_to_start"])
            self.assertFalse(res["authorized"])
            self.assertIn("SCHEMA_INVALID_PHASE", _codes(res["findings"], severity="ERROR"))

    def test_i03_unchecked_record_index_fails_closed(self) -> None:
        rd = _load_readiness()
        from controller import cross_refs as cr

        with tempfile.TemporaryDirectory() as td:
            repo = Path(td)
            _write_operational_completed_phase(repo, "P00", ev_id="EV-9001")
            _write_json(repo / ".brain/phases/P01.json", _mk_schema_phase("P01", deps=["P00"], status="planned"))
            idx = cr.build_record_index(repo, check_schema=False)
            res = rd.evaluate_phase_readiness("P01", idx)
            self.assertFalse(res["eligible_to_start"])
            self.assertFalse(res["authorized"])
            errs = _codes(res["findings"], severity="ERROR")
            self.assertTrue("SCHEMA_ELIGIBILITY_UNVERIFIED" in errs or "INCOMPLETE_SCHEMA_SET" in errs)

    def test_i04_templates_excluded_from_phase_indexing(self) -> None:
        rd = _load_readiness()
        from controller import cross_refs as cr

        with tempfile.TemporaryDirectory() as td:
            repo = Path(td)
            _write_json(repo / ".brain/templates/phase.template.json", _mk_schema_phase("P99", status="completed"))
            _write_json(repo / ".brain/phases/P01.json", _mk_schema_phase("P01", deps=["P99"], status="planned"))
            idx = cr.build_record_index(repo)
            res = rd.evaluate_phase_readiness("P01", idx)
            self.assertFalse(res["eligible_to_start"])
            self.assertIn("MISSING_DEPENDENCY", _codes(res["findings"], severity="ERROR"))

    def test_i05_missing_referenced_evidence_blocks_trusted_readiness(self) -> None:
        rd = _load_readiness()
        from controller import cross_refs as cr

        with tempfile.TemporaryDirectory() as td:
            repo = Path(td)
            _write_operational_completed_phase(repo, "P00", ev_id="EV-9005", write_evidence=False)
            _write_json(repo / ".brain/phases/P01.json", _mk_schema_phase("P01", deps=["P00"], status="planned"))
            idx = cr.build_record_index(repo)
            xref_errs = _codes(cr.validate_cross_references(idx), severity="ERROR")
            self.assertIn("MISSING_EVIDENCE_REF", xref_errs)
            res = rd.evaluate_phase_readiness("P01", idx)
            self.assertFalse(res["dependencies_satisfied"])
            self.assertFalse(res["eligible_to_start"])
            self.assertFalse(res["authorized"])

    def test_i06_unrelated_evidence_blocks_trusted_readiness(self) -> None:
        rd = _load_readiness()
        from controller import cross_refs as cr

        with tempfile.TemporaryDirectory() as td:
            repo = Path(td)
            _write_json(repo / ".brain/phases/P59.json", _mk_schema_phase("P59", status="planned"))
            _write_operational_completed_phase(repo, "P00", ev_id="EV-9006", ev_refs=["P59"])
            _write_json(repo / ".brain/phases/P01.json", _mk_schema_phase("P01", deps=["P00"], status="planned"))
            idx = cr.build_record_index(repo)
            xref_errs = _codes(cr.validate_cross_references(idx), severity="ERROR")
            self.assertIn("UNRELATED_EVIDENCE_REF", xref_errs)
            self.assertNotIn("MISSING_ASSOCIATED_REF", xref_errs)
            res = rd.evaluate_phase_readiness("P01", idx)
            self.assertFalse(res["dependencies_satisfied"])
            self.assertFalse(res["eligible_to_start"])
            self.assertFalse(res["authorized"])

    def test_i07_schema_invalid_evidence_blocks_trusted_readiness(self) -> None:
        rd = _load_readiness()
        from controller import cross_refs as cr

        with tempfile.TemporaryDirectory() as td:
            repo = Path(td)
            _write_operational_completed_phase(
                repo,
                "P00",
                ev_id="EV-9007",
                ev_status="verified",
                ev_verified_by=None,  # violates evidence.schema.json verified if/then rule
            )
            _write_json(repo / ".brain/phases/P01.json", _mk_schema_phase("P01", deps=["P00"], status="planned"))
            idx = cr.build_record_index(repo)
            xref_errs = _codes(cr.validate_cross_references(idx), severity="ERROR")
            self.assertIn("SCHEMA_INVALID_TARGET", xref_errs)
            res = rd.evaluate_phase_readiness("P01", idx)
            self.assertFalse(res["dependencies_satisfied"])
            self.assertFalse(res["eligible_to_start"])
            self.assertFalse(res["authorized"])

    def test_i08_ambiguous_evidence_id_blocks_trusted_readiness(self) -> None:
        rd = _load_readiness()
        from controller import cross_refs as cr

        with tempfile.TemporaryDirectory() as td:
            repo = Path(td)
            _write_json(
                repo / ".brain/evidence/EV-9008-A.json",
                _mk_schema_evidence("EV-9008", associated_refs=["P00"]),
            )
            _write_json(
                repo / ".brain/evidence/EV-9008-B.json",
                _mk_schema_evidence("EV-9008", associated_refs=["P00"]),
            )
            _write_operational_completed_phase(
                repo,
                "P00",
                ev_id="EV-9008",
                write_evidence=False,
            )
            _write_json(repo / ".brain/phases/P01.json", _mk_schema_phase("P01", deps=["P00"], status="planned"))
            idx = cr.build_record_index(repo)
            xref_errs = _codes(cr.validate_cross_references(idx), severity="ERROR")
            self.assertIn("AMBIGUOUS_REFERENCE", xref_errs)
            res = rd.evaluate_phase_readiness("P01", idx)
            self.assertFalse(res["dependencies_satisfied"])
            self.assertFalse(res["eligible_to_start"])
            self.assertFalse(res["authorized"])

    def test_i09_unverified_evidence_blocks_trusted_readiness(self) -> None:
        rd = _load_readiness()
        from controller import cross_refs as cr

        with tempfile.TemporaryDirectory() as td:
            repo = Path(td)
            _write_operational_completed_phase(
                repo,
                "P00",
                ev_id="EV-9009",
                ev_status="recorded",
            )
            _write_json(repo / ".brain/phases/P01.json", _mk_schema_phase("P01", deps=["P00"], status="planned"))
            idx = cr.build_record_index(repo)
            xref_errs = _codes(cr.validate_cross_references(idx), severity="ERROR")
            self.assertIn("UNVERIFIED_COMPLETION_EVIDENCE", xref_errs)
            res = rd.evaluate_phase_readiness("P01", idx)
            self.assertFalse(res["dependencies_satisfied"])
            self.assertFalse(res["eligible_to_start"])
            self.assertFalse(res["authorized"])

    def test_i10_invalid_review_reference_blocks_trusted_readiness(self) -> None:
        rd = _load_readiness()
        from controller import cross_refs as cr

        cases = (
            ("non_passing", "changes_requested", True, "verified", "NON_PASSING_REVIEW_REF"),
            ("non_independent", "pass", False, "verified", "NON_INDEPENDENT_REVIEW_REF"),
            ("unverified_review_ev", "pass", True, "recorded", "UNVERIFIED_REVIEW_EVIDENCE_REF"),
        )
        for label, verdict, is_indep, ev_status, expected_code in cases:
            with self.subTest(case=label):
                with tempfile.TemporaryDirectory() as td:
                    repo = Path(td)
                    _write_operational_completed_phase(
                        repo,
                        "P00",
                        ev_id="EV-9010",
                        ev_status=ev_status,
                        review_id="REV-9010",
                        review_verdict=verdict,
                        review_independent=is_indep,
                        independent_review_required=True,
                    )
                    _write_json(
                        repo / ".brain/phases/P01.json",
                        _mk_schema_phase("P01", deps=["P00"], status="planned"),
                    )
                    idx = cr.build_record_index(repo)
                    xref_errs = _codes(cr.validate_cross_references(idx), severity="ERROR")
                    self.assertIn(expected_code, xref_errs)
                    res = rd.evaluate_phase_readiness("P01", idx)
                    self.assertFalse(res["dependencies_satisfied"])
                    self.assertFalse(res["eligible_to_start"])
                    self.assertFalse(res["authorized"])

    def test_i11_unsupported_missing_and_malformed_schema_version_on_dep(self) -> None:
        rd = _load_readiness()
        from controller import cross_refs as cr

        bad_versions: list[tuple[str, Any, bool]] = [
            ("unsupported_semver", "9.9.9", True),
            ("missing", None, False),
            ("empty_str", "", True),
            ("int_val", 110, True),
            ("list_val", ["1.1.0"], True),
        ]
        for label, val, include_key in bad_versions:
            with self.subTest(case=label):
                with tempfile.TemporaryDirectory() as td:
                    repo = Path(td)
                    _write_json(
                        repo / ".brain/evidence/EV-9011.json",
                        _mk_schema_evidence("EV-9011", associated_refs=["P00"]),
                    )
                    dep_phase = _mk_schema_phase("P00", status="completed", evidence_ids=["EV-9011"])
                    if include_key:
                        dep_phase["schema_version"] = val
                    else:
                        dep_phase.pop("schema_version", None)
                    _write_json(repo / ".brain/phases/P00.json", dep_phase)
                    _write_json(
                        repo / ".brain/phases/P01.json",
                        _mk_schema_phase("P01", deps=["P00"], status="planned"),
                    )
                    idx = cr.build_record_index(repo)
                    self.assertFalse(idx.operational_validity.get(".brain/phases/P00.json", True))
                    res = rd.evaluate_phase_readiness("P01", idx)
                    self.assertFalse(res["dependencies_satisfied"])
                    self.assertFalse(res["eligible_to_start"])
                    self.assertFalse(res["authorized"])
                    self.assertIn("SCHEMA_INVALID_PHASE", _codes(res["findings"], severity="ERROR"))

    def test_i12_unsupported_schema_version_on_target_phase(self) -> None:
        rd = _load_readiness()
        from controller import cross_refs as cr

        with tempfile.TemporaryDirectory() as td:
            repo = Path(td)
            _write_operational_completed_phase(repo, "P00", ev_id="EV-9012")
            _write_json(
                repo / ".brain/phases/P01.json",
                _mk_schema_phase("P01", deps=["P00"], status="planned", schema_version="9.9.9"),
            )
            idx = cr.build_record_index(repo)
            self.assertFalse(idx.operational_validity.get(".brain/phases/P01.json", True))
            res = rd.evaluate_phase_readiness("P01", idx)
            self.assertFalse(res["record_valid"])
            self.assertFalse(res["eligible_to_start"])
            self.assertFalse(res["authorized"])
            self.assertIn("SCHEMA_INVALID_PHASE", _codes(res["findings"], severity="ERROR"))

    def test_i13_missing_required_schema_and_incomplete_schema_set(self) -> None:
        rd = _load_readiness()
        from controller import cross_refs as cr
        from controller import schema_loading as sl

        full_schemas = sl.load_schemas(REPO_ROOT)

        with self.subTest(case="missing_phase_schema_file"):
            with tempfile.TemporaryDirectory() as td:
                repo = Path(td)
                schemas_dir = repo / ".brain" / "schemas"
                schemas_dir.mkdir(parents=True)
                for src in (BRAIN_DIR / "schemas").glob("*.schema.json"):
                    if src.name != "phase.schema.json":
                        shutil.copy2(src, schemas_dir / src.name)
                _write_operational_completed_phase(repo, "P00", ev_id="EV-9013")
                _write_json(repo / ".brain/phases/P01.json", _mk_schema_phase("P01", deps=["P00"], status="planned"))
                idx = cr.build_record_index(repo)
                self.assertFalse(idx.schema_set_complete)
                self.assertFalse(idx.schema_checked)
                self.assertIn("MISSING_SCHEMA", _codes(idx.load_errors, severity="ERROR"))
                res = rd.evaluate_phase_readiness("P01", idx)
                self.assertFalse(res["eligible_to_start"])
                self.assertFalse(res["authorized"])
                errs = _codes(res["findings"], severity="ERROR")
                self.assertTrue("INCOMPLETE_SCHEMA_SET" in errs or "SCHEMA_ELIGIBILITY_UNVERIFIED" in errs)

        with self.subTest(case="incomplete_supplied_schema_set"):
            with tempfile.TemporaryDirectory() as td:
                repo = Path(td)
                _write_operational_completed_phase(repo, "P00", ev_id="EV-9013")
                _write_json(repo / ".brain/phases/P01.json", _mk_schema_phase("P01", deps=["P00"], status="planned"))
                partial = {k: v for k, v in full_schemas.items() if k != "phase"}
                idx = cr.build_record_index(repo, schemas=partial)
                self.assertFalse(idx.schema_set_complete)
                self.assertFalse(idx.schema_checked)
                res = rd.evaluate_phase_readiness("P01", idx)
                self.assertFalse(res["eligible_to_start"])
                self.assertFalse(res["authorized"])
                errs = _codes(res["findings"], severity="ERROR")
                self.assertTrue("INCOMPLETE_SCHEMA_SET" in errs or "SCHEMA_ELIGIBILITY_UNVERIFIED" in errs)


# ---------------------------------------------------------------------------
# Group J — Determinism, Immutability & Side-Effect Isolation
# ---------------------------------------------------------------------------


class TestDeterminismAndIsolationJ(unittest.TestCase):
    """All three public functions are deterministic, non-mutating, offline, and write-free."""

    def test_j01_fixed_seed_permutations_and_no_input_mutation(self) -> None:
        rd = _load_readiness()
        base = {
            "P00": _node("P00", status="completed"),
            "P01": _node("P01", deps=["P00"], status="completed"),
            "P02": _node("P02", deps=["P00"], status="planned", tier="OPT"),
            "P03": _node("P03", deps=["P01", "P00"], status="planned", tier="CORE"),
            "P04": _node("P04", deps=["P01"], status="deferred", tier="REL"),
        }
        baseline_copy = copy.deepcopy(base)
        ref_dag = rd.evaluate_dag(base)
        ref_p03 = rd.evaluate_phase_readiness("P03", base)
        ref_nxt = rd.list_next_phases(base, include_deferred=True)
        rng = random.Random(20270102)
        keys = list(base.keys())
        for _ in range(5):
            rng.shuffle(keys)
            shuffled: dict[str, dict[str, Any]] = {}
            for k in keys:
                node_copy = copy.deepcopy(base[k])
                rng.shuffle(node_copy["dependencies"])
                rng.shuffle(node_copy["optional_dependencies"])
                shuffled[k] = node_copy
            shuffled_snap = copy.deepcopy(shuffled)
            self.assertEqual(rd.evaluate_dag(shuffled), ref_dag)
            self.assertEqual(rd.evaluate_phase_readiness("P03", shuffled), ref_p03)
            self.assertEqual(rd.list_next_phases(shuffled, include_deferred=True), ref_nxt)
            self.assertEqual(shuffled, shuffled_snap)
        self.assertEqual(base, baseline_copy)

    def test_j02_no_network_no_subprocess_no_fs_write_no_torch_cuda(self) -> None:
        rd = _load_readiness()
        g = _synthetic_historical_chain(p08_status="planned")
        with _side_effect_guards() as guards:
            res_dag = rd.evaluate_dag(g)
            res_p08 = rd.evaluate_phase_readiness("P08", g)
            res_nxt = rd.list_next_phases(g, include_deferred=True)
        for mock_name, mock_obj in guards["mocks"].items():
            mock_obj.assert_not_called()
            self.assertEqual(mock_obj.call_count, 0, msg=f"Unexpected call to {mock_name}")
        self.assertEqual(guards["write_attempts"], [])
        self.assertEqual(guards["prohibited_imports"], [])
        new_modules = set(sys.modules.keys()) - guards["before_modules"]
        self.assertEqual(new_modules & _PROHIBITED_IMPORTS, set())
        self.assertTrue(res_dag["valid"])
        self.assertTrue(res_p08["advisory_only"])
        self.assertTrue(res_nxt["advisory_only"])

    def test_j03_record_index_immutability_valid_and_failing(self) -> None:
        rd = _load_readiness()
        from controller import cross_refs as cr

        with tempfile.TemporaryDirectory() as td:
            repo_ok = Path(td) / "valid"
            _write_operational_completed_phase(repo_ok, "P00", ev_id="EV-9020")
            _write_json(repo_ok / ".brain/phases/P01.json", _mk_schema_phase("P01", deps=["P00"], status="planned"))
            idx_ok = cr.build_record_index(repo_ok)
            snap_ok = _snapshot_record_index(idx_ok)
            d1 = rd.evaluate_dag(idx_ok)
            p1 = rd.evaluate_phase_readiness("P01", idx_ok)
            n1 = rd.list_next_phases(idx_ok, include_deferred=True)
            self.assertEqual(_snapshot_record_index(idx_ok), snap_ok)
            self.assertEqual(rd.evaluate_dag(idx_ok), d1)
            self.assertEqual(rd.evaluate_phase_readiness("P01", idx_ok), p1)
            self.assertEqual(rd.list_next_phases(idx_ok, include_deferred=True), n1)
            self.assertEqual(_snapshot_record_index(idx_ok), snap_ok)

            repo_bad = Path(td) / "failing"
            _write_json(
                repo_bad / ".brain/evidence/EV-9021.json",
                _mk_schema_evidence("EV-9021", associated_refs=["P00"]),
            )
            bad_p00 = _mk_schema_phase("P00", status="completed", evidence_ids=["EV-9021"])
            bad_p00.pop("completed_at", None)
            _write_json(repo_bad / ".brain/phases/P00.json", bad_p00)
            _write_json(repo_bad / ".brain/phases/P01.json", _mk_schema_phase("P01", deps=["P00"], status="planned"))
            idx_bad = cr.build_record_index(repo_bad)
            snap_bad = _snapshot_record_index(idx_bad)
            rd.evaluate_dag(idx_bad)
            rd.evaluate_phase_readiness("P01", idx_bad)
            rd.list_next_phases(idx_bad, include_deferred=True)
            self.assertEqual(_snapshot_record_index(idx_bad), snap_bad)

    def test_j04_determinism_on_invalid_multi_finding_and_equal_priority_graphs(self) -> None:
        rd = _load_readiness()
        # Multiple simultaneous errors: self-dep, missing dep, overlap, cycle
        bad_graph = {
            "P01": _node("P01", deps=["P01", "P99"], opts=["P01"]),
            "P02": _node("P02", deps=["P03"]),
            "P03": _node("P03", deps=["P02"]),
            "P04": _node("P04", status="historically_reported_completed"),
            "P05": _node("P05", deps=["P04", "P98"], status="planned"),
        }
        bad_snap = copy.deepcopy(bad_graph)
        d_fwd = rd.evaluate_dag(bad_graph)
        p_fwd = rd.evaluate_phase_readiness("P05", bad_graph)
        n_fwd = rd.list_next_phases(bad_graph)
        bad_rev = dict(reversed([(k, copy.deepcopy(v)) for k, v in bad_graph.items()]))
        for node in bad_rev.values():
            node["dependencies"].reverse()
            node["optional_dependencies"].reverse()
        self.assertEqual(rd.evaluate_dag(bad_rev), d_fwd)
        self.assertEqual(rd.evaluate_phase_readiness("P05", bad_rev), p_fwd)
        self.assertEqual(rd.list_next_phases(bad_rev), n_fwd)
        self.assertEqual(bad_graph, bad_snap)
        # No duplicate finding tuples in canonical output
        finding_keys = [(f["severity"], f["code"], f["path"], f["message"]) for f in d_fwd["findings"]]
        self.assertEqual(len(finding_keys), len(set(finding_keys)))

        # Equal-priority eligible phases ordered strictly by phase_id
        eq_graph = {
            "P20": _node("P20", tier="CORE"),
            "P05": _node("P05", tier="CORE"),
            "P12": _node("P12", tier="CORE"),
        }
        eq_fwd = rd.list_next_phases(eq_graph)
        eq_rev = rd.list_next_phases(dict(reversed(list(eq_graph.items()))))
        self.assertEqual(eq_fwd, eq_rev)
        eligible_ids = [item["phase_id"] for item in eq_fwd["eligible"]]
        self.assertEqual(eligible_ids, ["P05", "P12", "P20"])
        self.assertEqual(len(eligible_ids), len(set(eligible_ids)))


# ---------------------------------------------------------------------------
# Group K — Transitive Operational Integrity (TASK-003B-2-R1 / B2-01)
# ---------------------------------------------------------------------------


def _mk_r1_raw_node(
    pid: str,
    *,
    deps: list[str] | None = None,
    opts: list[str] | None = None,
    status: str = "planned",
    tier: Any = "CORE",
    include_tier: bool = True,
) -> dict[str, Any]:
    """Synthetic pure-graph helper for R1 release-tier tests (leaves _node unchanged)."""
    node: dict[str, Any] = {
        "id": pid,
        "title": f"R1 synthetic {pid}",
        "status": status,
        "dependencies": list(deps or ()),
        "optional_dependencies": list(opts or ()),
    }
    if include_tier:
        node["release_tier"] = tier
    if status == "historically_reported_completed":
        node["historical_completion"] = {
            "reported_source": "synthetic historical record",
            "evidence_verified": False,
        }
    return node


def _write_r1_completed_with_valid_ev(
    repo: Path,
    pid: str,
    *,
    deps: list[str] | None = None,
    ev_id: str,
) -> None:
    _write_operational_completed_phase(repo, pid, deps=deps, ev_id=ev_id, write_evidence=True)


class TestTransitiveOperationalIntegrityK(unittest.TestCase):
    """K01-K20: Transitive mandatory ancestry operational integrity (B2-01)."""

    def test_k01_missing_evidence_on_completed_grandparent_blocks_eligibility(self) -> None:
        rd = _load_readiness()
        from controller import cross_refs as cr

        with tempfile.TemporaryDirectory() as td:
            repo = Path(td)
            _write_operational_completed_phase(repo, "P00", ev_id="EV-9101", write_evidence=False)
            _write_r1_completed_with_valid_ev(repo, "P01", deps=["P00"], ev_id="EV-9102")
            _write_json(repo / ".brain/phases/P02.json", _mk_schema_phase("P02", deps=["P01"], status="planned"))
            idx = cr.build_record_index(repo)
            self.assertIn("MISSING_EVIDENCE_REF", _codes(cr.validate_cross_references(idx), severity="ERROR"))
            r2 = rd.evaluate_phase_readiness("P02", idx)
            self.assertFalse(r2["eligible_to_start"])
            self.assertFalse(r2["dependencies_satisfied"])
            self.assertFalse(r2["mandatory_integrity_valid"])
            self.assertEqual(r2["mandatory_integrity_state"], "invalid")
            self.assertEqual(r2["invalid_mandatory_ancestors"], ["P00"])
            self.assertEqual(r2["direct_blockers"], [])
            self.assertNotEqual(r2["ancestry_verification"], "fully_verified")
            self.assertFalse(r2["authorized"])
            errs = _codes(r2["findings"], severity="ERROR")
            self.assertIn("MISSING_EVIDENCE_REF", errs)
            self.assertIn("MANDATORY_ANCESTOR_INTEGRITY_ERROR", errs)

    def test_k02_schema_invalid_evidence_on_mandatory_ancestor(self) -> None:
        rd = _load_readiness()
        from controller import cross_refs as cr

        with tempfile.TemporaryDirectory() as td:
            repo = Path(td)
            _write_operational_completed_phase(
                repo, "P00", ev_id="EV-9103", ev_status="verified", ev_verified_by=None
            )
            _write_r1_completed_with_valid_ev(repo, "P01", deps=["P00"], ev_id="EV-9104")
            _write_json(repo / ".brain/phases/P02.json", _mk_schema_phase("P02", deps=["P01"], status="planned"))
            idx = cr.build_record_index(repo)
            self.assertIn("SCHEMA_INVALID_TARGET", _codes(cr.validate_cross_references(idx), severity="ERROR"))
            r2 = rd.evaluate_phase_readiness("P02", idx)
            self.assertFalse(r2["eligible_to_start"])
            self.assertFalse(r2["mandatory_integrity_valid"])
            self.assertEqual(r2["invalid_mandatory_ancestors"], ["P00"])
            self.assertIn("SCHEMA_INVALID_TARGET", _codes(r2["findings"], severity="ERROR"))

    def test_k03_unrelated_evidence_ref_on_mandatory_ancestor(self) -> None:
        rd = _load_readiness()
        from controller import cross_refs as cr

        with tempfile.TemporaryDirectory() as td:
            repo = Path(td)
            _write_json(repo / ".brain/phases/P59.json", _mk_schema_phase("P59", status="planned"))
            _write_operational_completed_phase(repo, "P00", ev_id="EV-9105", ev_refs=["P59"])
            _write_r1_completed_with_valid_ev(repo, "P01", deps=["P00"], ev_id="EV-9106")
            _write_json(repo / ".brain/phases/P02.json", _mk_schema_phase("P02", deps=["P01"], status="planned"))
            idx = cr.build_record_index(repo)
            xref_errs = _codes(cr.validate_cross_references(idx), severity="ERROR")
            self.assertIn("UNRELATED_EVIDENCE_REF", xref_errs)
            self.assertNotIn("MISSING_ASSOCIATED_REF", xref_errs)
            r2 = rd.evaluate_phase_readiness("P02", idx)
            self.assertFalse(r2["eligible_to_start"])
            self.assertEqual(r2["invalid_mandatory_ancestors"], ["P00"])
            self.assertIn("UNRELATED_EVIDENCE_REF", _codes(r2["findings"], severity="ERROR"))

    def test_k04_unverified_completion_evidence_on_mandatory_ancestor(self) -> None:
        rd = _load_readiness()
        from controller import cross_refs as cr

        with tempfile.TemporaryDirectory() as td:
            repo = Path(td)
            _write_operational_completed_phase(repo, "P00", ev_id="EV-9107", ev_status="recorded")
            _write_r1_completed_with_valid_ev(repo, "P01", deps=["P00"], ev_id="EV-9108")
            _write_json(repo / ".brain/phases/P02.json", _mk_schema_phase("P02", deps=["P01"], status="planned"))
            idx = cr.build_record_index(repo)
            self.assertIn("UNVERIFIED_COMPLETION_EVIDENCE", _codes(cr.validate_cross_references(idx), severity="ERROR"))
            r2 = rd.evaluate_phase_readiness("P02", idx)
            self.assertFalse(r2["eligible_to_start"])
            self.assertEqual(r2["invalid_mandatory_ancestors"], ["P00"])
            self.assertIn("UNVERIFIED_COMPLETION_EVIDENCE", _codes(r2["findings"], severity="ERROR"))

    def test_k05_missing_required_review_on_completed_ancestor(self) -> None:
        rd = _load_readiness()
        from controller import cross_refs as cr

        with tempfile.TemporaryDirectory() as td:
            repo = Path(td)
            _write_json(
                repo / ".brain/evidence/EV-9109.json",
                _mk_schema_evidence("EV-9109", associated_refs=["P00"]),
            )
            _write_json(
                repo / ".brain/phases/P00.json",
                _mk_schema_phase(
                    "P00",
                    status="completed",
                    evidence_ids=["EV-9109"],
                    review_ids=["REV-9109"],
                    independent_review_required=True,
                ),
            )
            _write_r1_completed_with_valid_ev(repo, "P01", deps=["P00"], ev_id="EV-9110")
            _write_json(repo / ".brain/phases/P02.json", _mk_schema_phase("P02", deps=["P01"], status="planned"))
            idx = cr.build_record_index(repo)
            self.assertIn("MISSING_REVIEW_REF", _codes(cr.validate_cross_references(idx), severity="ERROR"))
            r2 = rd.evaluate_phase_readiness("P02", idx)
            self.assertFalse(r2["eligible_to_start"])
            self.assertEqual(r2["invalid_mandatory_ancestors"], ["P00"])
            self.assertIn("MISSING_REVIEW_REF", _codes(r2["findings"], severity="ERROR"))

    def test_k06_non_passing_and_non_independent_review_on_ancestor(self) -> None:
        rd = _load_readiness()
        from controller import cross_refs as cr

        cases = (
            ("non_passing", "changes_requested", True, "NON_PASSING_REVIEW_REF"),
            ("non_independent", "pass", False, "NON_INDEPENDENT_REVIEW_REF"),
        )
        for label, verdict, indep, expected_code in cases:
            with self.subTest(case=label):
                with tempfile.TemporaryDirectory() as td:
                    repo = Path(td)
                    _write_operational_completed_phase(
                        repo,
                        "P00",
                        ev_id="EV-9111",
                        review_id="REV-9111",
                        review_verdict=verdict,
                        review_independent=indep,
                        independent_review_required=True,
                    )
                    _write_r1_completed_with_valid_ev(repo, "P01", deps=["P00"], ev_id="EV-9112")
                    _write_json(repo / ".brain/phases/P02.json", _mk_schema_phase("P02", deps=["P01"], status="planned"))
                    idx = cr.build_record_index(repo)
                    self.assertIn(expected_code, _codes(cr.validate_cross_references(idx), severity="ERROR"))
                    r2 = rd.evaluate_phase_readiness("P02", idx)
                    self.assertFalse(r2["eligible_to_start"])
                    self.assertEqual(r2["invalid_mandatory_ancestors"], ["P00"])
                    self.assertIn(expected_code, _codes(r2["findings"], severity="ERROR"))

    def test_k07_ambiguous_duplicate_operational_ancestor_identity(self) -> None:
        rd = _load_readiness()
        from controller import cross_refs as cr

        with tempfile.TemporaryDirectory() as td:
            repo = Path(td)
            _write_json(
                repo / ".brain/evidence/EV-9113.json",
                _mk_schema_evidence("EV-9113", associated_refs=["P00"]),
            )
            _write_json(
                repo / ".brain/phases/P00-A.json",
                _mk_schema_phase("P00", status="completed", evidence_ids=["EV-9113"]),
            )
            _write_json(
                repo / ".brain/phases/P00-B.json",
                _mk_schema_phase("P00", status="completed", evidence_ids=["EV-9113"]),
            )
            _write_r1_completed_with_valid_ev(repo, "P01", deps=["P00"], ev_id="EV-9114")
            _write_json(repo / ".brain/phases/P02.json", _mk_schema_phase("P02", deps=["P01"], status="planned"))
            idx = cr.build_record_index(repo)
            self.assertIn("DUPLICATE_RECORD_ID", _codes(cr.validate_cross_references(idx), severity="ERROR"))
            r2 = rd.evaluate_phase_readiness("P02", idx)
            self.assertFalse(r2["eligible_to_start"])
            self.assertFalse(r2["mandatory_integrity_valid"])
            self.assertIn("P00", r2["invalid_mandatory_ancestors"])

    def test_k08_ambiguous_supporting_evidence_identity_on_ancestor(self) -> None:
        rd = _load_readiness()
        from controller import cross_refs as cr

        with tempfile.TemporaryDirectory() as td:
            repo = Path(td)
            _write_json(
                repo / ".brain/evidence/EV-9115-A.json",
                _mk_schema_evidence("EV-9115", associated_refs=["P00"]),
            )
            _write_json(
                repo / ".brain/evidence/EV-9115-B.json",
                _mk_schema_evidence("EV-9115", associated_refs=["P00"]),
            )
            _write_operational_completed_phase(repo, "P00", ev_id="EV-9115", write_evidence=False)
            _write_r1_completed_with_valid_ev(repo, "P01", deps=["P00"], ev_id="EV-9116")
            _write_json(repo / ".brain/phases/P02.json", _mk_schema_phase("P02", deps=["P01"], status="planned"))
            idx = cr.build_record_index(repo)
            xref_errs = _codes(cr.validate_cross_references(idx), severity="ERROR")
            self.assertIn("AMBIGUOUS_REFERENCE", xref_errs)
            self.assertIn("DUPLICATE_RECORD_ID", xref_errs)
            r2 = rd.evaluate_phase_readiness("P02", idx)
            self.assertFalse(r2["eligible_to_start"])
            self.assertEqual(r2["invalid_mandatory_ancestors"], ["P00"])
            self.assertIn("AMBIGUOUS_REFERENCE", _codes(r2["findings"], severity="ERROR"))

    def test_k09_multiple_invalid_mandatory_ancestors(self) -> None:
        rd = _load_readiness()
        from controller import cross_refs as cr

        with tempfile.TemporaryDirectory() as td:
            repo = Path(td)
            _write_operational_completed_phase(repo, "P00", ev_id="EV-9117", write_evidence=False)
            _write_operational_completed_phase(repo, "P01", ev_id="EV-9118", ev_status="recorded")
            _write_r1_completed_with_valid_ev(repo, "P02", deps=["P00", "P01"], ev_id="EV-9119")
            _write_json(repo / ".brain/phases/P03.json", _mk_schema_phase("P03", deps=["P02"], status="planned"))
            idx = cr.build_record_index(repo)
            r3 = rd.evaluate_phase_readiness("P03", idx)
            self.assertFalse(r3["eligible_to_start"])
            self.assertEqual(r3["invalid_mandatory_ancestors"], ["P00", "P01"])
            errs = _codes(r3["findings"], severity="ERROR")
            self.assertIn("MISSING_EVIDENCE_REF", errs)
            self.assertIn("UNVERIFIED_COMPLETION_EVIDENCE", errs)

    def test_k10_diamond_paths_to_invalid_ancestor_deduplicated(self) -> None:
        rd = _load_readiness()
        from controller import cross_refs as cr

        with tempfile.TemporaryDirectory() as td:
            repo = Path(td)
            _write_operational_completed_phase(repo, "P00", ev_id="EV-9120", write_evidence=False)
            _write_r1_completed_with_valid_ev(repo, "P01", deps=["P00"], ev_id="EV-9121")
            _write_r1_completed_with_valid_ev(repo, "P02", deps=["P00"], ev_id="EV-9122")
            _write_json(repo / ".brain/phases/P03.json", _mk_schema_phase("P03", deps=["P01", "P02"], status="planned"))
            idx = cr.build_record_index(repo)
            r3 = rd.evaluate_phase_readiness("P03", idx)
            self.assertFalse(r3["eligible_to_start"])
            self.assertEqual(r3["invalid_mandatory_ancestors"], ["P00"])
            fkeys = [(f["severity"], f["code"], f["path"], f["message"]) for f in r3["findings"]]
            self.assertEqual(len(fkeys), len(set(fkeys)))

    def test_k11_long_chain_with_distant_invalid_mandatory_ancestor(self) -> None:
        rd = _load_readiness()
        from controller import cross_refs as cr

        with tempfile.TemporaryDirectory() as td:
            repo = Path(td)
            _write_operational_completed_phase(repo, "P00", ev_id="EV-9130", write_evidence=False)
            for i in range(1, 7):
                _write_r1_completed_with_valid_ev(
                    repo, f"P{i:02d}", deps=[f"P{i - 1:02d}"], ev_id=f"EV-{9130 + i}"
                )
            _write_json(repo / ".brain/phases/P07.json", _mk_schema_phase("P07", deps=["P06"], status="planned"))
            idx = cr.build_record_index(repo)
            r7 = rd.evaluate_phase_readiness("P07", idx)
            self.assertFalse(r7["eligible_to_start"])
            self.assertEqual(r7["direct_blockers"], [])
            self.assertEqual(r7["invalid_mandatory_ancestors"], ["P00"])
            self.assertEqual(r7["mandatory_integrity_state"], "invalid")
            self.assertNotEqual(r7["ancestry_verification"], "fully_verified")

    def test_k12_and_k13_historical_ancestors_warning_and_direct_historical_blocking(self) -> None:
        rd = _load_readiness()
        from controller import cross_refs as cr

        with tempfile.TemporaryDirectory() as td:
            repo = Path(td)
            _write_json(repo / ".brain/phases/P00.json", _mk_schema_phase("P00", status="historically_reported_completed"))
            _write_r1_completed_with_valid_ev(repo, "P01", deps=["P00"], ev_id="EV-9140")
            _write_json(repo / ".brain/phases/P02.json", _mk_schema_phase("P02", deps=["P01"], status="planned"))
            _write_json(repo / ".brain/phases/P03.json", _mk_schema_phase("P03", deps=["P00"], status="planned"))
            idx = cr.build_record_index(repo)
            self.assertEqual(cr.validate_cross_references(idx), [])
            r2 = rd.evaluate_phase_readiness("P02", idx)
            self.assertTrue(r2["eligible_to_start"])
            self.assertTrue(r2["historical_warning"])
            self.assertEqual(r2["invalid_mandatory_ancestors"], [])
            self.assertEqual(r2["mandatory_integrity_state"], "historical_unverified")
            self.assertEqual(r2["ancestry_verification"], "historical_unverified")
            r3 = rd.evaluate_phase_readiness("P03", idx)
            self.assertFalse(r3["eligible_to_start"])
            self.assertEqual(r3["blocked_by_historical_direct"], ["P00"])
            self.assertEqual(r3["invalid_mandatory_ancestors"], [])

    def test_k14_unrelated_integrity_failure_does_not_block_valid_disconnected_phase(self) -> None:
        rd = _load_readiness()
        from controller import cross_refs as cr

        with tempfile.TemporaryDirectory() as td:
            repo = Path(td)
            # Component A: invalid P00 -> P01 -> P02
            _write_operational_completed_phase(repo, "P00", ev_id="EV-9150", write_evidence=False)
            _write_r1_completed_with_valid_ev(repo, "P01", deps=["P00"], ev_id="EV-9151")
            _write_json(repo / ".brain/phases/P02.json", _mk_schema_phase("P02", deps=["P01"], status="planned"))
            # Component B: clean P20 -> P21
            _write_r1_completed_with_valid_ev(repo, "P20", ev_id="EV-9152")
            _write_json(repo / ".brain/phases/P21.json", _mk_schema_phase("P21", deps=["P20"], status="planned"))
            idx = cr.build_record_index(repo)
            r2 = rd.evaluate_phase_readiness("P02", idx)
            r21 = rd.evaluate_phase_readiness("P21", idx)
            nxt = rd.list_next_phases(idx)
            self.assertFalse(r2["eligible_to_start"])
            self.assertEqual(r2["invalid_mandatory_ancestors"], ["P00"])
            self.assertTrue(r21["eligible_to_start"])
            self.assertTrue(r21["mandatory_integrity_valid"])
            self.assertEqual(r21["mandatory_integrity_state"], "verified")
            self.assertEqual(r21["ancestry_verification"], "fully_verified")
            self.assertEqual([x["phase_id"] for x in nxt["eligible"]], ["P21"])
            # Repo-wide finding remains visible in list_next_phases
            self.assertIn("MISSING_EVIDENCE_REF", _codes(nxt["findings"], severity="ERROR"))

    def test_k15_optional_only_invalid_ancestry_not_mandatory(self) -> None:
        rd = _load_readiness()
        from controller import cross_refs as cr

        with tempfile.TemporaryDirectory() as td:
            repo = Path(td)
            _write_operational_completed_phase(repo, "P00", ev_id="EV-9160", write_evidence=False)
            _write_json(repo / ".brain/phases/P01.json", _mk_schema_phase("P01", opts=["P00"], status="planned"))
            idx = cr.build_record_index(repo)
            r1 = rd.evaluate_phase_readiness("P01", idx)
            self.assertTrue(r1["eligible_to_start"])
            self.assertTrue(r1["mandatory_integrity_valid"])
            self.assertEqual(r1["invalid_mandatory_ancestors"], [])

    def test_k16_and_k17_repairing_evidence_restores_planned_only_eligibility(self) -> None:
        rd = _load_readiness()
        from controller import cross_refs as cr

        with tempfile.TemporaryDirectory() as td:
            repo = Path(td)
            _write_operational_completed_phase(repo, "P00", ev_id="EV-9170", write_evidence=False)
            _write_r1_completed_with_valid_ev(repo, "P01", deps=["P00"], ev_id="EV-9171")
            _write_json(repo / ".brain/phases/P02.json", _mk_schema_phase("P02", deps=["P01"], status="planned"))
            _write_json(repo / ".brain/phases/P03.json", _mk_schema_phase("P03", deps=["P01"], status="active"))
            _write_operational_completed_phase(repo, "P04", deps=["P01"], ev_id="EV-9174")
            idx_bad = cr.build_record_index(repo)
            self.assertFalse(rd.evaluate_phase_readiness("P02", idx_bad)["eligible_to_start"])

            # Repair EV-9170 and build a fresh RecordIndex
            _write_json(
                repo / ".brain/evidence/EV-9170.json",
                _mk_schema_evidence("EV-9170", associated_refs=["P00"]),
            )
            idx_ok = cr.build_record_index(repo)
            self.assertEqual(cr.validate_cross_references(idx_ok), [])
            r2 = rd.evaluate_phase_readiness("P02", idx_ok)
            r3 = rd.evaluate_phase_readiness("P03", idx_ok)
            r4 = rd.evaluate_phase_readiness("P04", idx_ok)
            self.assertTrue(r2["eligible_to_start"])
            self.assertTrue(r2["mandatory_integrity_valid"])
            self.assertEqual(r2["mandatory_integrity_state"], "verified")
            self.assertEqual(r2["ancestry_verification"], "fully_verified")
            self.assertFalse(r3["eligible_to_start"])
            self.assertFalse(r4["eligible_to_start"])

    def test_k18_missing_operational_verification_never_fully_verified(self) -> None:
        rd = _load_readiness()
        from controller import cross_refs as cr

        with tempfile.TemporaryDirectory() as td:
            repo = Path(td)
            _write_r1_completed_with_valid_ev(repo, "P00", ev_id="EV-9180")
            _write_r1_completed_with_valid_ev(repo, "P01", deps=["P00"], ev_id="EV-9181")
            _write_json(repo / ".brain/phases/P02.json", _mk_schema_phase("P02", deps=["P01"], status="planned"))
            idx = cr.build_record_index(repo, check_schema=False)
            r2 = rd.evaluate_phase_readiness("P02", idx)
            self.assertFalse(r2["eligible_to_start"])
            self.assertFalse(r2["mandatory_integrity_valid"])
            self.assertEqual(r2["mandatory_integrity_state"], "unverified")
            self.assertNotEqual(r2["ancestry_verification"], "fully_verified")
            self.assertIn("MANDATORY_ANCESTOR_INTEGRITY_UNVERIFIED", _codes(r2["findings"], severity="ERROR"))

    def test_k19_list_next_phases_excludes_transitive_integrity_failures(self) -> None:
        rd = _load_readiness()
        from controller import cross_refs as cr

        with tempfile.TemporaryDirectory() as td:
            repo = Path(td)
            _write_operational_completed_phase(repo, "P00", ev_id="EV-9190", write_evidence=False)
            _write_r1_completed_with_valid_ev(repo, "P01", deps=["P00"], ev_id="EV-9191")
            _write_json(repo / ".brain/phases/P02.json", _mk_schema_phase("P02", deps=["P01"], status="planned"))
            idx = cr.build_record_index(repo)
            nxt = rd.list_next_phases(idx)
            self.assertEqual([x["phase_id"] for x in nxt["eligible"]], [])
            self.assertIn("P02", [x["phase_id"] for x in nxt["blocked"]])

    def test_k20_repeated_evaluations_deterministic_and_non_mutating(self) -> None:
        rd = _load_readiness()
        from controller import cross_refs as cr

        with tempfile.TemporaryDirectory() as td:
            repo = Path(td)
            _write_operational_completed_phase(repo, "P00", ev_id="EV-9200", write_evidence=False)
            _write_r1_completed_with_valid_ev(repo, "P01", deps=["P00"], ev_id="EV-9201")
            _write_json(repo / ".brain/phases/P02.json", _mk_schema_phase("P02", deps=["P01"], status="planned"))
            idx = cr.build_record_index(repo)
            snap = _snapshot_record_index(idx)
            r_first = rd.evaluate_phase_readiness("P02", idx)
            n_first = rd.list_next_phases(idx)
            self.assertEqual(rd.evaluate_phase_readiness("P02", idx), r_first)
            self.assertEqual(rd.list_next_phases(idx), n_first)
            self.assertEqual(_snapshot_record_index(idx), snap)


# ---------------------------------------------------------------------------
# Group L — Release-Tier Validation (TASK-003B-2-R1 / B2-02)
# ---------------------------------------------------------------------------


class TestReleaseTierValidationL(unittest.TestCase):
    """L01-L20: Strict release_tier validation before recommendation eligibility."""

    def test_l01_to_l10_missing_and_invalid_release_tiers_block_eligibility(self) -> None:
        rd = _load_readiness()
        cases: list[tuple[str, bool, Any, str]] = [
            ("L01_missing", False, None, "MISSING_RELEASE_TIER"),
            ("L02_none", True, None, "INVALID_RELEASE_TIER"),
            ("L03_empty_str", True, "", "INVALID_RELEASE_TIER"),
            ("L04_unsupported_str", True, "xxx", "INVALID_RELEASE_TIER"),
            ("L05_lowercase", True, "core", "INVALID_RELEASE_TIER"),
            ("L06_whitespace", True, "   ", "INVALID_RELEASE_TIER"),
            ("L07_int", True, 123, "INVALID_RELEASE_TIER"),
            ("L08_bool", True, True, "INVALID_RELEASE_TIER"),
            ("L09_list", True, [], "INVALID_RELEASE_TIER"),
            ("L10_dict", True, {}, "INVALID_RELEASE_TIER"),
        ]
        for label, include_tier, tier_val, expected_code in cases:
            with self.subTest(case=label):
                g = {"P01": _mk_r1_raw_node("P01", include_tier=include_tier, tier=tier_val)}
                dag = rd.evaluate_dag(g)
                r1 = rd.evaluate_phase_readiness("P01", g)
                nxt = rd.list_next_phases(g)
                # Pure graph acyclicity remains valid independently of tier metadata.
                self.assertTrue(dag["valid"])
                self.assertIsNone(r1["release_tier"])
                self.assertFalse(r1["record_valid"])
                self.assertFalse(r1["eligible_to_start"])
                self.assertFalse(r1["authorized"])
                self.assertEqual([x["phase_id"] for x in nxt["eligible"]], [])
                self.assertIn(expected_code, _codes(r1["findings"], severity="ERROR"))

    def test_l11_to_l14_valid_release_tiers_eligible_with_exact_priority(self) -> None:
        rd = _load_readiness()
        for tier_name, expected_prio in (("CORE", 0), ("REL", 1), ("OPT", 2), ("FUT", 3)):
            with self.subTest(tier=tier_name):
                g = {"P01": _mk_r1_raw_node("P01", tier=tier_name)}
                r1 = rd.evaluate_phase_readiness("P01", g)
                nxt = rd.list_next_phases(g)
                self.assertTrue(r1["record_valid"])
                self.assertTrue(r1["eligible_to_start"])
                self.assertEqual(r1["release_tier"], tier_name)
                self.assertEqual([x["phase_id"] for x in nxt["eligible"]], ["P01"])
                self.assertEqual(nxt["eligible"][0]["tier_priority"], expected_prio)

    def test_l15_l16_and_l19_mixed_and_multiple_invalid_tiers_excluded_from_eligible(self) -> None:
        rd = _load_readiness()
        g = {
            "P01": _mk_r1_raw_node("P01", tier="REL"),
            "P02": _mk_r1_raw_node("P02", include_tier=False),
            "P03": _mk_r1_raw_node("P03", tier="xxx"),
            "P04": _mk_r1_raw_node("P04", tier="CORE"),
            "P05": _mk_r1_raw_node("P05", tier=[]),
        }
        nxt = rd.list_next_phases(g)
        self.assertEqual([x["phase_id"] for x in nxt["eligible"]], ["P04", "P01"])
        blocked_ids = {x["phase_id"] for x in nxt["blocked"]}
        self.assertTrue({"P02", "P03", "P05"}.issubset(blocked_ids))
        errs = _codes(nxt["findings"], severity="ERROR")
        self.assertIn("MISSING_RELEASE_TIER", errs)
        self.assertIn("INVALID_RELEASE_TIER", errs)

    def test_l17_determinism_on_invalid_tiers(self) -> None:
        rd = _load_readiness()
        items = [
            ("P01", _mk_r1_raw_node("P01", include_tier=False)),
            ("P02", _mk_r1_raw_node("P02", tier="bad")),
            ("P03", _mk_r1_raw_node("P03", tier="CORE")),
        ]
        g1 = dict(items)
        g2 = dict(reversed(items))
        self.assertEqual(rd.evaluate_phase_readiness("P02", g1), rd.evaluate_phase_readiness("P02", g2))
        self.assertEqual(rd.list_next_phases(g1), rd.list_next_phases(g2))

    def test_l18_invalid_tier_combined_with_historical_and_ordinary_blockers(self) -> None:
        rd = _load_readiness()
        g = {
            "P00": _mk_r1_raw_node("P00", status="historically_reported_completed", tier="CORE"),
            "P01": _mk_r1_raw_node("P01", status="planned", tier="CORE"),
            "P02": _mk_r1_raw_node("P02", deps=["P00", "P01"], status="planned", tier="unknown"),
        }
        r2 = rd.evaluate_phase_readiness("P02", g)
        self.assertFalse(r2["eligible_to_start"])
        self.assertFalse(r2["record_valid"])
        self.assertEqual(r2["direct_blockers"], ["P00", "P01"])
        self.assertEqual(r2["blocked_by_historical_direct"], ["P00"])
        self.assertIn("INVALID_RELEASE_TIER", _codes(r2["findings"], severity="ERROR"))
        self.assertIn("HISTORICAL_DIRECT_DEPENDENCY", _codes(r2["findings"], severity="WARNING"))

    def test_l20_unknown_tier_filter_still_raises_value_error(self) -> None:
        rd = _load_readiness()
        g = {"P01": _mk_r1_raw_node("P01", tier="CORE")}
        with self.assertRaises(ValueError):
            rd.list_next_phases(g, tier="UNKNOWN")


if __name__ == "__main__":
    unittest.main()
