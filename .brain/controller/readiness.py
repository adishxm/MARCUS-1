"""DAG validation and advisory dependency readiness engine for MARCUS-1 P08.

Provides deterministic, read-only, offline evaluation of phase dependency
graphs across two clearly distinguished input modes:

1. Pure in-memory phase mappings (``dict[str, dict[str, Any]]``): validates
   graph topology, cycle membership, historical completion flags, and
   advisory readiness without claiming independent operational provenance.
2. Authoritative operational ``controller.cross_refs.RecordIndex``: preserves
   per-record schema/identity/operational validity, duplicate-key status, and
   structured cross-reference findings via a single call to
   ``validate_cross_references(index)`` per evaluation (zero disk re-scans and
   no second authoritative record index).

Approved owner decisions implemented:
- OD-1 (Option A, strict, 2027-01-02): Direct mandatory dependencies with
  ``status == "historically_reported_completed"`` do NOT satisfy verified
  completion automatically. Transitive historical ancestors emit explicit
  warnings without retroactively invalidating completed phases.
- RD-01: Preserve upstream cross-reference error codes verbatim and expose
  explicit ``cross_refs_checked`` / ``cross_ref_valid`` / ``cross_ref_state``
  fields. Attribution uses structured ``finding["path"]`` matching (never
  English prose parsing).
- RD-02: Emit ``INCOMPLETE_SCHEMA_SET`` when required authoritative schemas
  are missing, invalid, or incomplete.
- RD-03: Emit ``SCHEMA_ELIGIBILITY_UNVERIFIED`` when schema verification is
  disabled or unavailable independently of an incomplete required schema set.
  Limitation: ``RecordIndex`` has no dedicated ``schema_check_requested``
  boolean, so this module distinguishes disabled schema checks from missing
  schema files using ``index.load_errors``.
- RD-04: Emit ``MISSING_PHASE_STATUS`` when ``status`` is absent.
- RD-05: Emit ``INVALID_PHASE_STATUS`` when ``status`` is present but invalid
  (including ``None``, empty strings, unsupported strings, ints, bools, lists,
  and dicts), guarding types before hash-based lookups.
- RD-06: Expose deterministic machine-readable historical verification state
  and ``evidence_verified=false`` semantics via ``HISTORICAL_DIRECT_DEPENDENCY``
  and ``HISTORICAL_UNVERIFIED_ANCESTOR`` warnings.
- Owner-approved refinements (TASK-003B-2-R1, 2027-01-02 — pending future
  SPEC-001 reconciliation):
  * B2-01 (transitive operational integrity): Propagate operational/schema/
    ambiguity/cross-reference errors across ALL mandatory ancestors (direct
    and transitive), expose ``invalid_mandatory_ancestors``,
    ``unverified_mandatory_ancestors``, ``mandatory_integrity_valid``, and
    ``mandatory_integrity_state``, and emit ``MANDATORY_ANCESTOR_INTEGRITY_ERROR``
    / ``MANDATORY_ANCESTOR_INTEGRITY_UNVERIFIED``. Attribute non-phase
    evidence/review findings to referencing phases via structured field
    lookups (zero English prose parsing) so unrelated components remain
    independently evaluable.
  * B2-02 (release-tier validation): Emit ``MISSING_RELEASE_TIER`` when
    ``release_tier`` is absent and ``INVALID_RELEASE_TIER`` when present but
    invalid (type-guarded before lookup; no coercion or CORE defaulting).
    Invalid/missing tiers block recommendation eligibility without poisoning
    pure graph acyclicity (``dag_valid``).

Edge orientation throughout this module:
    ``prerequisite -> dependent``

Reuses ``validate_governance`` helpers (``Finding``,
``kahns_topological_sort``, ``longest_chain``, ``mandatory_ancestors``) and
``controller.cross_refs`` (``RecordIndex``, ``validate_cross_references``)
without modifying them. Note: ``validate_governance.kahns_topological_sort``
rebuilds ``set(order)`` per node iteration (``O(V^2)`` overhead).
"""

from __future__ import annotations

import re
import sys
from collections.abc import Mapping
from dataclasses import asdict, dataclass
from pathlib import Path
from types import MappingProxyType
from typing import Any

from controller.cross_refs import RecordEntry, RecordIndex, validate_cross_references

_BRAIN_DIR = Path(__file__).resolve().parents[1]
_VALIDATORS_DIR = _BRAIN_DIR / "validators"
if str(_VALIDATORS_DIR) not in sys.path:
    sys.path.insert(0, str(_VALIDATORS_DIR))

import validate_governance as _vg  # noqa: E402

TIER_PRIORITY: Mapping[str, int] = MappingProxyType(
    {"CORE": 0, "REL": 1, "OPT": 2, "FUT": 3}
)

VALID_PHASE_STATUSES: frozenset[str] = frozenset(
    {
        "planned",
        "active",
        "blocked",
        "in_review",
        "historically_reported_completed",
        "completed",
        "deferred",
    }
)

_PHASE_ID_RE = re.compile(r"^P[0-9]{2,3}$")

_SCHEMA_LOAD_INCOMPLETE_CODES: frozenset[str] = frozenset(
    {
        "MISSING_SCHEMA",
        "MALFORMED_SCHEMA",
        "INVALID_SCHEMA_TYPE",
        "INVALID_SCHEMA_KEY",
        "INVALID_METASCHEMA",
        "EXTERNAL_SCHEMA_REF",
        "INVALID_LOCAL_REF",
        "UNSUPPORTED_SCHEMA_TYPE",
    }
)

_UNVERIFIED_XREF_CODES: frozenset[str] = frozenset(
    {
        "SCHEMA_ELIGIBILITY_UNVERIFIED",
        "INCOMPLETE_SCHEMA_SET",
    }
)

_CAT_DAG = "dag"
_CAT_READINESS = "readiness"
_CAT_HISTORICAL = "historical"
_CAT_SCHEMA = "schemas"


def _finding(
    severity: str,
    category: str,
    code: str,
    path: str,
    message: str,
) -> dict[str, str]:
    """Build a structured finding compatible with ``validate_governance.Finding``."""
    return asdict(_vg.Finding(severity, category, code, path, message))


def _dedup_sort_findings(findings: list[dict[str, str]]) -> list[dict[str, str]]:
    """Deduplicate exact finding tuples and return them in canonical order."""
    seen: set[tuple[str, str, str, str, str]] = set()
    unique: list[dict[str, str]] = []
    for item in findings:
        key = (
            item["severity"],
            item["category"],
            item["code"],
            item["path"],
            item["message"],
        )
        if key not in seen:
            seen.add(key)
            unique.append(dict(item))
    unique.sort(
        key=lambda f: (
            f["severity"],
            f["category"],
            f["code"],
            f["path"],
            f["message"],
        )
    )
    return unique


def _is_valid_phase_id(value: Any) -> bool:
    return isinstance(value, str) and bool(_PHASE_ID_RE.match(value))


def _safe_label(value: Any) -> str:
    if isinstance(value, str):
        return value
    return f"<{type(value).__name__}>"


def _historical_evidence_verified(rec: dict[str, Any]) -> bool | None:
    """Extract ``historical_completion.evidence_verified`` if present and bool."""
    info = rec.get("historical_completion")
    if isinstance(info, dict):
        flag = info.get("evidence_verified")
        if isinstance(flag, bool):
            return flag
    return None


@dataclass(frozen=True)
class _GraphSnapshot:
    """Immutable, single-pass normalized view of a phase graph or RecordIndex."""

    is_operational: bool
    source_mode: str
    schema_set_complete: bool | None
    schema_checked: bool | None
    schema_state: str
    cross_refs_checked: bool
    cross_ref_valid: bool | None
    cross_ref_state: str
    cross_ref_findings: list[dict[str, str]]
    cross_ref_errors_by_path: dict[str, list[dict[str, str]]]
    global_cross_ref_errors: list[dict[str, str]]
    valid_ids: list[str]
    nodes: dict[str, dict[str, Any]]
    rel_paths: dict[str, str]
    status_map: dict[str, str | None]
    status_valid_map: dict[str, bool]
    tier_map: dict[str, str | None]
    tier_valid_map: dict[str, bool]
    title_map: dict[str, str]
    raw_mandatory: dict[str, list[str]]
    raw_optional: dict[str, list[str]]
    mandatory_preds: dict[str, list[str]]
    optional_preds: dict[str, list[str]]
    mandatory_succs: dict[str, list[str]]
    combined_succs: dict[str, list[str]]
    mandatory_edges: list[tuple[str, str]]
    optional_edges: list[tuple[str, str]]
    ambiguous_ids: frozenset[str]
    schema_invalid_ids: frozenset[str]
    schema_gate_error_findings: list[dict[str, str]]
    structural_valid: bool
    findings: list[dict[str, str]]
    phase_findings: dict[str, list[dict[str, str]]]
    phase_integrity_errors: dict[str, list[dict[str, str]]]


def _extract_raw_phase_entries(
    source: Mapping[str, Any] | RecordIndex,
    findings: list[dict[str, str]],
) -> tuple[
    list[tuple[str, str, dict[str, Any]]],
    set[str],
    set[str],
    dict[str, str],
    bool,
    bool | None,
    bool | None,
    str,
    list[dict[str, str]],
    bool,
    list[dict[str, str]],
    dict[str, list[dict[str, str]]],
    list[dict[str, str]],
]:
    """Normalize either a RecordIndex or pure dict without mutating inputs."""
    ambiguous_ids: set[str] = set()
    schema_invalid_ids: set[str] = set()
    rel_paths: dict[str, str] = {}
    raw_entries: list[tuple[str, str, dict[str, Any]]] = []
    schema_gate_errors: list[dict[str, str]] = []
    cross_ref_findings: list[dict[str, str]] = []
    cross_ref_errors_by_path: dict[str, list[dict[str, str]]] = {}
    global_cross_ref_errors: list[dict[str, str]] = []

    if isinstance(source, RecordIndex):
        is_operational = True
        schema_set_complete = bool(source.schema_set_complete)
        schema_checked = bool(source.schema_checked)

        # Preserve load errors verbatim (schema loading, JSON parse, identity).
        for err in source.load_errors:
            findings.append(dict(err))

        load_err_codes = {
            e["code"] for e in source.load_errors if e.get("severity") == "ERROR"
        }
        has_incomplete_schema_error = bool(load_err_codes & _SCHEMA_LOAD_INCOMPLETE_CODES)

        # Distinguish RD-02 (incomplete schema set) vs RD-03 (disabled/unverified).
        if schema_set_complete and schema_checked:
            schema_state = "verified"
        elif has_incomplete_schema_error:
            schema_state = "incomplete_schema_set"
            inc_finding = _finding(
                "ERROR",
                _CAT_SCHEMA,
                "INCOMPLETE_SCHEMA_SET",
                ".brain/schemas",
                "Required authoritative schema set is missing, invalid, or incomplete.",
            )
            schema_gate_errors.append(inc_finding)
            findings.append(inc_finding)
        else:
            schema_state = "unverified_disabled"
            unver_finding = _finding(
                "ERROR",
                _CAT_SCHEMA,
                "SCHEMA_ELIGIBILITY_UNVERIFIED",
                ".brain/schemas",
                "Schema verification was disabled or could not be established from RecordIndex state.",
            )
            schema_gate_errors.append(unver_finding)
            findings.append(unver_finding)

        # Duplicate phase IDs across multiple files.
        phase_bucket_map = source.by_type.get("phase", {})
        for raw_pid in sorted(
            (k for k in phase_bucket_map.keys() if isinstance(k, str))
        ):
            entries: list[RecordEntry] = list(phase_bucket_map[raw_pid])
            if not _is_valid_phase_id(raw_pid):
                path_label = entries[0].rel_path if entries else _safe_label(raw_pid)
                findings.append(
                    _finding(
                        "ERROR",
                        _CAT_DAG,
                        "INVALID_PHASE_ID",
                        path_label,
                        f"Invalid phase identifier {raw_pid!r} (expected pattern ^P[0-9]{{2,3}}$).",
                    )
                )
                continue
            if len(entries) > 1 or ("phase", raw_pid) in source.duplicate_keys:
                ambiguous_ids.add(raw_pid)
                paths_str = ", ".join(e.rel_path for e in entries)
                first_path = entries[0].rel_path if entries else raw_pid
                findings.append(
                    _finding(
                        "ERROR",
                        _CAT_DAG,
                        "DUPLICATE_PHASE_ID",
                        first_path,
                        f"Duplicate phase id {raw_pid!r} found in {len(entries)} files: {paths_str}.",
                    )
                )
                # Keep deterministic first entry for diagnostics/metadata, never eligible.
                if entries:
                    rel_paths[raw_pid] = entries[0].rel_path
                    raw_entries.append((raw_pid, entries[0].rel_path, entries[0].data))
                continue
            if len(entries) == 1:
                entry = entries[0]
                rel = entry.rel_path
                rel_paths[raw_pid] = rel
                if schema_checked and schema_set_complete:
                    if source.operational_validity.get(rel) is not True:
                        schema_invalid_ids.add(raw_pid)
                        findings.append(
                            _finding(
                                "ERROR",
                                _CAT_SCHEMA,
                                "SCHEMA_INVALID_PHASE",
                                rel,
                                f"Phase record {raw_pid!r} failed operational/schema validation ({rel}).",
                            )
                        )
                raw_entries.append((raw_pid, rel, entry.data))

        # Flag non-string keys inside phase bucket if any malformed index exists.
        for raw_pid in phase_bucket_map.keys():
            if not isinstance(raw_pid, str):
                findings.append(
                    _finding(
                        "ERROR",
                        _CAT_DAG,
                        "INVALID_PHASE_ID",
                        _safe_label(raw_pid),
                        f"Phase identifier must be a string, got {type(raw_pid).__name__}.",
                    )
                )

        # RD-01 + B2-01: Single call to validate_cross_references(source) with
        # structured attribution (zero English prose parsing).
        # Map duplicate phase file paths and referenced evidence/review paths
        # to their owning/referencing canonical phase rel_path so unrelated
        # components are not falsely blocked by scoped findings.
        phase_path_to_owner: dict[str, str] = {}
        ev_id_to_phase_rels: dict[str, list[str]] = {}
        rev_id_to_phase_rels: dict[str, list[str]] = {}
        for raw_pid, owner_rel, owner_data in raw_entries:
            phase_path_to_owner[owner_rel] = owner_rel
            for dup_entry in phase_bucket_map.get(raw_pid, ()):
                phase_path_to_owner[dup_entry.rel_path] = owner_rel
            ev_list = owner_data.get("evidence_ids")
            if isinstance(ev_list, list):
                for eid in ev_list:
                    if isinstance(eid, str):
                        ev_id_to_phase_rels.setdefault(eid, []).append(owner_rel)
            rev_list = owner_data.get("review_ids")
            if isinstance(rev_list, list):
                for rid in rev_list:
                    if isinstance(rid, str):
                        rev_id_to_phase_rels.setdefault(rid, []).append(owner_rel)

        non_phase_path_to_phase_rels: dict[str, list[str]] = {}
        for rtype, id_to_rels in (
            ("evidence", ev_id_to_phase_rels),
            ("review", rev_id_to_phase_rels),
        ):
            bucket = source.by_type.get(rtype, {})
            for rec_id, ref_rels in id_to_rels.items():
                for rec_entry in bucket.get(rec_id, ()):
                    non_phase_path_to_phase_rels.setdefault(
                        rec_entry.rel_path, []
                    ).extend(ref_rels)

        cross_ref_findings = [dict(f) for f in validate_cross_references(source)]
        cross_refs_checked = True
        for xref in cross_ref_findings:
            if xref.get("severity") != "ERROR":
                continue
            fpath = xref.get("path", "")
            if fpath in phase_path_to_owner:
                owner_rel = phase_path_to_owner[fpath]
                cross_ref_errors_by_path.setdefault(owner_rel, []).append(xref)
            elif fpath in non_phase_path_to_phase_rels:
                for owner_rel in sorted(set(non_phase_path_to_phase_rels[fpath])):
                    cross_ref_errors_by_path.setdefault(owner_rel, []).append(xref)
            else:
                global_cross_ref_errors.append(xref)

        return (
            raw_entries,
            ambiguous_ids,
            schema_invalid_ids,
            rel_paths,
            is_operational,
            schema_set_complete,
            schema_checked,
            schema_state,
            cross_ref_findings,
            cross_refs_checked,
            schema_gate_errors,
            cross_ref_errors_by_path,
            global_cross_ref_errors,
        )

    if not isinstance(source, Mapping):
        raise TypeError(
            f"Expected RecordIndex or phase mapping, got {type(source).__name__}."
        )

    # Pure in-memory phase mapping (no operational provenance claimed).
    str_keys: list[str] = []
    for raw_key in source.keys():
        if not _is_valid_phase_id(raw_key):
            findings.append(
                _finding(
                    "ERROR",
                    _CAT_DAG,
                    "INVALID_PHASE_ID",
                    _safe_label(raw_key),
                    f"Invalid phase identifier {_safe_label(raw_key)!r} (expected pattern ^P[0-9]{{2,3}}$).",
                )
            )
            continue
        str_keys.append(raw_key)

    for pid in sorted(str_keys):
        rec = source[pid]
        if not isinstance(rec, dict):
            findings.append(
                _finding(
                    "ERROR",
                    _CAT_DAG,
                    "INVALID_PHASE_RECORD",
                    pid,
                    f"Phase record {pid!r} must be a dict, got {type(rec).__name__}.",
                )
            )
            continue
        rel_paths[pid] = pid
        raw_entries.append((pid, pid, rec))

    return (
        raw_entries,
        ambiguous_ids,
        schema_invalid_ids,
        rel_paths,
        False,
        None,
        None,
        "not_applicable",
        [],
        False,
        [],
        {},
        [],
    )


def _validate_dep_list(
    pid: str,
    rel: str,
    rec: dict[str, Any],
    field_name: str,
    *,
    is_optional: bool,
    valid_id_set: set[str],
    findings: list[dict[str, str]],
    phase_findings: dict[str, list[dict[str, str]]],
) -> tuple[list[str], list[str], set[str]]:
    """Validate one dependency list without treating strings as char iterables.

    Returns ``(raw_valid_unique_ids, existing_non_self_ids, valid_seen_set)``.
    """
    container_code = "INVALID_DEPENDENCY_CONTAINER"
    elem_code = "INVALID_DEPENDENCY_VALUE"
    dup_code = "DUPLICATE_OPTIONAL_DEPENDENCY" if is_optional else "DUPLICATE_DEPENDENCY"
    self_code = "SELF_OPTIONAL_DEPENDENCY" if is_optional else "SELF_DEPENDENCY"
    miss_code = "MISSING_OPTIONAL_DEPENDENCY" if is_optional else "MISSING_DEPENDENCY"

    if field_name not in rec:
        return [], [], set()

    raw_val = rec[field_name]
    if not isinstance(raw_val, list):
        f = _finding(
            "ERROR",
            _CAT_DAG,
            container_code,
            rel,
            f"Phase {pid!r} field {field_name!r} must be a list, got {type(raw_val).__name__}.",
        )
        findings.append(f)
        phase_findings[pid].append(f)
        return [], [], set()

    seen: set[str] = set()
    dup_reported: set[str] = set()
    existing_non_self: set[str] = set()

    for idx, item in enumerate(raw_val):
        if not isinstance(item, str) or not _PHASE_ID_RE.match(item):
            f = _finding(
                "ERROR",
                _CAT_DAG,
                elem_code,
                rel,
                f"Phase {pid!r} field {field_name}[{idx}] contains invalid phase id {_safe_label(item)!r}.",
            )
            findings.append(f)
            phase_findings[pid].append(f)
            continue

        if item in seen:
            if item not in dup_reported:
                dup_reported.add(item)
                f = _finding(
                    "ERROR",
                    _CAT_DAG,
                    dup_code,
                    rel,
                    f"Phase {pid!r} field {field_name!r} lists duplicate dependency {item!r}.",
                )
                findings.append(f)
                phase_findings[pid].append(f)
            continue
        seen.add(item)

        if item == pid:
            f = _finding(
                "ERROR",
                _CAT_DAG,
                self_code,
                rel,
                f"Phase {pid!r} declares self-dependency in {field_name!r}.",
            )
            findings.append(f)
            phase_findings[pid].append(f)
            continue

        if item not in valid_id_set:
            f = _finding(
                "ERROR",
                _CAT_DAG,
                miss_code,
                rel,
                f"Phase {pid!r} field {field_name!r} references missing phase {item!r}.",
            )
            findings.append(f)
            phase_findings[pid].append(f)
            continue

        existing_non_self.add(item)

    return sorted(seen), sorted(existing_non_self), seen


def _build_snapshot(source: Mapping[str, Any] | RecordIndex) -> _GraphSnapshot:
    """Construct a single immutable, validated graph snapshot from ``source``."""
    findings: list[dict[str, str]] = []
    (
        raw_entries,
        ambiguous_ids,
        schema_invalid_ids,
        rel_paths,
        is_operational,
        schema_set_complete,
        schema_checked,
        schema_state,
        cross_ref_findings,
        cross_refs_checked,
        schema_gate_errors,
        cross_ref_errors_by_path,
        global_cross_ref_errors,
    ) = _extract_raw_phase_entries(source, findings)

    nodes: dict[str, dict[str, Any]] = {}
    for pid, _rel, rec in raw_entries:
        nodes[pid] = rec
    valid_ids = sorted(nodes.keys())
    valid_id_set = set(valid_ids)

    phase_findings: dict[str, list[dict[str, str]]] = {pid: [] for pid in valid_ids}
    phase_integrity_errors: dict[str, list[dict[str, str]]] = {pid: [] for pid in valid_ids}
    status_map: dict[str, str | None] = {}
    status_valid_map: dict[str, bool] = {}
    tier_map: dict[str, str | None] = {}
    tier_valid_map: dict[str, bool] = {}
    title_map: dict[str, str] = {}
    raw_mandatory: dict[str, list[str]] = {}
    raw_optional: dict[str, list[str]] = {}
    mandatory_preds: dict[str, list[str]] = {}
    optional_preds: dict[str, list[str]] = {}

    for pid in valid_ids:
        rec = nodes[pid]
        rel = rel_paths[pid]

        # RD-04 & RD-05: Missing vs invalid phase status (type-guarded before set lookup).
        if "status" not in rec:
            status_map[pid] = None
            status_valid_map[pid] = False
            f = _finding(
                "ERROR",
                _CAT_READINESS,
                "MISSING_PHASE_STATUS",
                rel,
                f"Phase {pid!r} is missing required field 'status'.",
            )
            findings.append(f)
            phase_findings[pid].append(f)
        else:
            raw_status = rec["status"]
            if isinstance(raw_status, str) and raw_status in VALID_PHASE_STATUSES:
                status_map[pid] = raw_status
                status_valid_map[pid] = True
            else:
                status_map[pid] = None
                status_valid_map[pid] = False
                f = _finding(
                    "ERROR",
                    _CAT_READINESS,
                    "INVALID_PHASE_STATUS",
                    rel,
                    f"Phase {pid!r} has invalid status {_safe_label(raw_status)!r}.",
                )
                findings.append(f)
                phase_findings[pid].append(f)

        # B2-02: Strict release_tier validation (type-guarded before lookup).
        # Recorded in phase_findings (does NOT poison pure graph acyclicity).
        if "release_tier" not in rec:
            tier_map[pid] = None
            tier_valid_map[pid] = False
            phase_findings[pid].append(
                _finding(
                    "ERROR",
                    _CAT_READINESS,
                    "MISSING_RELEASE_TIER",
                    rel,
                    f"Phase {pid!r} is missing required field 'release_tier'.",
                )
            )
        else:
            raw_tier = rec["release_tier"]
            if isinstance(raw_tier, str) and raw_tier in TIER_PRIORITY:
                tier_map[pid] = raw_tier
                tier_valid_map[pid] = True
            else:
                tier_map[pid] = None
                tier_valid_map[pid] = False
                phase_findings[pid].append(
                    _finding(
                        "ERROR",
                        _CAT_READINESS,
                        "INVALID_RELEASE_TIER",
                        rel,
                        f"Phase {pid!r} has invalid release_tier {_safe_label(raw_tier)!r} (expected one of {sorted(TIER_PRIORITY)}).",
                    )
                )

        # B2-01: Pre-index operational integrity errors per phase ID once.
        if is_operational:
            if pid in ambiguous_ids:
                phase_integrity_errors[pid].append(
                    _finding(
                        "ERROR",
                        _CAT_SCHEMA,
                        "AMBIGUOUS_PHASE_RECORD",
                        rel,
                        f"Phase {pid!r} has ambiguous duplicate operational records.",
                    )
                )
            if pid in schema_invalid_ids:
                phase_integrity_errors[pid].append(
                    _finding(
                        "ERROR",
                        _CAT_SCHEMA,
                        "SCHEMA_INVALID_PHASE",
                        rel,
                        f"Phase {pid!r} failed operational/schema validation ({rel}).",
                    )
                )
            if rel in cross_ref_errors_by_path:
                phase_integrity_errors[pid].extend(cross_ref_errors_by_path[rel])

        raw_title = rec.get("title")
        title_map[pid] = raw_title if isinstance(raw_title, str) else pid

        raw_m, preds_m, seen_m = _validate_dep_list(
            pid,
            rel,
            rec,
            "dependencies",
            is_optional=False,
            valid_id_set=valid_id_set,
            findings=findings,
            phase_findings=phase_findings,
        )
        raw_o, preds_o, seen_o = _validate_dep_list(
            pid,
            rel,
            rec,
            "optional_dependencies",
            is_optional=True,
            valid_id_set=valid_id_set,
            findings=findings,
            phase_findings=phase_findings,
        )
        raw_mandatory[pid] = raw_m
        raw_optional[pid] = raw_o
        mandatory_preds[pid] = preds_m
        optional_preds[pid] = preds_o

        for overlap_id in sorted(seen_m & seen_o):
            f = _finding(
                "ERROR",
                _CAT_DAG,
                "DEPENDENCY_OVERLAP",
                rel,
                f"Phase {pid!r} lists {overlap_id!r} in both dependencies and optional_dependencies.",
            )
            findings.append(f)
            phase_findings[pid].append(f)

    # Build prerequisite -> dependent adjacency lists (sorted, immutable orientation).
    mandatory_succs_sets: dict[str, set[str]] = {pid: set() for pid in valid_ids}
    combined_succs_sets: dict[str, set[str]] = {pid: set() for pid in valid_ids}
    mandatory_edges_set: set[tuple[str, str]] = set()
    optional_edges_set: set[tuple[str, str]] = set()

    for pid in valid_ids:
        for pre in mandatory_preds[pid]:
            mandatory_succs_sets[pre].add(pid)
            combined_succs_sets[pre].add(pid)
            mandatory_edges_set.add((pre, pid))
        for pre in optional_preds[pid]:
            combined_succs_sets[pre].add(pid)
            optional_edges_set.add((pre, pid))

    mandatory_succs = {pid: sorted(mandatory_succs_sets[pid]) for pid in valid_ids}
    combined_succs = {pid: sorted(combined_succs_sets[pid]) for pid in valid_ids}
    mandatory_edges = sorted(mandatory_edges_set)
    optional_edges = sorted(optional_edges_set)

    # Graph structure validity excludes operational cross-ref findings from pure DAG validity.
    # Cycle detection runs on top of this snapshot inside _analyze_dag().
    if cross_refs_checked:
        cross_ref_valid: bool | None = not any(
            f.get("severity") == "ERROR" for f in cross_ref_findings
        )
        cross_ref_state = "valid" if cross_ref_valid else "invalid"
    else:
        cross_ref_valid = None
        cross_ref_state = "unavailable"

    structural_valid = not any(f["severity"] == "ERROR" for f in findings)

    return _GraphSnapshot(
        is_operational=is_operational,
        source_mode="operational_index" if is_operational else "in_memory_graph",
        schema_set_complete=schema_set_complete,
        schema_checked=schema_checked,
        schema_state=schema_state,
        cross_refs_checked=cross_refs_checked,
        cross_ref_valid=cross_ref_valid,
        cross_ref_state=cross_ref_state,
        cross_ref_findings=_dedup_sort_findings(cross_ref_findings),
        cross_ref_errors_by_path=cross_ref_errors_by_path,
        global_cross_ref_errors=global_cross_ref_errors,
        valid_ids=valid_ids,
        nodes=nodes,
        rel_paths=rel_paths,
        status_map=status_map,
        status_valid_map=status_valid_map,
        tier_map=tier_map,
        tier_valid_map=tier_valid_map,
        title_map=title_map,
        raw_mandatory=raw_mandatory,
        raw_optional=raw_optional,
        mandatory_preds=mandatory_preds,
        optional_preds=optional_preds,
        mandatory_succs=mandatory_succs,
        combined_succs=combined_succs,
        mandatory_edges=mandatory_edges,
        optional_edges=optional_edges,
        ambiguous_ids=frozenset(ambiguous_ids),
        schema_invalid_ids=frozenset(schema_invalid_ids),
        schema_gate_error_findings=schema_gate_errors,
        structural_valid=structural_valid,
        findings=_dedup_sort_findings(findings),
        phase_findings=phase_findings,
        phase_integrity_errors=phase_integrity_errors,
    )


def _kosaraju_cyclic_sccs(
    nodes: list[str],
    adj: dict[str, list[str]],
) -> list[list[str]]:
    """Return sorted cyclic strongly connected components using iterative Kosaraju.

    No recursion is used. A component is cyclic iff ``len(comp) >= 2`` or it
    is a singleton with a self-loop.
    """
    node_set = set(nodes)
    visited: set[str] = set()
    finish_order: list[str] = []

    # Pass 1: Iterative DFS producing genuine post-order finishing times.
    for start in nodes:
        if start in visited:
            continue
        visited.add(start)
        stack: list[tuple[str, int]] = [(start, 0)]
        while stack:
            u, idx = stack[-1]
            neighbors = adj.get(u, ())
            if idx < len(neighbors):
                stack[-1] = (u, idx + 1)
                v = neighbors[idx]
                if v in node_set and v not in visited:
                    visited.add(v)
                    stack.append((v, 0))
            else:
                stack.pop()
                finish_order.append(u)

    # Transpose adjacency graph.
    rev_adj: dict[str, list[str]] = {n: [] for n in nodes}
    for u in nodes:
        for v in adj.get(u, ()):
            if v in node_set:
                rev_adj[v].append(u)
    for n in nodes:
        rev_adj[n].sort()

    # Pass 2: Iterative DFS in reverse finishing order to extract SCCs.
    assigned: set[str] = set()
    cyclic_sccs: list[list[str]] = []
    for start in reversed(finish_order):
        if start in assigned:
            continue
        component: list[str] = []
        assigned.add(start)
        stack2: list[str] = [start]
        while stack2:
            u = stack2.pop()
            component.append(u)
            for v in rev_adj[u]:
                if v not in assigned:
                    assigned.add(v)
                    stack2.append(v)
        component.sort()
        if len(component) >= 2 or (
            len(component) == 1 and component[0] in adj.get(component[0], ())
        ):
            cyclic_sccs.append(component)

    cyclic_sccs.sort(key=tuple)
    return cyclic_sccs


def _compute_ancestors_for(pid: str, snap: _GraphSnapshot) -> list[str]:
    """Compute sorted transitive mandatory ancestors using ``validate_governance``.

    Excludes ``pid`` itself so cyclic inputs can never list a node as its own
    valid ancestor.
    """
    if pid not in snap.nodes:
        return []
    phase_map = {
        nid: {"dependencies": snap.mandatory_preds[nid]} for nid in snap.valid_ids
    }
    anc = _vg.mandatory_ancestors(pid, phase_map)
    anc.discard(pid)
    return sorted(anc)


def _compute_all_ancestors_map(snap: _GraphSnapshot) -> dict[str, list[str]]:
    """Materialize sorted mandatory ancestor lists for every valid phase ID.

    Worst-case time: ``O(V * (V + E))``; worst-case output space: ``O(V^2)``
    (e.g., a 60-node linear chain has 59 direct edges and 1,770 ancestor pairs).
    """
    phase_map = {
        nid: {"dependencies": snap.mandatory_preds[nid]} for nid in snap.valid_ids
    }
    out: dict[str, list[str]] = {}
    for pid in snap.valid_ids:
        anc = _vg.mandatory_ancestors(pid, phase_map)
        anc.discard(pid)
        out[pid] = sorted(anc)
    return out


def _analyze_dag(snap: _GraphSnapshot) -> dict[str, Any]:
    """Run Kahn's topological sort, conditional Kosaraju SCC, and longest chain."""
    dag_findings = list(snap.findings)
    nodes = snap.valid_ids

    mand_order, mand_unresolved = _vg.kahns_topological_sort(nodes, snap.mandatory_succs)
    comb_order, comb_unresolved = _vg.kahns_topological_sort(nodes, snap.combined_succs)

    # Run Kosaraju only when Kahn reports unresolved nodes (proven cyclic).
    mandatory_cycles = (
        _kosaraju_cyclic_sccs(nodes, snap.mandatory_succs) if mand_unresolved else []
    )
    combined_cycles = (
        _kosaraju_cyclic_sccs(nodes, snap.combined_succs) if comb_unresolved else []
    )

    mand_cycle_members = sorted({nid for comp in mandatory_cycles for nid in comp})
    comb_cycle_members = sorted({nid for comp in combined_cycles for nid in comp})

    for comp in mandatory_cycles:
        dag_findings.append(
            _finding(
                "ERROR",
                _CAT_DAG,
                "CIRCULAR_DEPENDENCY",
                snap.rel_paths.get(comp[0], comp[0]),
                f"Mandatory dependency cycle detected among: {', '.join(comp)}.",
            )
        )

    # Emit OPTIONAL_CIRCULAR_DEPENDENCY for combined cycles not solely mandatory cycles.
    mand_comp_set = {tuple(c) for c in mandatory_cycles}
    for comp in combined_cycles:
        if tuple(comp) not in mand_comp_set:
            dag_findings.append(
                _finding(
                    "ERROR",
                    _CAT_DAG,
                    "OPTIONAL_CIRCULAR_DEPENDENCY",
                    snap.rel_paths.get(comp[0], comp[0]),
                    f"Optional/mixed dependency cycle detected among: {', '.join(comp)}.",
                )
            )

    mand_cycle_member_set = set(mand_cycle_members)
    for nid in mand_unresolved:
        if nid not in mand_cycle_member_set:
            dag_findings.append(
                _finding(
                    "WARNING",
                    _CAT_DAG,
                    "UNRESOLVED_TOPO_NODE",
                    snap.rel_paths.get(nid, nid),
                    f"Phase {nid!r} is unresolved in topological sort due to an upstream mandatory cycle (not a cycle member).",
                )
            )

    mandatory_acyclic = len(mand_unresolved) == 0
    combined_acyclic = len(comb_unresolved) == 0
    dag_valid = snap.structural_valid and mandatory_acyclic and combined_acyclic

    # Only report a critical path when the mandatory graph is acyclic and usable.
    if mandatory_acyclic and nodes:
        longest_mandatory = _vg.longest_chain(mand_order, snap.mandatory_preds)
    else:
        longest_mandatory = []

    ancestors_map = _compute_all_ancestors_map(snap)

    return {
        "valid": dag_valid,
        "nodes": list(nodes),
        "mandatory_edges": list(snap.mandatory_edges),
        "optional_edges": list(snap.optional_edges),
        "topo_order": list(mand_order) if mandatory_acyclic else [],
        "unresolved_nodes": list(mand_unresolved),
        "mandatory_cycle_members": mand_cycle_members,
        "combined_cycle_members": comb_cycle_members,
        "mandatory_cycles": mandatory_cycles,
        "combined_cycles": combined_cycles,
        "longest_mandatory_chain": longest_mandatory,
        "mandatory_ancestors_map": ancestors_map,
        "source_mode": snap.source_mode,
        "schema_state": snap.schema_state,
        "schema_set_complete": snap.schema_set_complete,
        "schema_checked": snap.schema_checked,
        "cross_refs_checked": snap.cross_refs_checked,
        "cross_ref_valid": snap.cross_ref_valid,
        "cross_ref_state": snap.cross_ref_state,
        "cross_ref_findings": list(snap.cross_ref_findings),
        "findings": _dedup_sort_findings(dag_findings),
    }


def _evaluate_phase_from_snapshot(
    phase_id: str,
    snap: _GraphSnapshot,
    dag_result: dict[str, Any],
) -> dict[str, Any]:
    """Compute advisory readiness for one phase using a prebuilt snapshot."""
    dag_valid = bool(dag_result["valid"])
    base_findings: list[dict[str, str]] = []

    if not _is_valid_phase_id(phase_id) or phase_id not in snap.nodes:
        base_findings.append(
            _finding(
                "ERROR",
                _CAT_READINESS,
                "PHASE_NOT_FOUND",
                _safe_label(phase_id),
                f"Phase {_safe_label(phase_id)!r} was not found in the evaluated graph.",
            )
        )
        base_findings.extend(snap.schema_gate_error_findings)
        return {
            "phase_id": _safe_label(phase_id),
            "status": None,
            "release_tier": None,
            "dag_valid": dag_valid,
            "record_valid": False,
            "direct_mandatory": [],
            "direct_optional": [],
            "direct_blockers": [],
            "blocked_by_historical_direct": [],
            "transitive_historical_ancestors": [],
            "invalid_mandatory_ancestors": [],
            "unverified_mandatory_ancestors": [],
            "mandatory_integrity_valid": False,
            "mandatory_integrity_state": "unverified",
            "historical_warning": False,
            "ancestry_verification": "unknown",
            "evidence_verified_flags": {},
            "dependencies_satisfied": False,
            "eligible_to_start": False,
            "advisory_only": True,
            "authorized": False,
            "source_mode": snap.source_mode,
            "schema_state": snap.schema_state,
            "cross_refs_checked": snap.cross_refs_checked,
            "cross_ref_valid": snap.cross_ref_valid,
            "cross_ref_state": snap.cross_ref_state,
            "findings": _dedup_sort_findings(base_findings + dag_result["findings"]),
        }

    rel = snap.rel_paths[phase_id]
    status = snap.status_map[phase_id]
    tier = snap.tier_map[phase_id]
    direct_mandatory = list(snap.raw_mandatory[phase_id])
    direct_optional = list(snap.raw_optional[phase_id])

    # Phase-specific findings + schema gate errors + structural errors affecting DAG.
    base_findings.extend(snap.phase_findings.get(phase_id, ()))
    base_findings.extend(snap.schema_gate_error_findings)
    if not dag_valid:
        for df in dag_result["findings"]:
            if df["severity"] == "ERROR":
                base_findings.append(df)

    # Operational target validity (status + tier + schema + ambiguity + cross-ref).
    record_valid = snap.status_valid_map[phase_id] and snap.tier_valid_map[phase_id]
    target_op_invalid = False
    if snap.is_operational:
        if snap.schema_state != "verified":
            record_valid = False
        target_errs = snap.phase_integrity_errors.get(phase_id, ())
        if target_errs:
            record_valid = False
            if any(f.get("code") not in _UNVERIFIED_XREF_CODES for f in target_errs):
                target_op_invalid = True
            base_findings.extend(target_errs)

    # Direct mandatory dependency evaluation (strictly direct blockers preserved).
    direct_blockers: set[str] = set()
    blocked_hist_direct: set[str] = set()
    evidence_verified_flags: dict[str, bool | None] = {}

    for dep in direct_mandatory:
        if dep not in snap.nodes:
            direct_blockers.add(dep)
            continue

        dep_status = snap.status_map[dep]

        if dep_status == "historically_reported_completed":
            direct_blockers.add(dep)
            blocked_hist_direct.add(dep)
            ev_flag = _historical_evidence_verified(snap.nodes[dep])
            evidence_verified_flags[dep] = ev_flag
            flag_note = (
                " (evidence_verified=false)"
                if ev_flag is False
                else ""
            )
            base_findings.append(
                _finding(
                    "WARNING",
                    _CAT_HISTORICAL,
                    "HISTORICAL_DIRECT_DEPENDENCY",
                    rel,
                    f"Phase {phase_id!r} has direct mandatory dependency {dep!r} with status 'historically_reported_completed'{flag_note}; does not satisfy verified completion under OD-1 Option A.",
                )
            )
            continue

        if dep_status != "completed":
            direct_blockers.add(dep)
            continue

        # Operational checks on raw `completed` direct mandatory dependency.
        if snap.is_operational:
            dep_ok = snap.schema_state == "verified"
            dep_errs = snap.phase_integrity_errors.get(dep, ())
            if dep_errs:
                dep_ok = False
                base_findings.extend(dep_errs)
            if not dep_ok:
                direct_blockers.add(dep)

    # Transitive mandatory ancestor analysis (historical + B2-01 operational integrity).
    ancestors = dag_result["mandatory_ancestors_map"].get(phase_id, [])
    invalid_mand_ancestors: set[str] = set()
    unverified_mand_ancestors: set[str] = set()
    schema_ok = (not snap.is_operational) or (snap.schema_state == "verified")

    for anc in ancestors:
        if anc not in snap.nodes:
            unverified_mand_ancestors.add(anc)
            continue
        if snap.is_operational:
            anc_errs = snap.phase_integrity_errors.get(anc, ())
            if anc_errs:
                has_actual_invalid = any(
                    f.get("code") not in _UNVERIFIED_XREF_CODES for f in anc_errs
                )
                has_unverified_only = any(
                    f.get("code") in _UNVERIFIED_XREF_CODES for f in anc_errs
                )
                if has_actual_invalid:
                    invalid_mand_ancestors.add(anc)
                if has_unverified_only:
                    unverified_mand_ancestors.add(anc)
                base_findings.extend(anc_errs)
            if not schema_ok or not snap.cross_refs_checked:
                unverified_mand_ancestors.add(anc)

    sorted_invalid_anc = sorted(invalid_mand_ancestors)
    sorted_unverified_anc = sorted(unverified_mand_ancestors)

    if sorted_invalid_anc:
        base_findings.append(
            _finding(
                "ERROR",
                _CAT_READINESS,
                "MANDATORY_ANCESTOR_INTEGRITY_ERROR",
                rel,
                f"Phase {phase_id!r} has mandatory ancestor(s) failing operational integrity checks: {', '.join(sorted_invalid_anc)}.",
            )
        )
    if sorted_unverified_anc:
        base_findings.append(
            _finding(
                "ERROR",
                _CAT_READINESS,
                "MANDATORY_ANCESTOR_INTEGRITY_UNVERIFIED",
                rel,
                f"Phase {phase_id!r} has mandatory ancestor(s) without verified operational checks: {', '.join(sorted_unverified_anc)}.",
            )
        )

    hist_ancestors = sorted(
        anc
        for anc in ancestors
        if snap.status_map.get(anc) == "historically_reported_completed"
    )
    for anc in hist_ancestors:
        ev_flag = _historical_evidence_verified(snap.nodes[anc])
        evidence_verified_flags[anc] = ev_flag
        if anc not in blocked_hist_direct:
            flag_note = (
                " (evidence_verified=false)"
                if ev_flag is False
                else ""
            )
            base_findings.append(
                _finding(
                    "WARNING",
                    _CAT_HISTORICAL,
                    "HISTORICAL_UNVERIFIED_ANCESTOR",
                    rel,
                    f"Phase {phase_id!r} has transitive mandatory ancestor {anc!r} with status 'historically_reported_completed'{flag_note}; prior completion claim remains unverified.",
                )
            )

    # Global cross-ref errors outside single-phase attribution fail closed on eligibility.
    global_xref_block = snap.is_operational and bool(snap.global_cross_ref_errors)
    global_xref_invalid = snap.is_operational and any(
        f.get("code") not in _UNVERIFIED_XREF_CODES for f in snap.global_cross_ref_errors
    )
    if global_xref_block:
        base_findings.extend(snap.global_cross_ref_errors)

    historical_warning = bool(blocked_hist_direct or hist_ancestors)
    mandatory_integrity_valid = (
        dag_valid
        and schema_ok
        and (not target_op_invalid)
        and (not sorted_invalid_anc)
        and (not sorted_unverified_anc)
        and (not global_xref_block)
    )

    if sorted_invalid_anc or target_op_invalid or global_xref_invalid:
        mandatory_integrity_state = "invalid"
    elif (
        not dag_valid
        or not schema_ok
        or sorted_unverified_anc
        or global_xref_block
        or (snap.is_operational and not snap.cross_refs_checked)
    ):
        mandatory_integrity_state = "unverified"
    elif historical_warning:
        mandatory_integrity_state = "historical_unverified"
    else:
        mandatory_integrity_state = "verified"

    if (
        not dag_valid
        or not schema_ok
        or sorted_invalid_anc
        or sorted_unverified_anc
        or global_xref_block
        or any(a not in snap.nodes or snap.status_map.get(a) is None for a in ancestors)
    ):
        ancestry_verification = "unknown"
    elif historical_warning:
        ancestry_verification = "historical_unverified"
    else:
        ancestry_verification = "fully_verified"

    sorted_blockers = sorted(direct_blockers)
    sorted_hist_direct = sorted(blocked_hist_direct)

    dependencies_satisfied = (
        dag_valid
        and schema_ok
        and (len(sorted_blockers) == 0)
        and (not sorted_invalid_anc)
        and (not sorted_unverified_anc)
    )

    eligible_to_start = (
        dag_valid
        and record_valid
        and schema_ok
        and mandatory_integrity_valid
        and (not global_xref_block)
        and (status == "planned")
        and dependencies_satisfied
    )

    return {
        "phase_id": phase_id,
        "status": status,
        "release_tier": tier,
        "dag_valid": dag_valid,
        "record_valid": record_valid,
        "direct_mandatory": direct_mandatory,
        "direct_optional": direct_optional,
        "direct_blockers": sorted_blockers,
        "blocked_by_historical_direct": sorted_hist_direct,
        "transitive_historical_ancestors": hist_ancestors,
        "invalid_mandatory_ancestors": sorted_invalid_anc,
        "unverified_mandatory_ancestors": sorted_unverified_anc,
        "mandatory_integrity_valid": mandatory_integrity_valid,
        "mandatory_integrity_state": mandatory_integrity_state,
        "historical_warning": historical_warning,
        "ancestry_verification": ancestry_verification,
        "evidence_verified_flags": {
            k: evidence_verified_flags[k] for k in sorted(evidence_verified_flags)
        },
        "dependencies_satisfied": dependencies_satisfied,
        "eligible_to_start": eligible_to_start,
        "advisory_only": True,
        "authorized": False,
        "source_mode": snap.source_mode,
        "schema_state": snap.schema_state,
        "cross_refs_checked": snap.cross_refs_checked,
        "cross_ref_valid": snap.cross_ref_valid,
        "cross_ref_state": snap.cross_ref_state,
        "findings": _dedup_sort_findings(base_findings),
    }


def evaluate_dag(source: Mapping[str, Any] | RecordIndex) -> dict[str, Any]:
    """Validate DAG topology, cycles, critical path, and mandatory ancestry.

    Accepts either a pure in-memory mapping ``phase_id -> phase_dict`` or an
    authoritative ``controller.cross_refs.RecordIndex``. Read-only and
    deterministic; never modifies inputs.
    """
    snap = _build_snapshot(source)
    return _analyze_dag(snap)


def evaluate_phase_readiness(
    phase_id: str,
    source: Mapping[str, Any] | RecordIndex,
) -> dict[str, Any]:
    """Evaluate advisory readiness for a single phase (never grants authorization).

    Separates structural graph validity, operational record validity, direct
    mandatory dependency satisfaction, transitive historical verification,
    eligibility to start, and execution authorization (always ``False``).
    """
    snap = _build_snapshot(source)
    dag_result = _analyze_dag(snap)
    return _evaluate_phase_from_snapshot(phase_id, snap, dag_result)


def list_next_phases(
    source: Mapping[str, Any] | RecordIndex,
    *,
    tier: str | None = None,
    include_deferred: bool = False,
) -> dict[str, Any]:
    """List deterministically ordered eligible, deferred-advisory, and blocked phases.

    Eligible phases are strictly ``planned``, structurally/operationally valid,
    and dependency-satisfied, ordered by ``(TIER_PRIORITY[tier], phase_id)``.
    ``deferred`` phases never enter ``eligible``; when ``include_deferred=True``
    they are returned separately in ``deferred_advisory``.

    Raises ``ValueError`` for an unsupported ``tier`` filter.
    """
    if tier is not None:
        if not isinstance(tier, str) or tier not in TIER_PRIORITY:
            raise ValueError(
                f"Unsupported release tier {tier!r} (expected one of {sorted(TIER_PRIORITY)})."
            )

    snap = _build_snapshot(source)
    dag_result = _analyze_dag(snap)

    eligible: list[dict[str, Any]] = []
    deferred_advisory: list[dict[str, Any]] = []
    blocked: list[dict[str, Any]] = []
    all_findings: list[dict[str, str]] = list(dag_result["findings"])
    any_hist_warning = False

    def _summary(res: dict[str, Any]) -> dict[str, Any]:
        pid = res["phase_id"]
        rtier = res["release_tier"]
        prio = TIER_PRIORITY[rtier] if isinstance(rtier, str) and rtier in TIER_PRIORITY else 99
        return {
            "phase_id": pid,
            "title": snap.title_map.get(pid, pid),
            "status": res["status"],
            "release_tier": rtier,
            "tier_priority": prio,
            "direct_mandatory": list(res["direct_mandatory"]),
            "direct_blockers": list(res["direct_blockers"]),
            "blocked_by_historical_direct": list(res["blocked_by_historical_direct"]),
            "transitive_historical_ancestors": list(res["transitive_historical_ancestors"]),
            "invalid_mandatory_ancestors": list(res["invalid_mandatory_ancestors"]),
            "unverified_mandatory_ancestors": list(res["unverified_mandatory_ancestors"]),
            "mandatory_integrity_valid": res["mandatory_integrity_valid"],
            "mandatory_integrity_state": res["mandatory_integrity_state"],
            "historical_warning": res["historical_warning"],
            "ancestry_verification": res["ancestry_verification"],
            "advisory_only": True,
            "authorized": False,
        }

    for pid in snap.valid_ids:
        res = _evaluate_phase_from_snapshot(pid, snap, dag_result)
        all_findings.extend(res["findings"])
        if res["historical_warning"]:
            any_hist_warning = True

        if tier is not None and res["release_tier"] != tier:
            continue

        if res["eligible_to_start"]:
            eligible.append(_summary(res))
        elif res["status"] == "deferred":
            if include_deferred:
                deferred_advisory.append(_summary(res))
        elif res["status"] == "planned" and (
            not res["dependencies_satisfied"]
            or not res["record_valid"]
            or not res["dag_valid"]
            or not res["mandatory_integrity_valid"]
        ):
            blocked.append(_summary(res))

    sort_key = lambda item: (item["tier_priority"], item["phase_id"])
    eligible.sort(key=sort_key)
    deferred_advisory.sort(key=sort_key)
    blocked.sort(key=sort_key)

    return {
        "dag_valid": bool(dag_result["valid"]),
        "eligible": eligible,
        "deferred_advisory": deferred_advisory,
        "blocked": blocked,
        "historical_warning": any_hist_warning,
        "advisory_only": True,
        "authorized": False,
        "source_mode": snap.source_mode,
        "schema_state": snap.schema_state,
        "cross_refs_checked": snap.cross_refs_checked,
        "cross_ref_valid": snap.cross_ref_valid,
        "cross_ref_state": snap.cross_ref_state,
        "findings": _dedup_sort_findings(all_findings),
    }


__all__ = [
    "TIER_PRIORITY",
    "VALID_PHASE_STATUSES",
    "evaluate_dag",
    "evaluate_phase_readiness",
    "list_next_phases",
]
