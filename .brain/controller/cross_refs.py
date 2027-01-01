"""Cross-record referential integrity engine for MARCUS-1 governance records.

Two-pass, offline, read-only, deterministic validator operating across all
eight approved record types (`phase`, `experiment`, `dataset`, `model`,
`evidence`, `review`, `decision`, `checkpoint`).

Architecture & governance alignment:
- Prescribed by frozen SPEC-001 v1.0.0 (Sec. 11, 16): Complete foreign-key
  validation across all 8 schemas, acyclic model lineage and decision
  supersession, completion proofs (`verified` + associated `EV-*`, `pass` +
  independent `REV-*`), and safe containment of `.brain/failures/` references.
- Owner-approved extensions (`TASK-002C-1`, 2027-01-01 — pending future
  specification reconciliation; frozen SPEC-001 is unmodified):
  * Decision 1: Completed `experiment.evidence_ids` require `verified` evidence.
  * Decision 2: `invalid` `EXP-*` cannot qualify in `model.evaluation_refs`,
    while remaining permitted in `model.training_history` (historical lineage).
  * Decision 3: Context-sensitive references (mandatory/wrong-type/duplicate/
    ambiguous/missing-task-in-phase -> `ERROR`; omitted optional -> allowed;
    advisory `evidence.associated_refs` to an unpopulated type -> `WARNING`
    registered in `INCOMPLETE_WARNING_CODES`).
  * Decision 4: Does not modify `validate_governance.py` (`L843`/`L1258`
    maintenance deferred to `TASK-002D`); avoids those defects independently.
  * Decision 5: Enforces current `evidence.schema.json` patterns verbatim
    (`UD-###` and letter-suffixed `TASK-###[A-Z]` remain unsupported).

Reuses `controller.paths` (discovery, containment, template exclusion) and
`controller.schema_loading` (strict UTF-8 JSON parsing with duplicate-key and
NaN/Infinity rejection). Performs no writes, network calls, Git commands,
SHA-256 artifact hashing, retention checks, or torch/CUDA imports.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from jsonschema import Draft202012Validator, FormatChecker

from controller.paths import (
    OPERATIONAL_RECORD_DIRS,
    PathSafetyError,
    list_record_files,
    resolve_safe,
)
from controller.schema_loading import (
    IDENTITY_ERROR_CODES,
    SCHEMA_NAMES,
    STRUCTURAL_ERROR_CODES,
    SchemaValidationError,
    compile_schema_validators,
    json_strict_equal,
    load_json_strict,
    load_schemas,
    validate_record_with_validator,
    validate_schema_metaschema,
    validate_schema_refs_offline,
)

_BRAIN_DIR = Path(__file__).resolve().parents[1]

# Machine-readable registry of WARNING codes indicating incomplete validation.
INCOMPLETE_WARNING_CODES: frozenset[str] = frozenset({"UNPOPULATED_TARGET_TYPE"})

# Verbatim pattern from `.brain/schemas/evidence.schema.json` (`associated_refs`).
_EVIDENCE_ASSOC_RE = re.compile(
    r"^(P[0-9]{2,3}|TASK-[0-9]{3,}(-R[0-9]+)?|EXP-[0-9]{3,}(-[A-Za-z0-9]+)?"
    r"|DS-[A-Z0-9][A-Z0-9_-]*|MDL-[A-Z0-9][A-Z0-9_-]*"
    r"|REV-[0-9]{3,}(-[A-Za-z0-9]+)?|ADR-[0-9]{3,}"
    r"|CKPT-[A-Za-z0-9][A-Za-z0-9_-]*)$"
)
_PHASE_ID_RE = re.compile(r"^P[0-9]{2,3}$")
_EVAL_REF_RE = re.compile(r"^(EV|EXP)-[0-9]{3,}(-[A-Za-z0-9]+)?$")

_ASSOC_PREFIX_TO_TYPE: tuple[tuple[str, str], ...] = (
    ("EXP-", "experiment"),
    ("DS-", "dataset"),
    ("MDL-", "model"),
    ("REV-", "review"),
    ("ADR-", "decision"),
    ("CKPT-", "checkpoint"),
    ("P", "phase"),
)

_UNVERIFIED_MSG = "verification_status={status!r} (must be 'verified')"
_FINDING_CATEGORY = "cross_references"
_PATH_CATEGORY = "path_safety"


def _make_finding(
    severity: str,
    category: str,
    code: str,
    path: str,
    message: str,
) -> dict[str, str]:
    """Build a structured finding compatible with `validate_governance.Finding`."""
    return {
        "severity": severity,
        "category": category,
        "code": code,
        "path": path,
        "message": message,
    }


def _sort_findings(findings: list[dict[str, str]]) -> list[dict[str, str]]:
    """Return findings in deterministic canonical order."""
    return sorted(
        findings,
        key=lambda f: (
            f["severity"],
            f["category"],
            f["code"],
            f["path"],
            f["message"],
        ),
    )


def _is_non_blank_str(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


def _target_type_for_assoc_ref(ref: str) -> str | None:
    """Map a schema-valid `associated_refs` identifier to its target record type."""
    if ref.startswith("TASK-"):
        return "task"
    for prefix, rtype in _ASSOC_PREFIX_TO_TYPE:
        if ref.startswith(prefix):
            return rtype
    return None


@dataclass(frozen=True)
class RecordEntry:
    """Immutable index entry for one discovered operational JSON record."""

    record_type: str
    record_id: str
    rel_path: str
    data: dict[str, Any]


@dataclass
class RecordIndex:
    """Pass-1 index across all 8 record types without overwriting duplicates.

    Attributes:
        by_type: `record_type -> record_id -> sorted list[RecordEntry]`.
        task_owners: Precomputed `task_id -> sorted unique phase_ids`.
        duplicate_keys: Set of `(record_type, record_id)` having >1 file.
        load_errors: Structured findings raised during discovery/parsing/indexing.
    """

    by_type: dict[str, dict[str, list[RecordEntry]]] = field(
        default_factory=lambda: {rtype: {} for rtype in OPERATIONAL_RECORD_DIRS}
    )
    task_owners: dict[str, list[str]] = field(default_factory=dict)
    duplicate_keys: set[tuple[str, str]] = field(default_factory=set)
    load_errors: list[dict[str, str]] = field(default_factory=list)
    repo_root: Path | None = None
    schema_set_complete: bool = False
    schema_checked: bool = False
    schema_validity: dict[str, bool] = field(default_factory=dict)
    structural_validity: dict[str, bool] = field(default_factory=dict)
    identity_validity: dict[str, bool] = field(default_factory=dict)
    operational_validity: dict[str, bool] = field(default_factory=dict)
    schema_error_counts: dict[str, int] = field(default_factory=dict)
    _id_to_types: dict[str, list[str]] = field(default_factory=dict, repr=False)

    def resolve(self, record_type: str, record_id: str) -> tuple[RecordEntry | None, str]:
        """Resolve `(record_type, record_id)` to `(entry, status)`.

        Status is one of `"ok"`, `"missing"`, or `"ambiguous"`.
        """
        if not isinstance(record_type, str) or not isinstance(record_id, str):
            return None, "missing"
        entries = self.by_type.get(record_type, {}).get(record_id)
        if not entries:
            return None, "missing"
        if len(entries) == 1:
            return entries[0], "ok"
        return None, "ambiguous"


def _relative_posix(repo_root: Path, file_path: Path) -> str:
    try:
        return file_path.resolve().relative_to(repo_root.resolve()).as_posix()
    except ValueError:
        return file_path.as_posix()


def _resolve_authoritative_schema_root(root: Path) -> Path | None:
    """Locate the trusted local authoritative schema directory root."""
    if (root / ".brain" / "schemas").is_dir():
        return root
    if (_BRAIN_DIR / "schemas").is_dir():
        return _BRAIN_DIR.parent
    return None


def _compile_validators(
    root: Path,
    schemas: dict[str, dict[str, Any]] | None,
    load_errors: list[dict[str, str]],
) -> tuple[dict[str, Any], dict[str, dict[str, Any]], bool]:
    """Load/validate required schemas offline and compile one validator per type.

    Returns `(compiled_validators, usable_schemas, schema_set_complete)`.

    Trust boundary (AUDIT-05):
    - Syntactic Draft 2020-12 validity alone does not establish authoritative
      MARCUS-1 contract equivalence. Caller-supplied schemas are verified
      strictly (`json_strict_equal`) against the independently loaded trusted
      local project schemas (loaded at most once per call).
    - Local comparison proves consistency with the local repository definitions;
      cryptographic provenance of those files on disk is outside this increment.
    - Never silently replaces an explicitly supplied invalid, partial, or
      mismatched `schemas` dict with bundled repository schemas.

    Defensive key handling (AUDIT-06):
    - Validates every supplied mapping key before sorting, set operations, or
      path construction; emits `INVALID_SCHEMA_KEY` / `UNSUPPORTED_SCHEMA_TYPE`
      at `.brain/schemas` without leaking arbitrary key representations.
    """
    required_set = set(SCHEMA_NAMES)
    schema_root = _resolve_authoritative_schema_root(root)

    if schemas is not None:
        if not isinstance(schemas, dict):
            load_errors.append(
                _make_finding("ERROR", "schemas", "INVALID_SCHEMA_TYPE", ".brain/schemas", "Supplied schemas must be a dict.")
            )
            return {}, {}, False

        supported_candidates: dict[str, Any] = {}
        has_invalid = False
        for key, value in schemas.items():
            if not isinstance(key, str):
                has_invalid = True
                load_errors.append(
                    _make_finding(
                        "ERROR",
                        "schemas",
                        "INVALID_SCHEMA_KEY",
                        ".brain/schemas",
                        f"Schema mapping key must be a string, got {type(key).__name__}.",
                    )
                )
                continue
            if not key.strip():
                has_invalid = True
                load_errors.append(
                    _make_finding(
                        "ERROR",
                        "schemas",
                        "INVALID_SCHEMA_KEY",
                        ".brain/schemas",
                        "Schema mapping key must be a non-blank string.",
                    )
                )
                continue
            if key not in required_set:
                has_invalid = True
                load_errors.append(
                    _make_finding(
                        "ERROR",
                        "schemas",
                        "UNSUPPORTED_SCHEMA_TYPE",
                        ".brain/schemas",
                        "Unsupported supplied schema key (not in required schema set).",
                    )
                )
                continue
            supported_candidates[key] = value

        missing = sorted(required_set - set(supported_candidates.keys()))
        for name in missing:
            load_errors.append(
                _make_finding(
                    "ERROR",
                    "schemas",
                    "MISSING_SCHEMA",
                    f".brain/schemas/{name}.schema.json",
                    f"Required schema {name!r} is missing from supplied schema set.",
                )
            )

        auth_schemas: dict[str, dict[str, Any]] | None = None
        if schema_root is None:
            has_invalid = True
            load_errors.append(
                _make_finding(
                    "ERROR",
                    "schemas",
                    "AUTHORITATIVE_SCHEMA_UNAVAILABLE",
                    ".brain/schemas",
                    "Trusted local authoritative schema directory is unavailable.",
                )
            )
        else:
            try:
                loaded_auth = load_schemas(schema_root)
            except SchemaValidationError as exc:
                has_invalid = True
                load_errors.append(
                    _make_finding(
                        "ERROR",
                        "schemas",
                        "AUTHORITATIVE_SCHEMA_UNAVAILABLE",
                        ".brain/schemas",
                        f"Authoritative schemas could not be loaded ({exc.code}): {exc}",
                    )
                )
            else:
                if not required_set <= set(loaded_auth.keys()):
                    has_invalid = True
                    load_errors.append(
                        _make_finding(
                            "ERROR",
                            "schemas",
                            "AUTHORITATIVE_SCHEMA_UNAVAILABLE",
                            ".brain/schemas",
                            "Loaded authoritative schema set is incomplete.",
                        )
                    )
                else:
                    auth_schemas = loaded_auth

        fmt_checker = FormatChecker()
        compiled: dict[str, Any] = {}
        usable: dict[str, dict[str, Any]] = {}
        for name in sorted(supported_candidates.keys()):
            candidate = supported_candidates[name]
            rel = f".brain/schemas/{name}.schema.json"
            if not isinstance(candidate, dict):
                has_invalid = True
                load_errors.append(
                    _make_finding(
                        "ERROR",
                        "schemas",
                        "INVALID_SCHEMA_TYPE",
                        rel,
                        f"Schema root must be a JSON object: {rel}",
                    )
                )
                continue
            try:
                validate_schema_refs_offline(candidate, rel)
            except SchemaValidationError as exc:
                has_invalid = True
                load_errors.append(
                    _make_finding("ERROR", "schemas", exc.code, exc.path or rel, str(exc))
                )
                continue

            if auth_schemas is not None:
                if json_strict_equal(candidate, auth_schemas[name]):
                    compiled[name] = Draft202012Validator(auth_schemas[name], format_checker=fmt_checker)
                    usable[name] = auth_schemas[name]
                    continue
                try:
                    validate_schema_metaschema(candidate, rel)
                except SchemaValidationError as exc:
                    has_invalid = True
                    load_errors.append(
                        _make_finding("ERROR", "schemas", exc.code, exc.path or rel, str(exc))
                    )
                    continue
                has_invalid = True
                load_errors.append(
                    _make_finding(
                        "ERROR",
                        "schemas",
                        "SCHEMA_CONTRACT_MISMATCH",
                        rel,
                        f"Supplied schema {name!r} does not match the authoritative MARCUS-1 contract.",
                    )
                )
                continue

            # Authoritative schemas unavailable: still diagnose malformed supplied schemas offline.
            try:
                validate_schema_metaschema(candidate, rel)
            except SchemaValidationError as exc:
                load_errors.append(
                    _make_finding("ERROR", "schemas", exc.code, exc.path or rel, str(exc))
                )

        complete = (
            (not missing)
            and (not has_invalid)
            and (auth_schemas is not None)
            and (required_set <= set(compiled.keys()))
        )
        return compiled, usable, complete

    if schema_root is None:
        load_errors.append(
            _make_finding("ERROR", "schemas", "MISSING_SCHEMA", ".brain/schemas", "No required schema directory available.")
        )
        return {}, {}, False
    try:
        loaded = load_schemas(schema_root)
    except SchemaValidationError as exc:
        load_errors.append(
            _make_finding("ERROR", "schemas", exc.code, exc.path or ".brain/schemas", str(exc))
        )
        return {}, {}, False

    missing = sorted(required_set - set(loaded.keys()))
    for name in missing:
        load_errors.append(
            _make_finding("ERROR", "schemas", "MISSING_SCHEMA", f".brain/schemas/{name}.schema.json", f"Required schema {name!r} missing.")
        )
    try:
        compiled = compile_schema_validators(loaded)
    except SchemaValidationError as exc:
        load_errors.append(
            _make_finding("ERROR", "schemas", exc.code, exc.path or ".brain/schemas", str(exc))
        )
        return {}, {}, False
    complete = (not missing) and (required_set <= set(compiled.keys()))
    return compiled, loaded, complete


def build_record_index(
    repo_root: Path,
    *,
    schemas: dict[str, dict[str, Any]] | None = None,
    check_schema: bool = True,
) -> RecordIndex:
    """Pass 1: Deterministically discover, strictly parse, and index all 8 types.

    Reuses `controller.paths.list_record_files()` and the shared validation
    kernel in `controller.schema_loading` (`compile_schema_validators` +
    `validate_record_with_validator`), loaded at most once per call. Tracks
    structural validity, filename identity, and operational validity per file.
    """
    root = Path(repo_root).resolve()
    index = RecordIndex(repo_root=root)
    load_errors: list[dict[str, str]] = []
    task_owner_sets: dict[str, set[str]] = {}
    id_type_sets: dict[str, set[str]] = {}

    compiled_map: dict[str, Any] = {}
    loaded_schemas: dict[str, dict[str, Any]] = {}
    if check_schema:
        compiled_map, loaded_schemas, set_complete = _compile_validators(root, schemas, load_errors)
        index.schema_set_complete = set_complete
        index.schema_checked = set_complete

    for rtype in sorted(OPERATIONAL_RECORD_DIRS):
        try:
            files = list_record_files(root, rtype)
        except PathSafetyError as exc:
            load_errors.append(
                _make_finding(
                    "ERROR",
                    _PATH_CATEGORY,
                    exc.code,
                    f".brain/{OPERATIONAL_RECORD_DIRS[rtype]}",
                    str(exc),
                )
            )
            continue

        for fpath in files:
            rel = _relative_posix(root, fpath)
            try:
                data = load_json_strict(fpath)
            except UnicodeDecodeError as exc:
                load_errors.append(
                    _make_finding("ERROR", "schemas", "MALFORMED_JSON", rel, f"Invalid UTF-8: {exc}")
                )
                continue
            except json.JSONDecodeError as exc:
                load_errors.append(
                    _make_finding("ERROR", "schemas", "MALFORMED_JSON", rel, f"Invalid JSON: {exc}")
                )
                continue
            except ValueError as exc:
                msg = str(exc)
                code = "DUPLICATE_JSON_KEY" if "Duplicate JSON key" in msg else "MALFORMED_JSON"
                load_errors.append(_make_finding("ERROR", "schemas", code, rel, msg))
                continue
            except OSError as exc:
                load_errors.append(
                    _make_finding("ERROR", "structure", "UNREADABLE_RECORD", rel, f"Cannot read file: {exc}")
                )
                continue

            if not isinstance(data, dict):
                load_errors.append(
                    _make_finding(
                        "ERROR",
                        "schemas",
                        "INVALID_RECORD_TYPE",
                        rel,
                        f"Record root must be a JSON object, got {type(data).__name__}.",
                    )
                )
                continue

            declared_type = data.get("record_type")
            if declared_type != rtype:
                load_errors.append(
                    _make_finding(
                        "ERROR",
                        "schemas",
                        "RECORD_TYPE_MISMATCH",
                        rel,
                        f"Expected record_type {rtype!r} for directory .brain/{OPERATIONAL_RECORD_DIRS[rtype]}/, got {declared_type!r}.",
                    )
                )
                continue

            rec_id = data.get("id")
            if not _is_non_blank_str(rec_id):
                load_errors.append(
                    _make_finding(
                        "ERROR",
                        "schemas",
                        "INVALID_RECORD_ID",
                        rel,
                        f"Record is missing a valid non-blank string 'id' (got {rec_id!r}).",
                    )
                )
                continue

            if fpath.stem != rec_id:
                load_errors.append(
                    _make_finding(
                        "ERROR",
                        "structure",
                        "FILENAME_ID_MISMATCH",
                        rel,
                        f"Filename stem {fpath.stem!r} does not match internal id {rec_id!r}.",
                    )
                )

            entry = RecordEntry(
                record_type=rtype,
                record_id=rec_id,
                rel_path=rel,
                data=data,
            )
            bucket = index.by_type[rtype].setdefault(rec_id, [])
            bucket.append(entry)
            id_type_sets.setdefault(rec_id, set()).add(rtype)

            if compiled_map:
                validator = compiled_map.get(rtype)
                schema_obj = loaded_schemas.get(rtype)
                if validator is not None and isinstance(schema_obj, dict):
                    rec_findings = validate_record_with_validator(
                        data,
                        rtype,
                        schema_obj,
                        validator,
                        record_path=fpath,
                        repo_root=root,
                        allow_template=False,
                    )
                    err_findings = [f for f in rec_findings if f["severity"] == "ERROR"]
                    err_codes = {f["code"] for f in err_findings}
                    structural_ok = not bool(err_codes & STRUCTURAL_ERROR_CODES)
                    identity_ok = not bool(err_codes & IDENTITY_ERROR_CODES)
                    operational_ok = len(err_findings) == 0
                    index.structural_validity[rel] = structural_ok
                    index.schema_validity[rel] = structural_ok
                    index.identity_validity[rel] = identity_ok
                    index.operational_validity[rel] = operational_ok
                    index.schema_error_counts[rel] = len(err_findings)

            if rtype == "phase":
                tasks = data.get("tasks")
                if isinstance(tasks, list):
                    for task in tasks:
                        if isinstance(task, dict):
                            tid = task.get("task_id")
                            if _is_non_blank_str(tid):
                                task_owner_sets.setdefault(tid, set()).add(rec_id)

    # Sort buckets deterministically and populate duplicate / reverse indices.
    for rtype in sorted(index.by_type):
        sorted_bucket_map: dict[str, list[RecordEntry]] = {}
        for rid in sorted(index.by_type[rtype]):
            entries = sorted(index.by_type[rtype][rid], key=lambda e: e.rel_path)
            sorted_bucket_map[rid] = entries
            if len(entries) > 1:
                index.duplicate_keys.add((rtype, rid))
        index.by_type[rtype] = sorted_bucket_map

    index.task_owners = {
        tid: sorted(owners) for tid, owners in sorted(task_owner_sets.items())
    }
    index._id_to_types = {
        rid: sorted(types) for rid, types in sorted(id_type_sets.items())
    }
    index.load_errors = _sort_findings(load_errors)
    return index


def _other_types_for_id(index: RecordIndex, expected_type: str, ref_id: str) -> list[str]:
    return [t for t in index._id_to_types.get(ref_id, ()) if t != expected_type]


def _check_fk(
    index: RecordIndex,
    findings: list[dict[str, str]],
    *,
    source_path: str,
    field_name: str,
    target_type: str,
    target_id: Any,
    missing_code: str,
) -> RecordEntry | None:
    """Resolve one foreign key and emit exact structured findings on failure."""
    if not _is_non_blank_str(target_id):
        findings.append(
            _make_finding(
                "ERROR",
                _FINDING_CATEGORY,
                "INVALID_REFERENCE_VALUE",
                source_path,
                f"Field {field_name} contains invalid reference value {target_id!r} (expected non-blank string).",
            )
        )
        return None

    entry, status = index.resolve(target_type, target_id)
    if status == "ok":
        return entry
    if status == "ambiguous":
        findings.append(
            _make_finding(
                "ERROR",
                _FINDING_CATEGORY,
                "AMBIGUOUS_REFERENCE",
                source_path,
                f"Field {field_name} references ambiguous duplicate {target_type} id {target_id!r}.",
            )
        )
        return None

    other_types = _other_types_for_id(index, target_type, target_id)
    if other_types:
        findings.append(
            _make_finding(
                "ERROR",
                _FINDING_CATEGORY,
                "WRONG_TARGET_TYPE",
                source_path,
                f"Field {field_name} references {target_id!r} expecting type {target_type!r}, but found type(s) {other_types}.",
            )
        )
        return None

    findings.append(
        _make_finding(
            "ERROR",
            _FINDING_CATEGORY,
            missing_code,
            source_path,
            f"Field {field_name} references nonexistent {target_type} id {target_id!r}.",
        )
    )
    return None


def _is_evidence_associated_with_phase(
    ev_data: dict[str, Any],
    phase_id: str,
    index: RecordIndex,
) -> bool:
    """Return True if evidence links directly or unambiguously to `phase_id`."""
    refs = ev_data.get("associated_refs")
    if not isinstance(refs, list):
        return False
    if any(isinstance(r, str) and r == phase_id for r in refs):
        return True

    for ref in refs:
        if not isinstance(ref, str):
            continue
        if ref.startswith("EXP-"):
            exp_entry, status = index.resolve("experiment", ref)
            if status == "ok" and exp_entry is not None and exp_entry.data.get("phase_id") == phase_id:
                return True
        elif ref.startswith("TASK-"):
            if index.task_owners.get(ref) == [phase_id]:
                return True
    return False


def _is_review_independent(review_data: dict[str, Any]) -> bool:
    ind = review_data.get("independent_review")
    return isinstance(ind, dict) and ind.get("is_independent") is True


def _check_target_schema_eligibility(
    index: RecordIndex,
    findings: list[dict[str, str]],
    *,
    source_path: str,
    field_name: str,
    target_entry: RecordEntry,
    role: str,
) -> bool:
    """Fail closed if a mandatory target fails structural, identity, or operational checks."""
    rel = target_entry.rel_path
    if not index.schema_checked or rel not in index.operational_validity:
        findings.append(
            _make_finding(
                "ERROR",
                _FINDING_CATEGORY,
                "SCHEMA_ELIGIBILITY_UNVERIFIED",
                source_path,
                f"Cannot verify structural/operational eligibility of {target_entry.record_type} {target_entry.record_id!r} cited at {field_name} ({role}).",
            )
        )
        return False
    if index.structural_validity.get(rel, index.schema_validity.get(rel)) is not True:
        ecount = index.schema_error_counts.get(rel)
        detail = f" ({ecount} error(s))" if ecount is not None else ""
        findings.append(
            _make_finding(
                "ERROR",
                _FINDING_CATEGORY,
                "SCHEMA_INVALID_TARGET",
                source_path,
                f"Field {field_name} references schema-invalid {target_entry.record_type} {target_entry.record_id!r} ({rel}) for {role}{detail}.",
            )
        )
        return False
    if index.identity_validity.get(rel) is not True:
        findings.append(
            _make_finding(
                "ERROR",
                _FINDING_CATEGORY,
                "INELIGIBLE_TARGET_IDENTITY",
                source_path,
                f"Field {field_name} references identity-mismatched {target_entry.record_type} {target_entry.record_id!r} ({rel}) for {role} (filename stem != id).",
            )
        )
        return False
    if index.operational_validity.get(rel) is not True:
        findings.append(
            _make_finding(
                "ERROR",
                _FINDING_CATEGORY,
                "INELIGIBLE_OPERATIONAL_TARGET",
                source_path,
                f"Field {field_name} references operationally ineligible {target_entry.record_type} {target_entry.record_id!r} ({rel}) for {role} (example ID, placeholder, or template leak).",
            )
        )
        return False
    return True


def _check_failure_report(
    findings: list[dict[str, str]],
    *,
    source_path: str,
    ref_value: Any,
    repo_root: Path | None,
    root_conflict: bool,
    required: bool,
) -> None:
    """Verify `failure_report_ref` stays strictly inside `<repo>/.brain/failures/`."""
    if ref_value is None:
        if required:
            findings.append(
                _make_finding(
                    "ERROR",
                    _FINDING_CATEGORY,
                    "FAILURE_REPORT_MISSING",
                    source_path,
                    "Missing required failure_report_ref under .brain/failures/.",
                )
            )
        return

    if not _is_non_blank_str(ref_value):
        findings.append(
            _make_finding(
                "ERROR",
                _FINDING_CATEGORY,
                "INVALID_REFERENCE_VALUE",
                source_path,
                f"Field failure_report_ref must be a non-blank string, got {ref_value!r}.",
            )
        )
        return

    if root_conflict:
        return

    if repo_root is None:
        findings.append(
            _make_finding(
                "ERROR",
                _FINDING_CATEGORY,
                "FAILURE_REPORT_UNVERIFIABLE",
                source_path,
                f"Incomplete check: repository root unavailable to verify failure_report_ref {ref_value!r} under .brain/failures/.",
            )
        )
        return

    root = Path(repo_root).resolve()
    try:
        resolved = resolve_safe(root, ref_value, must_exist=False)
    except PathSafetyError as exc:
        findings.append(
            _make_finding(
                "ERROR",
                _PATH_CATEGORY,
                "PATH_TRAVERSAL_BLOCKED",
                source_path,
                f"Unsafe failure_report_ref {ref_value!r}: {exc}",
            )
        )
        return

    failures_root = (root / ".brain" / "failures").resolve(strict=False)
    if resolved == failures_root or not resolved.is_relative_to(failures_root):
        findings.append(
            _make_finding(
                "ERROR",
                _PATH_CATEGORY,
                "PATH_TRAVERSAL_BLOCKED",
                source_path,
                f"Field failure_report_ref {ref_value!r} must resolve strictly inside .brain/failures/.",
            )
        )
        return

    if not resolved.exists() or not resolved.is_file():
        findings.append(
            _make_finding(
                "ERROR",
                _FINDING_CATEGORY,
                "FAILURE_REPORT_MISSING",
                source_path,
                f"Failure report file not found: {ref_value!r}.",
            )
        )


def _find_cycles_iterative(adj: dict[str, set[str]]) -> list[list[str]]:
    """Detect directed cycle existence iteratively using 3-color DFS (no recursion).

    Guarantees:
    - Detects whether any directed cycle of length >= 2 exists (self-loops are
      checked separately as `MODEL_SELF_PARENT` / `DECISION_SELF_SUPERSESSION`).
    - Every returned cycle is a genuine directed witness containing no acyclic
      vertices (neither upstream predecessors nor downstream reachable nodes).
    - Witness order is deterministic (each rotated to its smallest node ID,
      deduplicated, and sorted lexicographically).
    - Does NOT guarantee exhaustive simple-cycle enumeration or full SCC member
      reporting in overlapping-cycle SCCs (finished `black` vertices are not
      re-explored).

    Complexity (`V` vertices, `E` edges, `W = sum(|C_i|)` materialized witness len):
    - Time: `O(V log V + E log V + W log W)` (vertex/adjacency sorting, DFS
      traversal, cycle slicing/canonicalization, and final witness sort;
      output-sensitive worst case `O(V * E)` if many back edges trigger long
      slices).
    - Auxiliary space: `O(V + E + W)`.
    """
    nodes = sorted(set(adj.keys()) | {v for nbrs in adj.values() for v in nbrs})
    # 0 = unvisited (white), 1 = active stack (gray), 2 = finished (black)
    state: dict[str, int] = {n: 0 for n in nodes}
    seen_cycles: set[tuple[str, ...]] = set()

    for start in nodes:
        if state[start] != 0:
            continue
        state[start] = 1
        path_stack: list[str] = [start]
        path_pos: dict[str, int] = {start: 0}
        frame_stack: list[tuple[str, Any]] = [(start, iter(sorted(adj.get(start, ()))))]

        while frame_stack:
            u, it = frame_stack[-1]
            try:
                v = next(it)
            except StopIteration:
                frame_stack.pop()
                path_stack.pop()
                del path_pos[u]
                state[u] = 2
                continue

            v_state = state.get(v, 0)
            if v_state == 0:
                state[v] = 1
                path_pos[v] = len(path_stack)
                path_stack.append(v)
                frame_stack.append((v, iter(sorted(adj.get(v, ())))))
            elif v_state == 1:
                cycle = path_stack[path_pos[v] :]
                if len(cycle) >= 2:
                    min_idx = min(range(len(cycle)), key=lambda i: cycle[i])
                    canonical = tuple(cycle[min_idx:] + cycle[:min_idx])
                    seen_cycles.add(canonical)

    return [list(c) for c in sorted(seen_cycles)]


def _iter_entries(index: RecordIndex, record_type: str) -> list[RecordEntry]:
    out: list[RecordEntry] = []
    for entries in index.by_type.get(record_type, {}).values():
        out.extend(entries)
    return sorted(out, key=lambda e: (e.record_id, e.rel_path))


def _validate_phase_entry(
    entry: RecordEntry,
    index: RecordIndex,
    findings: list[dict[str, str]],
) -> None:
    data = entry.data
    rel = entry.rel_path
    pid = entry.record_id
    status = data.get("status")

    for field_name, missing_code in (
        ("dependencies", "MISSING_DEPENDENCY"),
        ("optional_dependencies", "MISSING_OPTIONAL_DEPENDENCY"),
    ):
        if field_name not in data:
            continue
        deps = data.get(field_name)
        if not isinstance(deps, list):
            findings.append(
                _make_finding(
                    "ERROR",
                    _FINDING_CATEGORY,
                    "INVALID_REFERENCE_VALUE",
                    rel,
                    f"Field {field_name} must be a list of phase IDs, got {type(deps).__name__}.",
                )
            )
            continue
        for dep in deps:
            _check_fk(
                index,
                findings,
                source_path=rel,
                field_name=field_name,
                target_type="phase",
                target_id=dep,
                missing_code=missing_code,
            )

    if "evidence_ids" in data:
        ev_ids = data.get("evidence_ids")
        if not isinstance(ev_ids, list):
            findings.append(
                _make_finding(
                    "ERROR",
                    _FINDING_CATEGORY,
                    "INVALID_REFERENCE_VALUE",
                    rel,
                    f"Field evidence_ids must be a list, got {type(ev_ids).__name__}.",
                )
            )
        else:
            for eid in ev_ids:
                ev_entry = _check_fk(
                    index,
                    findings,
                    source_path=rel,
                    field_name="evidence_ids",
                    target_type="evidence",
                    target_id=eid,
                    missing_code="MISSING_EVIDENCE_REF",
                )
                if status == "completed" and ev_entry is not None:
                    _check_target_schema_eligibility(
                        index,
                        findings,
                        source_path=rel,
                        field_name="evidence_ids",
                        target_entry=ev_entry,
                        role="phase completion evidence",
                    )
                    ev_status = ev_entry.data.get("verification_status")
                    if ev_status != "verified":
                        findings.append(
                            _make_finding(
                                "ERROR",
                                _FINDING_CATEGORY,
                                "UNVERIFIED_COMPLETION_EVIDENCE",
                                rel,
                                f"Completed phase {pid} references evidence {eid!r} with {_UNVERIFIED_MSG.format(status=ev_status)}.",
                            )
                        )
                    if not _is_evidence_associated_with_phase(ev_entry.data, pid, index):
                        findings.append(
                            _make_finding(
                                "ERROR",
                                _FINDING_CATEGORY,
                                "UNRELATED_EVIDENCE_REF",
                                rel,
                                f"Completed phase {pid} references evidence {eid!r} not unambiguously associated with {pid}.",
                            )
                        )

    if "review_ids" in data:
        rev_ids = data.get("review_ids")
        if not isinstance(rev_ids, list):
            findings.append(
                _make_finding(
                    "ERROR",
                    _FINDING_CATEGORY,
                    "INVALID_REFERENCE_VALUE",
                    rel,
                    f"Field review_ids must be a list, got {type(rev_ids).__name__}.",
                )
            )
        else:
            for rid in rev_ids:
                rv_entry = _check_fk(
                    index,
                    findings,
                    source_path=rel,
                    field_name="review_ids",
                    target_type="review",
                    target_id=rid,
                    missing_code="MISSING_REVIEW_REF",
                )
                if status == "completed" and rv_entry is not None:
                    _check_target_schema_eligibility(
                        index,
                        findings,
                        source_path=rel,
                        field_name="review_ids",
                        target_entry=rv_entry,
                        role="phase completion review",
                    )
                    rv_data = rv_entry.data
                    rv_verdict = rv_data.get("verdict")
                    if rv_verdict != "pass":
                        findings.append(
                            _make_finding(
                                "ERROR",
                                _FINDING_CATEGORY,
                                "NON_PASSING_REVIEW_REF",
                                rel,
                                f"Completed phase {pid} references review {rid!r} with verdict={rv_verdict!r} (must be 'pass').",
                            )
                        )
                    if not _is_review_independent(rv_data):
                        findings.append(
                            _make_finding(
                                "ERROR",
                                _FINDING_CATEGORY,
                                "NON_INDEPENDENT_REVIEW_REF",
                                rel,
                                f"Completed phase {pid} references review {rid!r} with is_independent!=True.",
                            )
                        )
                    sup_ids = rv_data.get("supporting_evidence_ids")
                    if isinstance(sup_ids, list):
                        for eid in sup_ids:
                            if not _is_non_blank_str(eid):
                                continue
                            ev_entry, ev_res = index.resolve("evidence", eid)
                            if ev_res != "ok" or ev_entry is None:
                                continue
                            ev_status = ev_entry.data.get("verification_status")
                            # Corrects validate_governance.py L1258 inversion independently (Decision 4).
                            if rv_verdict == "pass" and ev_status != "verified":
                                findings.append(
                                    _make_finding(
                                        "ERROR",
                                        _FINDING_CATEGORY,
                                        "UNVERIFIED_REVIEW_EVIDENCE_REF",
                                        rel,
                                        f"Completed phase {pid} passing review {rid!r} cites supporting evidence {eid!r} with {_UNVERIFIED_MSG.format(status=ev_status)}.",
                                    )
                                )
                            if not _is_evidence_associated_with_phase(ev_entry.data, pid, index):
                                findings.append(
                                    _make_finding(
                                        "ERROR",
                                        _FINDING_CATEGORY,
                                        "UNRELATED_REVIEW_EVIDENCE_REF",
                                        rel,
                                        f"Completed phase {pid} review {rid!r} cites supporting evidence {eid!r} not associated with {pid}.",
                                    )
                                )


def _validate_experiment_entry(
    entry: RecordEntry,
    index: RecordIndex,
    findings: list[dict[str, str]],
    repo_root: Path | None,
    *,
    root_conflict: bool = False,
) -> None:
    data = entry.data
    rel = entry.rel_path
    exp_id = entry.record_id
    status = data.get("status")

    if "phase_id" in data:
        _check_fk(
            index,
            findings,
            source_path=rel,
            field_name="phase_id",
            target_type="phase",
            target_id=data.get("phase_id"),
            missing_code="MISSING_PHASE_REF",
        )

    if "dataset_refs" in data:
        ds_refs = data.get("dataset_refs")
        if not isinstance(ds_refs, list):
            findings.append(
                _make_finding(
                    "ERROR",
                    _FINDING_CATEGORY,
                    "INVALID_REFERENCE_VALUE",
                    rel,
                    f"Field dataset_refs must be a list, got {type(ds_refs).__name__}.",
                )
            )
        else:
            for idx_i, item in enumerate(ds_refs):
                if not isinstance(item, dict):
                    findings.append(
                        _make_finding(
                            "ERROR",
                            _FINDING_CATEGORY,
                            "INVALID_REFERENCE_VALUE",
                            rel,
                            f"Field dataset_refs[{idx_i}] must be an object, got {type(item).__name__}.",
                        )
                    )
                    continue
                _check_fk(
                    index,
                    findings,
                    source_path=rel,
                    field_name=f"dataset_refs[{idx_i}].dataset_id",
                    target_type="dataset",
                    target_id=item.get("dataset_id"),
                    missing_code="MISSING_DATASET_REF",
                )

    mc = data.get("model_config")
    if isinstance(mc, dict) and "model_id" in mc:
        _check_fk(
            index,
            findings,
            source_path=rel,
            field_name="model_config.model_id",
            target_type="model",
            target_id=mc.get("model_id"),
            missing_code="MISSING_MODEL_REF",
        )

    if "evidence_ids" in data:
        ev_ids = data.get("evidence_ids")
        if not isinstance(ev_ids, list):
            findings.append(
                _make_finding(
                    "ERROR",
                    _FINDING_CATEGORY,
                    "INVALID_REFERENCE_VALUE",
                    rel,
                    f"Field evidence_ids must be a list, got {type(ev_ids).__name__}.",
                )
            )
        else:
            for eid in ev_ids:
                ev_entry = _check_fk(
                    index,
                    findings,
                    source_path=rel,
                    field_name="evidence_ids",
                    target_type="evidence",
                    target_id=eid,
                    missing_code="MISSING_EVIDENCE_REF",
                )
                # Owner-approved Decision 1 (extension beyond SPEC-001).
                if status == "completed" and ev_entry is not None:
                    _check_target_schema_eligibility(
                        index,
                        findings,
                        source_path=rel,
                        field_name="evidence_ids",
                        target_entry=ev_entry,
                        role="completed experiment evidence",
                    )
                    ev_status = ev_entry.data.get("verification_status")
                    if ev_status != "verified":
                        findings.append(
                            _make_finding(
                                "ERROR",
                                _FINDING_CATEGORY,
                                "UNVERIFIED_COMPLETION_EVIDENCE",
                                rel,
                                f"Completed experiment {exp_id} references evidence {eid!r} with {_UNVERIFIED_MSG.format(status=ev_status)}.",
                            )
                        )

    if "checkpoint_ids" in data:
        ckpt_ids = data.get("checkpoint_ids")
        if not isinstance(ckpt_ids, list):
            findings.append(
                _make_finding(
                    "ERROR",
                    _FINDING_CATEGORY,
                    "INVALID_REFERENCE_VALUE",
                    rel,
                    f"Field checkpoint_ids must be a list, got {type(ckpt_ids).__name__}.",
                )
            )
        else:
            for cid in ckpt_ids:
                _check_fk(
                    index,
                    findings,
                    source_path=rel,
                    field_name="checkpoint_ids",
                    target_type="checkpoint",
                    target_id=cid,
                    missing_code="MISSING_CHECKPOINT_REF",
                )

    if status in ("failed", "invalid") or data.get("failure_report_ref") is not None:
        _check_failure_report(
            findings,
            source_path=rel,
            ref_value=data.get("failure_report_ref"),
            repo_root=repo_root,
            root_conflict=root_conflict,
            required=status in ("failed", "invalid"),
        )


def _validate_dataset_entry(
    entry: RecordEntry,
    index: RecordIndex,
    findings: list[dict[str, str]],
) -> None:
    data = entry.data
    rel = entry.rel_path

    if "evidence_ids" in data:
        ev_ids = data.get("evidence_ids")
        if not isinstance(ev_ids, list):
            findings.append(
                _make_finding(
                    "ERROR",
                    _FINDING_CATEGORY,
                    "INVALID_REFERENCE_VALUE",
                    rel,
                    f"Field evidence_ids must be a list, got {type(ev_ids).__name__}.",
                )
            )
        else:
            for eid in ev_ids:
                _check_fk(
                    index,
                    findings,
                    source_path=rel,
                    field_name="evidence_ids",
                    target_type="evidence",
                    target_id=eid,
                    missing_code="MISSING_EVIDENCE_REF",
                )

    if "contamination_checks" in data:
        checks = data.get("contamination_checks")
        if not isinstance(checks, list):
            findings.append(
                _make_finding(
                    "ERROR",
                    _FINDING_CATEGORY,
                    "INVALID_REFERENCE_VALUE",
                    rel,
                    f"Field contamination_checks must be a list, got {type(checks).__name__}.",
                )
            )
        else:
            for idx_i, item in enumerate(checks):
                if not isinstance(item, dict):
                    findings.append(
                        _make_finding(
                            "ERROR",
                            _FINDING_CATEGORY,
                            "INVALID_REFERENCE_VALUE",
                            rel,
                            f"Field contamination_checks[{idx_i}] must be an object, got {type(item).__name__}.",
                        )
                    )
                    continue
                if "evidence_id" in item:
                    _check_fk(
                        index,
                        findings,
                        source_path=rel,
                        field_name=f"contamination_checks[{idx_i}].evidence_id",
                        target_type="evidence",
                        target_id=item.get("evidence_id"),
                        missing_code="MISSING_EVIDENCE_REF",
                    )


def _validate_model_entry(
    entry: RecordEntry,
    index: RecordIndex,
    findings: list[dict[str, str]],
    model_adj: dict[str, set[str]],
) -> None:
    data = entry.data
    rel = entry.rel_path
    mid = entry.record_id
    status = data.get("status")

    if "parent_model_id" in data and data.get("parent_model_id") is not None:
        parent_id = data.get("parent_model_id")
        if not _is_non_blank_str(parent_id):
            findings.append(
                _make_finding(
                    "ERROR",
                    _FINDING_CATEGORY,
                    "INVALID_REFERENCE_VALUE",
                    rel,
                    f"Field parent_model_id must be a non-blank string or null, got {parent_id!r}.",
                )
            )
        elif parent_id == mid:
            findings.append(
                _make_finding(
                    "ERROR",
                    _FINDING_CATEGORY,
                    "MODEL_SELF_PARENT",
                    rel,
                    f"Model {mid!r} cannot declare itself as parent_model_id.",
                )
            )
        else:
            parent_entry = _check_fk(
                index,
                findings,
                source_path=rel,
                field_name="parent_model_id",
                target_type="model",
                target_id=parent_id,
                missing_code="MISSING_MODEL_REF",
            )
            if parent_entry is not None:
                model_adj.setdefault(mid, set()).add(parent_id)

    if "training_history" in data:
        hist = data.get("training_history")
        if not isinstance(hist, list):
            findings.append(
                _make_finding(
                    "ERROR",
                    _FINDING_CATEGORY,
                    "INVALID_REFERENCE_VALUE",
                    rel,
                    f"Field training_history must be a list, got {type(hist).__name__}.",
                )
            )
        else:
            for idx_i, item in enumerate(hist):
                if not isinstance(item, dict):
                    findings.append(
                        _make_finding(
                            "ERROR",
                            _FINDING_CATEGORY,
                            "INVALID_REFERENCE_VALUE",
                            rel,
                            f"Field training_history[{idx_i}] must be an object, got {type(item).__name__}.",
                        )
                    )
                    continue
                # Owner-approved Decision 2: historical provenance allows invalid EXP-*.
                _check_fk(
                    index,
                    findings,
                    source_path=rel,
                    field_name=f"training_history[{idx_i}].experiment_id",
                    target_type="experiment",
                    target_id=item.get("experiment_id"),
                    missing_code="MISSING_EXPERIMENT_REF",
                )
                if "checkpoint_id" in item and item.get("checkpoint_id") is not None:
                    _check_fk(
                        index,
                        findings,
                        source_path=rel,
                        field_name=f"training_history[{idx_i}].checkpoint_id",
                        target_type="checkpoint",
                        target_id=item.get("checkpoint_id"),
                        missing_code="MISSING_CHECKPOINT_REF",
                    )

    if "evaluation_refs" in data:
        eval_refs = data.get("evaluation_refs")
        if not isinstance(eval_refs, list):
            findings.append(
                _make_finding(
                    "ERROR",
                    _FINDING_CATEGORY,
                    "INVALID_REFERENCE_VALUE",
                    rel,
                    f"Field evaluation_refs must be a list, got {type(eval_refs).__name__}.",
                )
            )
        else:
            for idx_i, ref in enumerate(eval_refs):
                if not _is_non_blank_str(ref) or not _EVAL_REF_RE.match(ref):
                    findings.append(
                        _make_finding(
                            "ERROR",
                            _FINDING_CATEGORY,
                            "INVALID_REFERENCE_VALUE",
                            rel,
                            f"Field evaluation_refs[{idx_i}] has invalid evaluation reference {ref!r}.",
                        )
                    )
                    continue
                target_type = "evidence" if ref.startswith("EV-") else "experiment"
                target_entry = _check_fk(
                    index,
                    findings,
                    source_path=rel,
                    field_name=f"evaluation_refs[{idx_i}]",
                    target_type=target_type,
                    target_id=ref,
                    missing_code="MISSING_EVALUATION_REF",
                )
                if target_entry is not None:
                    _check_target_schema_eligibility(
                        index,
                        findings,
                        source_path=rel,
                        field_name=f"evaluation_refs[{idx_i}]",
                        target_entry=target_entry,
                        role="model evaluation reference",
                    )
                # Owner-approved Decision 2 (extension beyond SPEC-001).
                if (
                    target_type == "experiment"
                    and target_entry is not None
                    and target_entry.data.get("status") == "invalid"
                ):
                    findings.append(
                        _make_finding(
                            "ERROR",
                            _FINDING_CATEGORY,
                            "INVALID_EXPERIMENT_EVALUATION_REF",
                            rel,
                            f"Model {mid!r} cites invalidated experiment {ref!r} in evaluation_refs (excluded from scientific evaluation).",
                        )
                    )

    rr = data.get("release_readiness")
    if isinstance(rr, dict) and rr.get("independent_review_id") is not None:
        rv_id = rr.get("independent_review_id")
        rv_entry = _check_fk(
            index,
            findings,
            source_path=rel,
            field_name="release_readiness.independent_review_id",
            target_type="review",
            target_id=rv_id,
            missing_code="MISSING_REVIEW_REF",
        )
        if status == "released" and rv_entry is not None:
            _check_target_schema_eligibility(
                index,
                findings,
                source_path=rel,
                field_name="release_readiness.independent_review_id",
                target_entry=rv_entry,
                role="release independent review",
            )
            if rv_entry.data.get("verdict") != "pass":
                findings.append(
                    _make_finding(
                        "ERROR",
                        _FINDING_CATEGORY,
                        "NON_PASSING_REVIEW_REF",
                        rel,
                        f"Released model {mid!r} references review {rv_id!r} with verdict={rv_entry.data.get('verdict')!r} (must be 'pass').",
                    )
                )
            if not _is_review_independent(rv_entry.data):
                findings.append(
                    _make_finding(
                        "ERROR",
                        _FINDING_CATEGORY,
                        "NON_INDEPENDENT_REVIEW_REF",
                        rel,
                        f"Released model {mid!r} references non-independent review {rv_id!r}.",
                    )
                )


def _validate_evidence_entry(
    entry: RecordEntry,
    index: RecordIndex,
    findings: list[dict[str, str]],
) -> None:
    data = entry.data
    rel = entry.rel_path

    if "associated_refs" not in data:
        return
    refs = data.get("associated_refs")
    if not isinstance(refs, list):
        findings.append(
            _make_finding(
                "ERROR",
                _FINDING_CATEGORY,
                "INVALID_REFERENCE_VALUE",
                rel,
                f"Field associated_refs must be a list, got {type(refs).__name__}.",
            )
        )
        return

    explicit_phases: list[str] = sorted(
        {r for r in refs if isinstance(r, str) and _PHASE_ID_RE.match(r)}
    )

    for idx_i, ref in enumerate(refs):
        if not _is_non_blank_str(ref):
            findings.append(
                _make_finding(
                    "ERROR",
                    _FINDING_CATEGORY,
                    "INVALID_REFERENCE_VALUE",
                    rel,
                    f"Field associated_refs[{idx_i}] must be a non-blank string, got {ref!r}.",
                )
            )
            continue

        # Owner-approved Decision 5: enforce current schema pattern verbatim.
        if not _EVIDENCE_ASSOC_RE.match(ref):
            findings.append(
                _make_finding(
                    "ERROR",
                    _FINDING_CATEGORY,
                    "INVALID_ASSOCIATED_REF",
                    rel,
                    f"Field associated_refs[{idx_i}] contains unsupported identifier {ref!r}.",
                )
            )
            continue

        target_type = _target_type_for_assoc_ref(ref)
        if target_type == "task":
            if explicit_phases:
                found_in_phase = any(
                    pid in index.task_owners.get(ref, ()) for pid in explicit_phases
                )
                if not found_in_phase:
                    findings.append(
                        _make_finding(
                            "ERROR",
                            _FINDING_CATEGORY,
                            "MISSING_TASK_IN_PHASE",
                            rel,
                            f"Field associated_refs[{idx_i}] task {ref!r} not found in explicit phase(s) {explicit_phases}.",
                        )
                    )
            else:
                owners = index.task_owners.get(ref, [])
                if not owners:
                    if not index.by_type.get("phase"):
                        findings.append(
                            _make_finding(
                                "WARNING",
                                _FINDING_CATEGORY,
                                "UNPOPULATED_TARGET_TYPE",
                                rel,
                                f"Incomplete check: associated_refs[{idx_i}] task {ref!r} targets unpopulated 'phase' record type.",
                            )
                        )
                    else:
                        findings.append(
                            _make_finding(
                                "ERROR",
                                _FINDING_CATEGORY,
                                "MISSING_ASSOCIATED_REF",
                                rel,
                                f"Field associated_refs[{idx_i}] task {ref!r} does not exist in any indexed phase.",
                            )
                        )
                elif len(owners) > 1:
                    findings.append(
                        _make_finding(
                            "ERROR",
                            _FINDING_CATEGORY,
                            "AMBIGUOUS_ASSOCIATED_REF",
                            rel,
                            f"Field associated_refs[{idx_i}] task {ref!r} is shared across multiple phases {owners} without explicit phase disambiguation.",
                        )
                    )
        elif target_type is not None:
            # Owner-approved Decision 3: unpopulated type -> machine-readable incomplete WARNING.
            if not index.by_type.get(target_type):
                findings.append(
                    _make_finding(
                        "WARNING",
                        _FINDING_CATEGORY,
                        "UNPOPULATED_TARGET_TYPE",
                        rel,
                        f"Incomplete check: associated_refs[{idx_i}] {ref!r} targets unpopulated {target_type!r} record type.",
                    )
                )
            else:
                _check_fk(
                    index,
                    findings,
                    source_path=rel,
                    field_name=f"associated_refs[{idx_i}]",
                    target_type=target_type,
                    target_id=ref,
                    missing_code="MISSING_ASSOCIATED_REF",
                )


def _validate_review_entry(
    entry: RecordEntry,
    index: RecordIndex,
    findings: list[dict[str, str]],
) -> None:
    data = entry.data
    rel = entry.rel_path
    rid = entry.record_id
    verdict = data.get("verdict")

    if "supporting_evidence_ids" not in data:
        return
    sup_ids = data.get("supporting_evidence_ids")
    if not isinstance(sup_ids, list):
        findings.append(
            _make_finding(
                "ERROR",
                _FINDING_CATEGORY,
                "INVALID_REFERENCE_VALUE",
                rel,
                f"Field supporting_evidence_ids must be a list, got {type(sup_ids).__name__}.",
            )
        )
        return

    for eid in sup_ids:
        ev_entry = _check_fk(
            index,
            findings,
            source_path=rel,
            field_name="supporting_evidence_ids",
            target_type="evidence",
            target_id=eid,
            missing_code="MISSING_REVIEW_EVIDENCE_REF",
        )
        if verdict == "pass" and ev_entry is not None:
            _check_target_schema_eligibility(
                index,
                findings,
                source_path=rel,
                field_name="supporting_evidence_ids",
                target_entry=ev_entry,
                role="passing review supporting evidence",
            )
            ev_status = ev_entry.data.get("verification_status")
            if ev_status != "verified":
                findings.append(
                    _make_finding(
                        "ERROR",
                        _FINDING_CATEGORY,
                        "UNVERIFIED_REVIEW_EVIDENCE_REF",
                        rel,
                        f"Passing review {rid!r} cites supporting evidence {eid!r} with {_UNVERIFIED_MSG.format(status=ev_status)}.",
                    )
                )


def _validate_decision_entry(
    entry: RecordEntry,
    index: RecordIndex,
    findings: list[dict[str, str]],
    sup_adj: dict[str, set[str]],
) -> None:
    data = entry.data
    rel = entry.rel_path
    did = entry.record_id

    if "evidence_ids" in data:
        ev_ids = data.get("evidence_ids")
        if not isinstance(ev_ids, list):
            findings.append(
                _make_finding(
                    "ERROR",
                    _FINDING_CATEGORY,
                    "INVALID_REFERENCE_VALUE",
                    rel,
                    f"Field evidence_ids must be a list, got {type(ev_ids).__name__}.",
                )
            )
        else:
            for eid in ev_ids:
                _check_fk(
                    index,
                    findings,
                    source_path=rel,
                    field_name="evidence_ids",
                    target_type="evidence",
                    target_id=eid,
                    missing_code="MISSING_EVIDENCE_REF",
                )

    if "superseded_decisions" in data:
        older_list = data.get("superseded_decisions")
        if not isinstance(older_list, list):
            findings.append(
                _make_finding(
                    "ERROR",
                    _FINDING_CATEGORY,
                    "INVALID_REFERENCE_VALUE",
                    rel,
                    f"Field superseded_decisions must be a list, got {type(older_list).__name__}.",
                )
            )
        else:
            for older_id in older_list:
                if not _is_non_blank_str(older_id):
                    findings.append(
                        _make_finding(
                            "ERROR",
                            _FINDING_CATEGORY,
                            "INVALID_REFERENCE_VALUE",
                            rel,
                            f"Field superseded_decisions contains invalid value {older_id!r}.",
                        )
                    )
                elif older_id == did:
                    findings.append(
                        _make_finding(
                            "ERROR",
                            _FINDING_CATEGORY,
                            "DECISION_SELF_SUPERSESSION",
                            rel,
                            f"Decision {did!r} cannot list itself in superseded_decisions.",
                        )
                    )
                else:
                    older_entry = _check_fk(
                        index,
                        findings,
                        source_path=rel,
                        field_name="superseded_decisions",
                        target_type="decision",
                        target_id=older_id,
                        missing_code="MISSING_DECISION_REF",
                    )
                    if older_entry is not None:
                        # Canonical direction: older_decision -> newer_decision.
                        sup_adj.setdefault(older_id, set()).add(did)

    if "superseded_by" in data and data.get("superseded_by") is not None:
        newer_id = data.get("superseded_by")
        if not _is_non_blank_str(newer_id):
            findings.append(
                _make_finding(
                    "ERROR",
                    _FINDING_CATEGORY,
                    "INVALID_REFERENCE_VALUE",
                    rel,
                    f"Field superseded_by must be a non-blank string or null, got {newer_id!r}.",
                )
            )
        elif newer_id == did:
            findings.append(
                _make_finding(
                    "ERROR",
                    _FINDING_CATEGORY,
                    "DECISION_SELF_SUPERSESSION",
                    rel,
                    f"Decision {did!r} cannot declare itself as superseded_by.",
                )
            )
        else:
            newer_entry = _check_fk(
                index,
                findings,
                source_path=rel,
                field_name="superseded_by",
                target_type="decision",
                target_id=newer_id,
                missing_code="MISSING_DECISION_REF",
            )
            if newer_entry is not None:
                # Canonical direction: older_decision -> newer_decision.
                sup_adj.setdefault(did, set()).add(newer_id)


def _validate_checkpoint_entry(
    entry: RecordEntry,
    index: RecordIndex,
    findings: list[dict[str, str]],
    repo_root: Path | None,
    *,
    root_conflict: bool = False,
) -> None:
    data = entry.data
    rel = entry.rel_path
    status = data.get("status")

    _check_fk(
        index,
        findings,
        source_path=rel,
        field_name="model_id",
        target_type="model",
        target_id=data.get("model_id"),
        missing_code="MISSING_MODEL_REF",
    )
    _check_fk(
        index,
        findings,
        source_path=rel,
        field_name="experiment_id",
        target_type="experiment",
        target_id=data.get("experiment_id"),
        missing_code="MISSING_EXPERIMENT_REF",
    )

    rv = data.get("recovery_verification")
    if isinstance(rv, dict) and "evidence_id" in rv and rv.get("evidence_id") is not None:
        ev_entry = _check_fk(
            index,
            findings,
            source_path=rel,
            field_name="recovery_verification.evidence_id",
            target_type="evidence",
            target_id=rv.get("evidence_id"),
            missing_code="MISSING_EVIDENCE_REF",
        )
        if ev_entry is not None and rv.get("verified") is True:
            _check_target_schema_eligibility(
                index,
                findings,
                source_path=rel,
                field_name="recovery_verification.evidence_id",
                target_entry=ev_entry,
                role="checkpoint recovery verification evidence",
            )

    if status == "corrupt" or data.get("failure_report_ref") is not None:
        _check_failure_report(
            findings,
            source_path=rel,
            ref_value=data.get("failure_report_ref"),
            repo_root=repo_root,
            root_conflict=root_conflict,
            required=status == "corrupt",
        )


def validate_cross_references(
    index: RecordIndex,
    *,
    repo_root: Path | None = None,
) -> list[dict[str, str]]:
    """Pass 2: Validate all cross-record foreign keys, associations, and cycles.

    Read-only and deterministic: does not mutate `index`, source records, or
    files on disk. Repeated calls produce identical sorted finding lists.
    """
    findings: list[dict[str, str]] = []

    if not index.schema_set_complete:
        findings.append(
            _make_finding(
                "ERROR",
                "schemas",
                "INCOMPLETE_SCHEMA_SET",
                ".brain/schemas",
                "Required schema set is incomplete or unchecked; validation cannot succeed unconditionally.",
            )
        )

    effective_root: Path | None = None
    root_conflict = False
    indexed_root = Path(index.repo_root).resolve() if index.repo_root is not None else None
    explicit_root = Path(repo_root).resolve() if repo_root is not None else None
    if explicit_root is not None and indexed_root is not None:
        if explicit_root != indexed_root:
            root_conflict = True
            findings.append(
                _make_finding(
                    "ERROR",
                    _PATH_CATEGORY,
                    "REPO_ROOT_MISMATCH",
                    ".",
                    f"Explicit repo_root ({explicit_root}) does not match indexed repo_root ({indexed_root}).",
                )
            )
        else:
            effective_root = explicit_root
    else:
        effective_root = explicit_root if explicit_root is not None else indexed_root

    for rtype, rid in sorted(index.duplicate_keys):
        entries = index.by_type.get(rtype, {}).get(rid, [])
        paths_list = ", ".join(e.rel_path for e in entries)
        first_path = entries[0].rel_path if entries else f".brain/{OPERATIONAL_RECORD_DIRS.get(rtype, rtype)}"
        findings.append(
            _make_finding(
                "ERROR",
                _FINDING_CATEGORY,
                "DUPLICATE_RECORD_ID",
                first_path,
                f"Duplicate {rtype} id {rid!r} found in {len(entries)} files: {paths_list}.",
            )
        )

    model_adj: dict[str, set[str]] = {}
    sup_adj: dict[str, set[str]] = {}

    for entry in _iter_entries(index, "phase"):
        _validate_phase_entry(entry, index, findings)
    for entry in _iter_entries(index, "experiment"):
        _validate_experiment_entry(entry, index, findings, effective_root, root_conflict=root_conflict)
    for entry in _iter_entries(index, "dataset"):
        _validate_dataset_entry(entry, index, findings)
    for entry in _iter_entries(index, "model"):
        _validate_model_entry(entry, index, findings, model_adj)
    for entry in _iter_entries(index, "evidence"):
        _validate_evidence_entry(entry, index, findings)
    for entry in _iter_entries(index, "review"):
        _validate_review_entry(entry, index, findings)
    for entry in _iter_entries(index, "decision"):
        _validate_decision_entry(entry, index, findings, sup_adj)
    for entry in _iter_entries(index, "checkpoint"):
        _validate_checkpoint_entry(entry, index, findings, effective_root, root_conflict=root_conflict)

    for cycle in _find_cycles_iterative(model_adj):
        first_entry, _ = index.resolve("model", cycle[0])
        rel = first_entry.rel_path if first_entry is not None else ".brain/models"
        findings.append(
            _make_finding(
                "ERROR",
                _FINDING_CATEGORY,
                "MODEL_LINEAGE_CYCLE",
                rel,
                f"Cycle detected in model parent_model_id lineage: {' -> '.join(cycle)} -> {cycle[0]}.",
            )
        )

    for cycle in _find_cycles_iterative(sup_adj):
        first_entry, _ = index.resolve("decision", cycle[0])
        rel = first_entry.rel_path if first_entry is not None else ".brain/decisions"
        findings.append(
            _make_finding(
                "ERROR",
                _FINDING_CATEGORY,
                "DECISION_SUPERSESSION_CYCLE",
                rel,
                f"Cycle detected in decision supersession graph: {' -> '.join(cycle)} -> {cycle[0]}.",
            )
        )

    return _sort_findings(findings)


__all__ = [
    "INCOMPLETE_WARNING_CODES",
    "RecordEntry",
    "RecordIndex",
    "build_record_index",
    "validate_cross_references",
]
