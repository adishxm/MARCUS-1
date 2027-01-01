"""Strict JSON loading, offline Draft 2020-12 schema loading & timestamps.

Reuses authoritative constants and pure helpers from
`.brain/validators/validate_governance.py` without modifying it. Adds strict
rejection of non-standard JSON constants (NaN, Infinity, -Infinity), offline
$ref validation (no network retrieval), and template example-ID guards per
frozen SPEC-001 v1.0.0 (Sec. 05, 10, 12).
"""

from __future__ import annotations

import json
import math
import sys
from dataclasses import asdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import jsonschema
from jsonschema import Draft202012Validator, FormatChecker

from controller.paths import is_template_path, resolve_safe

_BRAIN_DIR = Path(__file__).resolve().parents[1]
_VALIDATORS_DIR = _BRAIN_DIR / "validators"
if str(_VALIDATORS_DIR) not in sys.path:
    sys.path.insert(0, str(_VALIDATORS_DIR))

import validate_governance as _vg  # noqa: E402

SCHEMA_NAMES: tuple[str, ...] = _vg.SCHEMA_NAMES
SUPPORTED_SCHEMA_VERSIONS: dict[str, set[str]] = {
    k: set(v) for k, v in _vg.SUPPORTED_SCHEMA_VERSIONS.items()
}
PLACEHOLDER_MARKERS: tuple[str, ...] = _vg.PLACEHOLDER_MARKERS

EXAMPLE_IDS: frozenset[str] = frozenset(
    {
        "P99",
        "TASK-000",
        "EXP-000",
        "EV-000",
        "REV-000",
        "ADR-000",
        "DS-EXAMPLE-01",
        "MDL-EXAMPLE-001",
        "CKPT-EXAMPLE-000",
    }
)

STRUCTURAL_ERROR_CODES: frozenset[str] = frozenset(
    {
        "UNKNOWN_RECORD_TYPE",
        "INVALID_RECORD_TYPE",
        "UNSUPPORTED_SCHEMA_VERSION",
        "RECORD_SCHEMA_ERROR",
        "INVALID_TIMESTAMP",
    }
)

IDENTITY_ERROR_CODES: frozenset[str] = frozenset({"FILENAME_ID_MISMATCH"})


class SchemaValidationError(ValueError):
    """Raised when loading or validating JSON schema definitions fails."""

    def __init__(
        self,
        message: str,
        *,
        code: str = "SCHEMA_VALIDATION_ERROR",
        path: str = "",
        details: list[str] | None = None,
    ) -> None:
        super().__init__(message)
        self.code = code
        self.path = path
        self.details = list(details or ())


def load_json_strict(path: Path) -> Any:
    """Parse UTF-8 JSON rejecting duplicate keys, NaN/Infinity, and float overflow.

    Delegates strict numeric callbacks (`_reject_constant`, `_parse_finite_float`)
    to `validate_governance` to keep a single numeric parsing policy.

    Raises:
        UnicodeDecodeError: file is not valid UTF-8.
        json.JSONDecodeError: file syntax is invalid JSON.
        validate_governance.DuplicateKeyError: duplicate key at any nesting level.
        ValueError: non-standard constant (NaN, Infinity, -Infinity) or float overflow.
    """

    def _no_duplicates(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
        obj: dict[str, Any] = {}
        for key, value in pairs:
            if key in obj:
                raise _vg.DuplicateKeyError(f"Duplicate JSON key: {key!r}")
            obj[key] = value
        return obj

    text = Path(path).read_text(encoding="utf-8")
    return json.loads(
        text,
        object_pairs_hook=_no_duplicates,
        parse_constant=_vg._reject_constant,
        parse_float=_vg._parse_finite_float,
    )


def _unescape_json_pointer(token: str) -> str:
    return token.replace("~1", "/").replace("~0", "~")


def _resolve_local_pointer(root_schema: dict[str, Any], pointer: str, rel_path: str) -> None:
    """Verify that a JSON Pointer (`#/...`) resolves inside `root_schema`."""
    if pointer == "#":
        return
    if not pointer.startswith("#/"):
        raise SchemaValidationError(
            f"Unexpected external or non-fragment $ref in {rel_path}: {pointer!r}",
            code="EXTERNAL_SCHEMA_REF",
            path=rel_path,
        )
    current: Any = root_schema
    for raw_part in pointer[2:].split("/"):
        part = _unescape_json_pointer(raw_part)
        if isinstance(current, dict) and part in current:
            current = current[part]
        elif isinstance(current, list) and part.isdigit() and int(part) < len(current):
            current = current[int(part)]
        else:
            raise SchemaValidationError(
                f"Unresolvable local $ref in {rel_path}: {pointer!r}",
                code="INVALID_LOCAL_REF",
                path=rel_path,
            )


_SCHEMA_REF_KEYWORDS: tuple[str, ...] = ("$ref", "$dynamicRef")
_UTC_EPOCH = datetime(1970, 1, 1, tzinfo=timezone.utc)


def _verify_schema_refs_offline(
    node: Any,
    root_schema: dict[str, Any],
    rel_path: str,
) -> None:
    """Recursively ensure every `$ref`/`$dynamicRef` is a valid local fragment (no network)."""
    if isinstance(node, dict):
        for ref_kw in _SCHEMA_REF_KEYWORDS:
            if ref_kw in node:
                ref_val = node[ref_kw]
                if not isinstance(ref_val, str):
                    raise SchemaValidationError(
                        f"Schema {ref_kw} must be a string in {rel_path}, got {type(ref_val).__name__}.",
                        code="INVALID_LOCAL_REF",
                        path=rel_path,
                    )
                _resolve_local_pointer(root_schema, ref_val, rel_path)
        for val in node.values():
            _verify_schema_refs_offline(val, root_schema, rel_path)
    elif isinstance(node, list):
        for item in node:
            _verify_schema_refs_offline(item, root_schema, rel_path)


def load_schemas(repo_root: Path) -> dict[str, dict[str, Any]]:
    """Load and offline-validate all eight Draft 2020-12 governance schemas."""
    schemas: dict[str, dict[str, Any]] = {}
    for name in SCHEMA_NAMES:
        rel = f".brain/schemas/{name}.schema.json"
        try:
            schema_path = resolve_safe(repo_root, rel, must_exist=True, expect_file=True)
        except FileNotFoundError as exc:
            raise SchemaValidationError(
                f"Required schema file is missing: {rel}",
                code="MISSING_SCHEMA",
                path=rel,
            ) from exc

        try:
            schema = load_json_strict(schema_path)
        except (_vg.DuplicateKeyError, json.JSONDecodeError, UnicodeDecodeError, ValueError) as exc:
            raise SchemaValidationError(
                f"Failed to parse schema {rel}: {exc}",
                code="MALFORMED_SCHEMA",
                path=rel,
            ) from exc

        if not isinstance(schema, dict):
            raise SchemaValidationError(
                f"Schema root must be a JSON object: {rel}",
                code="INVALID_SCHEMA_TYPE",
                path=rel,
            )

        # Reject external $ref and invalid local pointers BEFORE calling jsonschema.
        _verify_schema_refs_offline(schema, schema, rel)

        try:
            Draft202012Validator.check_schema(schema)
        except jsonschema.SchemaError as exc:
            raise SchemaValidationError(
                f"Draft 2020-12 metaschema check failed for {rel}: {exc.message}",
                code="INVALID_METASCHEMA",
                path=rel,
                details=[exc.message],
            ) from exc

        schemas[name] = schema

    return schemas


def validate_timestamp(value: str) -> datetime | None:
    """Strictly validate RFC 3339 syntax, calendar validity, and timezone offset.

    Note: Python `datetime` retains microsecond (6-digit) precision only; for
    exact arbitrary-precision fractional ordering use `check_chronological_order()`.
    """
    if not isinstance(value, str):
        return None
    return _vg.parse_rfc3339_strict(value)


def _exact_rfc3339_key(value: str) -> tuple[int, int, str] | None:
    """Return exact `(utc_whole_seconds, is_leap_second, normalized_frac_digits)`.

    For ordinary seconds (`00`..`59`), `is_leap_second` is `0` and
    `utc_whole_seconds` is the exact UTC integer epoch second. For RFC 3339
    leap seconds (`:60`), `parse_rfc3339_strict()` normalizes the preceding
    ordinary second (`:59`) and `is_leap_second` is `1`, guaranteeing:

        23:59:59.999999999Z < 23:59:60Z < 23:59:60.999999999Z < 00:00:00Z

    Uses integer timedelta arithmetic and trailing-zero-stripped decimal digit
    strings — zero binary floating-point conversion and no microsecond
    truncation. Note: this performs syntactic chronological ordering only and
    does not verify against an external historical IERS leap-second database.
    """
    if not isinstance(value, str):
        return None
    dt = _vg.parse_rfc3339_strict(value)
    match = _vg.RFC3339_RE.match(value)
    if dt is None or match is None:
        return None
    utc_whole = dt.astimezone(timezone.utc).replace(microsecond=0)
    delta = utc_whole - _UTC_EPOCH
    whole_seconds = delta.days * 86400 + delta.seconds
    is_leap_second = 1 if match.group("second") == "60" else 0
    frac_norm = (match.group("frac") or "").rstrip("0")
    return whole_seconds, is_leap_second, frac_norm


def check_chronological_order(earlier: str, later: str) -> bool:
    """Return True iff both RFC 3339 timestamps are valid and `later >= earlier`.

    Performs exact timezone-normalized comparison across arbitrary fractional
    second precision without binary floating-point conversion.
    """
    k_earlier = _exact_rfc3339_key(earlier)
    k_later = _exact_rfc3339_key(later)
    if k_earlier is None or k_later is None:
        return False
    return k_later >= k_earlier


def _make_finding(severity: str, category: str, code: str, path: str, message: str) -> dict[str, str]:
    return asdict(_vg.Finding(severity, category, code, path, message))


def json_strict_equal(left: Any, right: Any) -> bool:
    """Return True iff two JSON-compatible values are structurally identical.

    Distinguishes ``bool`` from ``int`` (so ``True != 1`` and ``False != 0``),
    distinguishes ``int`` from ``float``, rejects non-finite floats (NaN/Inf),
    ignores dictionary key order, preserves list order, requires string dict
    keys, and rejects unsupported Python types without invoking custom ``__eq__``.
    """
    if type(left) is not type(right):
        return False
    if left is None:
        return True
    if isinstance(left, (str, int, bool)):
        return left == right
    if isinstance(left, float):
        return math.isfinite(left) and math.isfinite(right) and left == right
    if isinstance(left, list):
        return len(left) == len(right) and all(
            json_strict_equal(a, b) for a, b in zip(left, right)
        )
    if isinstance(left, dict):
        if len(left) != len(right):
            return False
        for k, lv in left.items():
            if not isinstance(k, str) or k not in right:
                return False
            if not json_strict_equal(lv, right[k]):
                return False
        return True
    return False


def validate_schema_refs_offline(schema: dict[str, Any], rel_path: str) -> None:
    """Public offline wrapper verifying all ``$ref``/``$dynamicRef`` stay local."""
    _verify_schema_refs_offline(schema, schema, rel_path)


def validate_schema_metaschema(schema: dict[str, Any], rel_path: str) -> None:
    """Validate a schema dict against the Draft 2020-12 metaschema."""
    try:
        Draft202012Validator.check_schema(schema)
    except jsonschema.SchemaError as exc:
        raise SchemaValidationError(
            f"Draft 2020-12 metaschema check failed for {rel_path}: {exc.message}",
            code="INVALID_METASCHEMA",
            path=rel_path,
            details=[exc.message],
        ) from exc


def _validate_schema_mapping_keys(schemas: Any) -> list[str]:
    """Validate a schema mapping and all keys before sorting or lookup."""
    if not isinstance(schemas, dict):
        raise SchemaValidationError(
            "Schema mapping must be a dict.",
            code="INVALID_SCHEMA_TYPE",
            path=".brain/schemas",
        )
    keys: list[str] = []
    for key in schemas.keys():
        if not isinstance(key, str):
            raise SchemaValidationError(
                f"Schema mapping key must be a string, got {type(key).__name__}.",
                code="INVALID_SCHEMA_KEY",
                path=".brain/schemas",
            )
        if not key.strip():
            raise SchemaValidationError(
                "Schema mapping key must be a non-blank string.",
                code="INVALID_SCHEMA_KEY",
                path=".brain/schemas",
            )
        keys.append(key)
    keys.sort()
    return keys


def compile_schema_validators(
    schemas: dict[str, dict[str, Any]],
) -> dict[str, Draft202012Validator]:
    """Validate schemas offline (no network) and compile one validator per type.

    Raises `SchemaValidationError` if `schemas` is not a dict, contains non-string
    or blank keys, contains a non-dict schema value, contains an external or
    unresolvable `$ref`/`$dynamicRef`, or fails Draft 2020-12 metaschema checks.
    """
    sorted_keys = _validate_schema_mapping_keys(schemas)
    fmt_checker = FormatChecker()
    compiled: dict[str, Draft202012Validator] = {}
    for name in sorted_keys:
        schema = schemas[name]
        rel = f".brain/schemas/{name}.schema.json"
        if not isinstance(schema, dict):
            raise SchemaValidationError(
                f"Schema root must be a JSON object: {rel}",
                code="INVALID_SCHEMA_TYPE",
                path=rel,
            )
        _verify_schema_refs_offline(schema, schema, rel)
        validate_schema_metaschema(schema, rel)
        compiled[name] = Draft202012Validator(schema, format_checker=fmt_checker)
    return compiled


def validate_record_with_validator(
    data: Any,
    record_type: str,
    schema: dict[str, Any],
    validator: Draft202012Validator,
    *,
    record_path: Path | None = None,
    repo_root: Path | None = None,
    allow_template: bool = False,
) -> list[dict[str, str]]:
    """Shared single-source validation kernel reusing a precompiled validator.

    Evaluates structural schema rules, RFC 3339 calendar timestamps, filename
    identity, template exclusion, reserved example IDs, and placeholder markers.
    """
    rel = str(record_path).replace("\\", "/") if record_path is not None else f"<{record_type}>"
    if record_path is not None and repo_root is not None:
        try:
            rel = str(record_path.resolve().relative_to(Path(repo_root).resolve())).replace("\\", "/")
        except ValueError:
            rel = str(record_path).replace("\\", "/")

    findings: list[dict[str, str]] = []

    if not allow_template and record_path is not None and repo_root is not None:
        if is_template_path(repo_root, record_path):
            findings.append(
                _make_finding(
                    "ERROR",
                    "governance_consistency",
                    "TEMPLATE_USED_AS_RECORD",
                    rel,
                    "Template file inside .brain/templates/ cannot be validated as an operational record.",
                )
            )

    if not isinstance(data, dict):
        findings.append(
            _make_finding("ERROR", "schemas", "INVALID_RECORD_TYPE", rel, "Record root must be a JSON object.")
        )
        return findings

    sv = data.get("schema_version")
    supported = SUPPORTED_SCHEMA_VERSIONS.get(record_type, set())
    if not isinstance(sv, str) or sv not in supported:
        findings.append(
            _make_finding(
                "ERROR",
                "schemas",
                "UNSUPPORTED_SCHEMA_VERSION",
                rel,
                f"Unsupported schema_version {sv!r} for {record_type} (supported: {sorted(supported)}).",
            )
        )

    rec_id = data.get("id")
    if record_path is not None and isinstance(rec_id, str) and record_path.stem != rec_id:
        findings.append(
            _make_finding(
                "ERROR",
                "structure",
                "FILENAME_ID_MISMATCH",
                rel,
                f"Filename stem {record_path.stem!r} does not match internal id {rec_id!r}.",
            )
        )

    errors = sorted(validator.iter_errors(data), key=lambda err: (list(err.absolute_path), err.message))
    for err in errors:
        loc = "/".join(map(str, err.absolute_path)) or "$"
        findings.append(
            _make_finding("ERROR", "schemas", "RECORD_SCHEMA_ERROR", rel, f"{loc}: {err.message}")
        )

    seen_ts: set[tuple[str, str]] = set()
    for jpath, val in _vg.collect_date_time_values(data, schema, schema):
        if (jpath, val) in seen_ts:
            continue
        seen_ts.add((jpath, val))
        if validate_timestamp(val) is None:
            findings.append(
                _make_finding(
                    "ERROR",
                    "completion_integrity",
                    "INVALID_TIMESTAMP",
                    rel,
                    f"Invalid RFC 3339 / calendar timestamp at {jpath}: {val!r}",
                )
            )

    if not allow_template:
        if isinstance(rec_id, str) and rec_id in EXAMPLE_IDS:
            findings.append(
                _make_finding(
                    "ERROR",
                    "governance_consistency",
                    "TEMPLATE_EXAMPLE_ID_LEAK",
                    rel,
                    f"Operational record uses reserved template example id {rec_id!r}.",
                )
            )
        tasks = data.get("tasks")
        if isinstance(tasks, list):
            for idx, task in enumerate(tasks):
                if isinstance(task, dict):
                    tid = task.get("task_id")
                    if isinstance(tid, str) and tid in EXAMPLE_IDS:
                        findings.append(
                            _make_finding(
                                "ERROR",
                                "governance_consistency",
                                "TEMPLATE_EXAMPLE_ID_LEAK",
                                rel,
                                f"Operational record uses reserved template example task_id {tid!r} at $.tasks[{idx}].",
                            )
                        )
        for jpath, text in _vg.walk_strings(data):
            if any(marker in text for marker in PLACEHOLDER_MARKERS):
                findings.append(
                    _make_finding(
                        "ERROR",
                        "governance_consistency",
                        "PLACEHOLDER_LEAK",
                        rel,
                        f"Unresolved placeholder marker at {jpath}.",
                    )
                )

    return findings


def validate_record(
    data: Any,
    record_type: str,
    schemas: dict[str, dict[str, Any]],
    *,
    record_path: Path | None = None,
    repo_root: Path | None = None,
    allow_template: bool = False,
) -> list[dict[str, str]]:
    """Validate one parsed record dict against its Draft 2020-12 schema & rules.

    Returns a deterministic list of structured finding dicts (`severity`,
    `category`, `code`, `path`, `message`). Empty list means valid.
    """
    rel = str(record_path).replace("\\", "/") if record_path is not None else f"<{record_type}>"
    if record_path is not None and repo_root is not None:
        try:
            rel = str(record_path.resolve().relative_to(Path(repo_root).resolve())).replace("\\", "/")
        except ValueError:
            rel = str(record_path).replace("\\", "/")

    if not isinstance(record_type, str) or record_type not in schemas:
        return [
            _make_finding("ERROR", "schemas", "UNKNOWN_RECORD_TYPE", rel, f"No schema loaded for record_type {record_type!r}.")
        ]

    schema = schemas[record_type]
    validator = Draft202012Validator(schema, format_checker=FormatChecker())
    return validate_record_with_validator(
        data,
        record_type,
        schema,
        validator,
        record_path=record_path,
        repo_root=repo_root,
        allow_template=allow_template,
    )
