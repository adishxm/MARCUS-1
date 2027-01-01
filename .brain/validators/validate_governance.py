#!/usr/bin/env python3
"""MARCUS-1 Static Governance Validator (P06 / TASK-007).

Deterministic, read-only validator for .brain/ governance documents,
Draft 2020-12 JSON schemas, record templates, 60 phase JSON records,
DAG invariants, roadmap traceability, completion integrity, policy
consistency, Git commit references, and repository hygiene.

This module is strictly a static governance check. It NEVER repairs,
deletes, or modifies repository files, and is distinct from the future
P08 brain.py runtime orchestration controller.

Exit codes:
    0 = validation passed (zero errors)
    1 = governance validation failed (one or more errors)
    2 = execution or dependency error (e.g., missing jsonschema, bad args)
"""

from __future__ import annotations

import argparse
import json
import math
import re
import subprocess
import sys
import time
from collections import deque
from dataclasses import asdict, dataclass
from datetime import datetime
from pathlib import Path
from typing import Any

try:
    import jsonschema
    from jsonschema import Draft202012Validator, FormatChecker
except ImportError as exc:  # pragma: no cover - tested via CLI exit code 2
    jsonschema = None  # type: ignore[assignment]
    Draft202012Validator = None  # type: ignore[assignment]
    FormatChecker = None  # type: ignore[assignment]
    _JSONSCHEMA_IMPORT_ERROR = str(exc)
else:
    _JSONSCHEMA_IMPORT_ERROR = ""

VALIDATOR_VERSION = "1.0.1"

REQUIRED_ROOT_FILES = (
    "AGENTS.md",
    ".gitignore",
    "requirements.txt",
    "README.md",
)

REQUIRED_BRAIN_DOCS = (
    "CONSTITUTION.md",
    "PROJECT.md",
    "START-HERE.md",
    "ROADMAP.md",
)

SCHEMA_NAMES = (
    "phase",
    "experiment",
    "dataset",
    "model",
    "evidence",
    "review",
    "decision",
    "checkpoint",
)

SUPPORTED_SCHEMA_VERSIONS: dict[str, set[str]] = {
    "phase": {"1.0.0", "1.1.0"},
    "experiment": {"1.0.0"},
    "dataset": {"1.0.0"},
    "model": {"1.0.0"},
    "evidence": {"1.0.0"},
    "review": {"1.0.0"},
    "decision": {"1.0.0"},
    "checkpoint": {"1.0.0"},
}

EXPECTED_PHASE_IDS = [f"P{i:02d}" for i in range(60)]
EXPECTED_FEATURE_IDS = [f"F{i:02d}" for i in range(1, 31)]
EXPECTED_RQ_IDS = [f"RQ{i}" for i in range(1, 8)]

# Documented in-memory substitutions ONLY for templates whose schemas require
# non-nullable formatted fields (.brain/templates/README.md).
TEMPLATE_SUBSTITUTIONS: dict[str, dict[str, str]] = {
    "evidence": {
        "<REPLACE_RFC3339_TIMESTAMP>": "2027-01-01T00:00:00Z",
    },
    "review": {
        "<REPLACE_RFC3339_TIMESTAMP>": "2027-01-01T00:00:00Z",
        "<REPLACE_GIT_COMMIT_SHA>": "0000000",
    },
    "checkpoint": {
        "<REPLACE_RFC3339_TIMESTAMP>": "2027-01-01T00:00:00Z",
    },
}

PLACEHOLDER_MARKERS = ("REPLACE:", "<REPLACE_")

OPERATIONAL_RECORD_DIRS: dict[str, str] = {
    "experiments": "experiment",
    "datasets": "dataset",
    "evidence": "evidence",
    "reviews": "review",
    "decisions": "decision",
}

RFC3339_RE = re.compile(
    r"^(?P<year>\d{4})-(?P<month>0[1-9]|1[0-2])-(?P<day>0[1-9]|[12]\d|3[01])"
    r"[Tt](?P<hour>[01]\d|2[0-3]):(?P<minute>[0-5]\d):(?P<second>[0-5]\d|60)"
    r"(?:\.(?P<frac>\d+))?(?P<tz>[Zz]|[+-]([01]\d|2[0-3]):[0-5]\d)$"
)

SUSPICIOUS_EXTS = {
    ".pt", ".pth", ".safetensors", ".ckpt", ".bin", ".onnx", ".gguf",
    ".h5", ".pkl", ".pickle", ".parquet", ".arrow", ".tfevents",
    ".dmp", ".core", ".prof", ".nsys-rep", ".pem", ".key", ".p12", ".pfx",
}

SUSPICIOUS_BASENAMES = {
    ".env", ".env.local", ".env.production", ".env.development",
    "id_rsa", "id_ed25519", "id_ecdsa", ".netrc", "credentials.json",
    "hf_token", "token",
}

SUSPICIOUS_PREFIXES = (
    "data/raw/",
    "data/processed/",
    "checkpoints/",
    "runs/",
)

ALLOWED_ENV_EXAMPLES = {
    ".env.example", ".env.sample", ".env.template",
}

SECRET_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("hf_token", re.compile(r"\bhf_[A-Za-z0-9]{10,}\b")),
    ("gh_token", re.compile(r"\b(?:ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9]{10,}\b")),
    ("github_pat", re.compile(r"\bgithub_pat_[A-Za-z0-9_]{10,}\b")),
    ("aws_access_key", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    ("openai_key", re.compile(r"\bsk-[A-Za-z0-9]{16,}\b")),
    ("private_key_block", re.compile(r"BEGIN [A-Z ]*PRIVATE KEY")),
)

POLICY_IDS = tuple(f"Policy #{i}" for i in range(1, 10))
POLICY_ANCHORS: tuple[tuple[str, str], ...] = (
    ("Policy #1", "8 GiB"),
    ("Policy #2", "15-minute"),
    ("Policy #3", "1 GiB"),
    ("Policy #4", "Bounded Experiment Plan"),
    ("Policy #5", "best and latest"),
    ("Policy #6", "Failed experiment reports"),
    ("Policy #7", "Main pretraining"),
    ("Policy #8", "Public model release"),
    ("Policy #9", "Financial expenditure"),
)


@dataclass
class Finding:
    severity: str  # "ERROR" | "WARNING"
    category: str
    code: str
    path: str
    message: str


class DuplicateKeyError(ValueError):
    """Raised when a JSON object contains duplicate keys."""


def _reject_constant(token: str) -> Any:
    """Reject non-standard JSON numeric constants (NaN, Infinity, -Infinity)."""
    raise ValueError(f"Non-standard JSON constant is not permitted: {token!r}")


def _parse_finite_float(token: str) -> float:
    """Parse a JSON float token, rejecting overflow to non-finite +/-Infinity."""
    value = float(token)
    if not math.isfinite(value):
        raise ValueError(f"Non-finite floating-point overflow is not permitted: {token!r}")
    return value


def load_json_strict(path: Path) -> Any:
    """Parse UTF-8 JSON rejecting duplicate keys, NaN/Infinity, and float overflow."""

    def _no_duplicates(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
        obj: dict[str, Any] = {}
        for key, value in pairs:
            if key in obj:
                raise DuplicateKeyError(f"Duplicate JSON key: {key!r}")
            obj[key] = value
        return obj

    text = path.read_text(encoding="utf-8")
    return json.loads(
        text,
        object_pairs_hook=_no_duplicates,
        parse_constant=_reject_constant,
        parse_float=_parse_finite_float,
    )


def parse_rfc3339_strict(value: str) -> datetime | None:
    """Strictly validate RFC 3339 syntax AND real calendar date.

    Handles leap years, month lengths (rejects Feb 30, Apr 31, etc.),
    and timezone offset requirement. Returns timezone-aware datetime
    on success, or None if invalid.
    """
    m = RFC3339_RE.match(value)
    if not m:
        return None
    sec = int(m.group("second"))
    # Normalize leap second (:60) solely for calendar check.
    check_value = value
    if sec == 60:
        check_value = value[: m.start("second")] + "59" + value[m.end("second") :]
    tz_str = m.group("tz")
    if tz_str in ("Z", "z"):
        check_value = check_value[: m.start("tz")] + "+00:00"
    # Python 3.10 datetime.fromisoformat rejects >6 or non-3/6 fractional digits.
    frac_m = m.group("frac")
    if frac_m is not None:
        norm_frac = (frac_m + "000000")[:6]
        check_value = (
            check_value[: m.start("frac")]
            + norm_frac
            + check_value[m.end("frac") :]
        )
    try:
        return datetime.fromisoformat(check_value.replace("t", "T"))
    except ValueError:
        return None


def walk_strings(obj: Any, path: str = "$") -> list[tuple[str, str]]:
    """Collect all (json_path, string_value) pairs recursively."""
    out: list[tuple[str, str]] = []
    if isinstance(obj, str):
        out.append((path, obj))
    elif isinstance(obj, dict):
        for k, v in obj.items():
            out.extend(walk_strings(v, f"{path}.{k}"))
    elif isinstance(obj, list):
        for idx, v in enumerate(obj):
            out.extend(walk_strings(v, f"{path}[{idx}]"))
    return out


def collect_date_time_values(
    obj: Any, schema: dict[str, Any], root_schema: dict[str, Any], path: str = "$"
) -> list[tuple[str, str]]:
    """Collect string values whose schema node declares format == 'date-time'."""
    if not isinstance(schema, dict):
        return []
    if "$ref" in schema:
        ref = schema["$ref"]
        if isinstance(ref, str) and ref.startswith("#/"):
            target: Any = root_schema
            for part in ref[2:].split("/"):
                if not isinstance(target, dict) or part not in target:
                    return []
                target = target[part]
            return collect_date_time_values(obj, target, root_schema, path)
    results: list[tuple[str, str]] = []
    for branch_key in ("anyOf", "oneOf", "allOf"):
        if branch_key in schema and isinstance(schema[branch_key], list):
            for sub in schema[branch_key]:
                results.extend(collect_date_time_values(obj, sub, root_schema, path))
    if schema.get("format") == "date-time" and isinstance(obj, str):
        results.append((path, obj))
    if isinstance(obj, dict) and isinstance(schema.get("properties"), dict):
        for k, v in obj.items():
            if k in schema["properties"]:
                results.extend(
                    collect_date_time_values(
                        v, schema["properties"][k], root_schema, f"{path}.{k}"
                    )
                )
    if isinstance(obj, list) and isinstance(schema.get("items"), dict):
        for idx, v in enumerate(obj):
            results.extend(
                collect_date_time_values(
                    v, schema["items"], root_schema, f"{path}[{idx}]"
                )
            )
    return results


def substitute_exact(obj: Any, mapping: dict[str, str]) -> tuple[Any, list[str]]:
    """Replace exact placeholder marker strings in memory; return substituted copy & used markers."""
    used: list[str] = []

    def _walk(node: Any) -> Any:
        if isinstance(node, str):
            if node in mapping:
                used.append(node)
                return mapping[node]
            return node
        if isinstance(node, dict):
            return {k: _walk(v) for k, v in node.items()}
        if isinstance(node, list):
            return [_walk(v) for v in node]
        return node

    return _walk(obj), used


def is_git_repo(repo_root: Path) -> bool:
    try:
        proc = subprocess.run(
            ["git", "-C", str(repo_root), "rev-parse", "--is-inside-work-tree"],
            capture_output=True,
            text=True,
            timeout=10,
        )
        return proc.returncode == 0 and proc.stdout.strip() == "true"
    except (OSError, subprocess.SubprocessError):
        return False


def verify_git_commit(repo_root: Path, sha: str) -> tuple[bool, str]:
    """Verify sha uniquely resolves to a real Git commit object.

    Returns (is_valid, reason). Rejects non-hex strings, all-zero placeholder
    hashes, ambiguous abbreviated hashes, nonexistent objects, and non-commit
    objects (e.g., blobs, trees, annotated tags).
    """
    if not isinstance(sha, str) or not re.fullmatch(r"[0-9a-f]{7,40}", sha):
        return False, "not a valid lowercase hexadecimal SHA (7-40 chars)"
    if re.fullmatch(r"0+", sha):
        return False, "all-zero placeholder SHA is not a valid Git commit"
    try:
        proc = subprocess.run(
            ["git", "-C", str(repo_root), "cat-file", "-t", sha],
            capture_output=True,
            text=True,
            timeout=10,
        )
    except (OSError, subprocess.SubprocessError) as exc:
        return False, f"git invocation failed: {exc}"

    if proc.returncode == 0:
        obj_type = proc.stdout.strip()
        if obj_type == "commit":
            return True, "commit"
        return False, f"Git object exists but is type {obj_type!r}, not 'commit'"

    stderr_low = (proc.stderr or "").lower()
    if "ambiguous" in stderr_low:
        return False, "ambiguous abbreviated SHA matches multiple Git objects"
    return False, "commit does not exist in this Git repository"


def git_commit_exists(repo_root: Path, sha: str) -> bool:
    ok, _ = verify_git_commit(repo_root, sha)
    return ok


def git_ls_files(repo_root: Path) -> list[str]:
    proc = subprocess.run(
        ["git", "-C", str(repo_root), "ls-files"],
        capture_output=True,
        text=True,
        timeout=15,
    )
    if proc.returncode != 0:
        return []
    return [line for line in proc.stdout.splitlines() if line]


def kahns_topological_sort(
    nodes: list[str], adj: dict[str, list[str]]
) -> tuple[list[str], list[str]]:
    """Run Kahn's algorithm on directed graph (u -> v means u must precede v).

    Returns (topo_order, cycle_nodes). If cycle_nodes is non-empty, the graph
    contains at least one cycle.
    """
    node_set = set(nodes)
    indeg: dict[str, int] = {n: 0 for n in nodes}
    for u in nodes:
        for v in adj.get(u, []):
            if v in node_set:
                indeg[v] += 1

    queue: deque[str] = deque(sorted(n for n in nodes if indeg[n] == 0))
    order: list[str] = []
    while queue:
        u = queue.popleft()
        order.append(u)
        for v in sorted(adj.get(u, [])):
            if v in node_set:
                indeg[v] -= 1
                if indeg[v] == 0:
                    queue.append(v)

    cycle_nodes = sorted(n for n in nodes if n not in set(order))
    return order, cycle_nodes


def longest_chain(
    topo_order: list[str], predecessors: dict[str, list[str]]
) -> list[str]:
    """Compute the longest directed path ending at any node in a DAG."""
    if not topo_order:
        return []
    dist: dict[str, int] = {}
    parent: dict[str, str | None] = {}
    valid = set(topo_order)
    for node in topo_order:
        best_len = 1
        best_prev: str | None = None
        for p in sorted(predecessors.get(node, [])):
            if p in valid and dist[p] + 1 > best_len:
                best_len = dist[p] + 1
                best_prev = p
        dist[node] = best_len
        parent[node] = best_prev

    end = max(topo_order, key=lambda n: (dist[n], n))
    chain: list[str] = []
    cur: str | None = end
    while cur is not None:
        chain.append(cur)
        cur = parent[cur]
    chain.reverse()
    return chain


def mandatory_ancestors(target: str, phases: dict[str, dict[str, Any]]) -> set[str]:
    """Collect all transitive mandatory predecessors of target."""
    visited: set[str] = set()
    raw_start = phases.get(target, {}).get("dependencies", [])
    stack = [d for d in raw_start if isinstance(d, str)] if isinstance(raw_start, list) else []
    while stack:
        cur = stack.pop()
        if cur in visited or cur not in phases:
            continue
        visited.add(cur)
        raw_cur = phases[cur].get("dependencies", [])
        if isinstance(raw_cur, list):
            stack.extend(d for d in raw_cur if isinstance(d, str))
    return visited


def parse_roadmap(roadmap_text: str) -> dict[str, Any]:
    """Parse ROADMAP.md phase table, feature table, and RQ table."""
    phases: dict[str, dict[str, Any]] = {}
    features: dict[str, list[str]] = {}
    rqs: dict[str, list[str]] = {}

    for line in roadmap_text.splitlines():
        pm = re.match(
            r"^\|\s*`(P\d{2,3})`\s*\|([^|]*)\|([^|]*)\|([^|]*)\|([^|]*)\|", line
        )
        if pm:
            pid = pm.group(1)
            tier = pm.group(3).strip()
            deps_cell = pm.group(5).strip()
            mand: list[str] = []
            opt: list[str] = []
            if "M:" in deps_cell:
                mm = re.search(r"M:\s*([^·`]+)", deps_cell)
                if mm:
                    mand = re.findall(r"P\d{2,3}", mm.group(1))
            if "O:" in deps_cell:
                om = re.search(r"O:\s*([^·`]+)", deps_cell)
                if om:
                    opt = re.findall(r"P\d{2,3}", om.group(1))
            phases[pid] = {
                "tier": tier,
                "dependencies": sorted(set(mand)),
                "optional_dependencies": sorted(set(opt)),
            }
            continue

        fm = re.match(r"^\|\s*(\d{2})\s*\|\s*[^|]+\|\s*([^|]+)\|", line)
        if fm:
            fid = f"F{fm.group(1)}"
            features[fid] = sorted(set(re.findall(r"P\d{2,3}", fm.group(2))))
            continue

        rm = re.match(r"^\|\s*\*\*`(RQ[1-7])`\*\*\s*\|[^|]+\|([^|]+)\|", line)
        if rm:
            rqs[rm.group(1)] = sorted(set(re.findall(r"P\d{2,3}", rm.group(2))))

    return {"phases": phases, "features": features, "rqs": rqs}


class GovernanceValidator:
    """Read-only static governance validator for a MARCUS-1 repository root."""

    def __init__(self, repo_root: Path, check_git: bool = True) -> None:
        self.repo_root = repo_root.resolve()
        self.brain_dir = self.repo_root / ".brain"
        self.check_git = check_git
        self.findings: list[Finding] = []
        self.stats: dict[str, Any] = {}
        self.schemas: dict[str, dict[str, Any]] = {}
        self.phases: dict[str, dict[str, Any]] = {}
        self.phase_paths: dict[str, Path] = {}
        self.operational_records: dict[str, dict[str, Any]] = {}
        self._op_record_paths: dict[str, list[str]] = {}
        self.ambiguous_operational_keys: set[str] = set()
        self.format_checker = FormatChecker()
        self.checks_run = 0
        self.checks_passed = 0
        self._git_available = self.check_git and is_git_repo(self.repo_root)

    def _error(self, category: str, code: str, path: str, message: str) -> None:
        self.findings.append(Finding("ERROR", category, code, path, message))

    def _warn(self, category: str, code: str, path: str, message: str) -> None:
        self.findings.append(Finding("WARNING", category, code, path, message))

    def _run_check(self, name: str, fn: Any) -> None:
        before = sum(1 for f in self.findings if f.severity == "ERROR")
        self.checks_run += 1
        fn()
        after = sum(1 for f in self.findings if f.severity == "ERROR")
        if after == before:
            self.checks_passed += 1

    def _check_structure(self) -> None:
        for rel in REQUIRED_ROOT_FILES:
            p = self.repo_root / rel
            if not p.is_file():
                self._error("structure", "MISSING_ROOT_FILE", rel, f"Required file missing: {rel}")

        for rel in REQUIRED_BRAIN_DOCS:
            p = self.brain_dir / rel
            if not p.is_file():
                self._error(
                    "structure",
                    "MISSING_GOVERNANCE_DOC",
                    f".brain/{rel}",
                    f"Required governance document missing: .brain/{rel}",
                )

        schemas_dir = self.brain_dir / "schemas"
        for name in SCHEMA_NAMES:
            p = schemas_dir / f"{name}.schema.json"
            if not p.is_file():
                self._error(
                    "structure",
                    "MISSING_SCHEMA",
                    f".brain/schemas/{name}.schema.json",
                    f"Required schema missing: {name}.schema.json",
                )

        templates_dir = self.brain_dir / "templates"
        for name in SCHEMA_NAMES:
            p = templates_dir / f"{name}.template.json"
            if not p.is_file():
                self._error(
                    "structure",
                    "MISSING_TEMPLATE",
                    f".brain/templates/{name}.template.json",
                    f"Required template missing: {name}.template.json",
                )
        if not (templates_dir / "README.md").is_file():
            self._error(
                "structure",
                "MISSING_TEMPLATE_README",
                ".brain/templates/README.md",
                "Template README.md is missing.",
            )

        phases_dir = self.brain_dir / "phases"
        if not phases_dir.is_dir():
            self._error("structure", "MISSING_PHASES_DIR", ".brain/phases", "Missing .brain/phases/ directory.")
            return

        phase_files = sorted(phases_dir.glob("*.json"))
        self.stats["phase_file_count"] = len(phase_files)
        if len(phase_files) != 60:
            self._error(
                "structure",
                "PHASE_COUNT_MISMATCH",
                ".brain/phases",
                f"Expected exactly 60 phase JSON records, found {len(phase_files)}.",
            )

        found_stems = {p.stem for p in phase_files}
        expected_set = set(EXPECTED_PHASE_IDS)
        missing = sorted(expected_set - found_stems)
        extra = sorted(found_stems - expected_set)
        if missing:
            self._error(
                "structure",
                "MISSING_PHASE_RECORDS",
                ".brain/phases",
                f"Missing phase record files: {', '.join(missing[:10])}{'...' if len(missing) > 10 else ''}",
            )
        if extra:
            self._error(
                "structure",
                "UNEXPECTED_PHASE_RECORDS",
                ".brain/phases",
                f"Unexpected phase record files: {', '.join(extra[:10])}{'...' if len(extra) > 10 else ''}",
            )

    def _validate_timestamps_in_record(
        self, data: Any, schema: dict[str, Any], rel_path: str
    ) -> list[tuple[str, datetime]]:
        parsed: list[tuple[str, datetime]] = []
        seen: set[tuple[str, str]] = set()
        for jpath, val in collect_date_time_values(data, schema, schema):
            if (jpath, val) in seen:
                continue
            seen.add((jpath, val))
            dt = parse_rfc3339_strict(val)
            if dt is None:
                self._error(
                    "completion_integrity",
                    "INVALID_TIMESTAMP",
                    rel_path,
                    f"Invalid RFC 3339 / calendar timestamp at {jpath}: {val!r}",
                )
            else:
                parsed.append((jpath, dt))
        return parsed

    def _check_schemas_and_records(self) -> None:
        schemas_dir = self.brain_dir / "schemas"
        for name in SCHEMA_NAMES:
            p = schemas_dir / f"{name}.schema.json"
            rel = f".brain/schemas/{name}.schema.json"
            if not p.is_file():
                continue
            try:
                schema = load_json_strict(p)
            except DuplicateKeyError as exc:
                self._error("schemas", "DUPLICATE_JSON_KEY", rel, str(exc))
                continue
            except (json.JSONDecodeError, UnicodeDecodeError, ValueError) as exc:
                self._error("schemas", "MALFORMED_JSON", rel, f"Invalid JSON: {exc}")
                continue
            try:
                Draft202012Validator.check_schema(schema)
            except jsonschema.SchemaError as exc:
                self._error("schemas", "INVALID_METASCHEMA", rel, f"Draft 2020-12 check failed: {exc.message}")
                continue
            self.schemas[name] = schema

        self.stats["schemas_loaded"] = len(self.schemas)

        # Validate templates (never treated as operational records).
        templates_dir = self.brain_dir / "templates"
        direct_valid: list[str] = []
        substituted_valid: list[str] = []
        for name in SCHEMA_NAMES:
            p = templates_dir / f"{name}.template.json"
            rel = f".brain/templates/{name}.template.json"
            if not p.is_file() or name not in self.schemas:
                continue
            try:
                tpl = load_json_strict(p)
            except DuplicateKeyError as exc:
                self._error("schemas", "DUPLICATE_JSON_KEY", rel, str(exc))
                continue
            except (json.JSONDecodeError, UnicodeDecodeError, ValueError) as exc:
                self._error("schemas", "MALFORMED_JSON", rel, f"Invalid JSON: {exc}")
                continue

            if not isinstance(tpl, dict):
                self._error("schemas", "INVALID_TEMPLATE_TYPE", rel, "Template root must be a JSON object.")
                continue

            sv = tpl.get("schema_version")
            if sv not in SUPPORTED_SCHEMA_VERSIONS[name]:
                self._error(
                    "schemas",
                    "UNSUPPORTED_SCHEMA_VERSION",
                    rel,
                    f"Unsupported schema_version {sv!r} for {name} (supported: {sorted(SUPPORTED_SCHEMA_VERSIONS[name])}).",
                )

            schema = self.schemas[name]
            validator = Draft202012Validator(schema, format_checker=self.format_checker)
            if name in TEMPLATE_SUBSTITUTIONS:
                sub_tpl, used = substitute_exact(tpl, TEMPLATE_SUBSTITUTIONS[name])
                if not used:
                    self._warn(
                        "schemas",
                        "UNUSED_TEMPLATE_SUBSTITUTION",
                        rel,
                        "Expected documented placeholder markers were not found in template.",
                    )
                errs = list(validator.iter_errors(sub_tpl))
                ts_before = sum(1 for f in self.findings if f.code == "INVALID_TIMESTAMP")
                self._validate_timestamps_in_record(sub_tpl, schema, rel)
                ts_added = sum(1 for f in self.findings if f.code == "INVALID_TIMESTAMP") - ts_before
                leftover = [
                    jpath
                    for jpath, text in walk_strings(sub_tpl)
                    if "<REPLACE_" in text and not jpath.endswith(".notes")
                ]
                for jpath in leftover:
                    self._error(
                        "schemas",
                        "LEFT_OVER_TEMPLATE_PLACEHOLDER",
                        rel,
                        f"Unsubstituted '<REPLACE_...>' marker remained after documented substitution at {jpath}.",
                    )
                for e in errs:
                    loc = "/".join(map(str, e.absolute_path)) or "$"
                    self._error(
                        "schemas",
                        "TEMPLATE_SUBSTITUTION_SCHEMA_ERROR",
                        rel,
                        f"Substituted template failed schema at {loc}: {e.message}",
                    )
                if not errs and ts_added == 0 and not leftover:
                    substituted_valid.append(name)
            else:
                errs = list(validator.iter_errors(tpl))
                ts_before = sum(1 for f in self.findings if f.code == "INVALID_TIMESTAMP")
                self._validate_timestamps_in_record(tpl, schema, rel)
                ts_added = sum(1 for f in self.findings if f.code == "INVALID_TIMESTAMP") - ts_before
                for e in errs:
                    loc = "/".join(map(str, e.absolute_path)) or "$"
                    self._error(
                        "schemas",
                        "TEMPLATE_SCHEMA_ERROR",
                        rel,
                        f"Template failed schema at {loc}: {e.message}",
                    )
                if not errs and ts_added == 0:
                    direct_valid.append(name)

        self.stats["templates_direct_valid"] = direct_valid
        self.stats["templates_substituted_valid"] = substituted_valid

        # Validate all phase records.
        phases_dir = self.brain_dir / "phases"
        phase_schema = self.schemas.get("phase")
        seen_ids: dict[str, str] = {}
        total_tasks = 0
        tier_counts: dict[str, int] = {}
        status_counts: dict[str, int] = {}

        if phases_dir.is_dir():
            for p in sorted(phases_dir.glob("*.json")):
                rel = f".brain/phases/{p.name}"
                try:
                    data = load_json_strict(p)
                except DuplicateKeyError as exc:
                    self._error("schemas", "DUPLICATE_JSON_KEY", rel, str(exc))
                    continue
                except (json.JSONDecodeError, UnicodeDecodeError, ValueError) as exc:
                    self._error("schemas", "MALFORMED_JSON", rel, f"Invalid JSON: {exc}")
                    continue

                if not isinstance(data, dict):
                    self._error("schemas", "INVALID_RECORD_TYPE", rel, "Phase record root must be a JSON object.")
                    continue

                pid = data.get("id")
                if not isinstance(pid, str) or not pid:
                    self._error("structure", "MISSING_PHASE_ID", rel, "Phase record is missing a string 'id'.")
                else:
                    if p.stem != pid:
                        self._error(
                            "structure",
                            "FILENAME_ID_MISMATCH",
                            rel,
                            f"Filename stem {p.stem!r} does not match internal id {pid!r}.",
                        )
                    if pid in seen_ids:
                        self._error(
                            "dependency_graph",
                            "DUPLICATE_PHASE_ID",
                            rel,
                            f"Duplicate phase id {pid!r} (also in {seen_ids[pid]}).",
                        )
                    else:
                        seen_ids[pid] = rel
                        self.phases[pid] = data
                        self.phase_paths[pid] = p

                sv = data.get("schema_version")
                if sv not in SUPPORTED_SCHEMA_VERSIONS["phase"]:
                    self._error(
                        "schemas",
                        "UNSUPPORTED_SCHEMA_VERSION",
                        rel,
                        f"Unsupported phase schema_version {sv!r} (supported: {sorted(SUPPORTED_SCHEMA_VERSIONS['phase'])}).",
                    )

                if phase_schema is not None:
                    v = Draft202012Validator(phase_schema, format_checker=self.format_checker)
                    for e in sorted(v.iter_errors(data), key=lambda err: list(err.absolute_path)):
                        loc = "/".join(map(str, e.absolute_path)) or "$"
                        self._error("schemas", "PHASE_SCHEMA_ERROR", rel, f"{loc}: {e.message}")
                    self._validate_timestamps_in_record(data, phase_schema, rel)

                total_tasks += len(data.get("tasks", [])) if isinstance(data.get("tasks"), list) else 0
                tier = str(data.get("release_tier", "UNKNOWN"))
                tier_counts[tier] = tier_counts.get(tier, 0) + 1
                st = str(data.get("status", "UNKNOWN"))
                status_counts[st] = status_counts.get(st, 0) + 1

        self.stats["phases_loaded"] = len(self.phases)
        self.stats["total_tasks"] = total_tasks
        self.stats["release_tier_counts"] = dict(sorted(tier_counts.items()))
        self.stats["status_counts"] = dict(sorted(status_counts.items()))

        # Validate any populated operational JSON records outside templates/.
        op_count = 0
        for dirname, sname in OPERATIONAL_RECORD_DIRS.items():
            dpath = self.brain_dir / dirname
            if not dpath.is_dir() or sname not in self.schemas:
                continue
            schema = self.schemas[sname]
            for p in sorted(dpath.glob("*.json")):
                rel = f".brain/{dirname}/{p.name}"
                try:
                    data = load_json_strict(p)
                except DuplicateKeyError as exc:
                    self._error("schemas", "DUPLICATE_JSON_KEY", rel, str(exc))
                    continue
                except (json.JSONDecodeError, UnicodeDecodeError, ValueError) as exc:
                    self._error("schemas", "MALFORMED_JSON", rel, f"Invalid JSON: {exc}")
                    continue
                op_count += 1
                if isinstance(data, dict):
                    sv = data.get("schema_version")
                    if sv not in SUPPORTED_SCHEMA_VERSIONS[sname]:
                        self._error(
                            "schemas",
                            "UNSUPPORTED_SCHEMA_VERSION",
                            rel,
                            f"Unsupported {sname} schema_version {sv!r}.",
                        )
                    rec_id = data.get("id")
                    if isinstance(rec_id, str) and p.stem != rec_id:
                        self._error(
                            "structure",
                            "FILENAME_ID_MISMATCH",
                            rel,
                            f"Filename stem {p.stem!r} does not match internal id {rec_id!r}.",
                        )
                    v = Draft202012Validator(schema, format_checker=self.format_checker)
                    for e in v.iter_errors(data):
                        loc = "/".join(map(str, e.absolute_path)) or "$"
                        self._error("schemas", "RECORD_SCHEMA_ERROR", rel, f"{loc}: {e.message}")
                    self._validate_timestamps_in_record(data, schema, rel)
                    # Check unresolved placeholders in operational records.
                    for jpath, text in walk_strings(data):
                        if any(marker in text for marker in PLACEHOLDER_MARKERS):
                            self._error(
                                "governance_consistency",
                                "PLACEHOLDER_LEAK",
                                rel,
                                f"Unresolved placeholder marker at {jpath}.",
                            )
                    if isinstance(rec_id, str):
                        op_key = f"{sname}:{rec_id}"
                        paths_for_key = self._op_record_paths.setdefault(op_key, [])
                        paths_for_key.append(rel)
                        if len(paths_for_key) == 1:
                            self.operational_records[op_key] = data
                        else:
                            # Option C: mark ambiguous and exclude from unique resolution
                            # so neither first nor last occurrence satisfies mandatory checks.
                            self.ambiguous_operational_keys.add(op_key)
                            self.operational_records.pop(op_key, None)
        for op_key in sorted(self.ambiguous_operational_keys):
            paths_list = sorted(self._op_record_paths[op_key])
            sname, rec_id = op_key.split(":", 1)
            self._error(
                "completion_integrity",
                "DUPLICATE_RECORD_ID",
                paths_list[0],
                f"Duplicate {sname} id {rec_id!r} found in {len(paths_list)} files: {', '.join(paths_list)}.",
            )
        self.stats["operational_records_validated"] = op_count

    def _check_dependency_graph(self) -> None:
        if not self.phases:
            return
        nodes = sorted(self.phases.keys())
        node_set = set(nodes)
        mand_adj: dict[str, list[str]] = {n: [] for n in nodes}
        mand_preds: dict[str, list[str]] = {n: [] for n in nodes}
        comb_adj: dict[str, list[str]] = {n: [] for n in nodes}
        mand_edges = 0
        opt_edges = 0

        for pid in nodes:
            data = self.phases[pid]
            rel = f".brain/phases/{pid}.json"
            raw_deps = data.get("dependencies", [])
            raw_opts = data.get("optional_dependencies", [])
            deps = [d for d in raw_deps if isinstance(d, str)] if isinstance(raw_deps, list) else []
            opts = [o for o in raw_opts if isinstance(o, str)] if isinstance(raw_opts, list) else []

            if len(deps) != len(set(deps)):
                self._error("dependency_graph", "DUPLICATE_DEPENDENCY", rel, f"{pid} has duplicate mandatory dependencies.")
            if len(opts) != len(set(opts)):
                self._error("dependency_graph", "DUPLICATE_OPTIONAL_DEPENDENCY", rel, f"{pid} has duplicate optional dependencies.")

            overlap = sorted(set(deps) & set(opts))
            if overlap:
                self._error(
                    "dependency_graph",
                    "DEPENDENCY_OVERLAP",
                    rel,
                    f"{pid} lists phase(s) in both dependencies and optional_dependencies: {', '.join(overlap)}",
                )

            for dep in deps:
                if dep == pid:
                    self._error("dependency_graph", "SELF_DEPENDENCY", rel, f"{pid} cannot depend on itself.")
                elif dep not in node_set:
                    self._error("dependency_graph", "MISSING_DEPENDENCY", rel, f"{pid} references nonexistent mandatory dependency {dep!r}.")
                else:
                    mand_adj[dep].append(pid)
                    mand_preds[pid].append(dep)
                    comb_adj[dep].append(pid)
                    mand_edges += 1

            for opt in opts:
                if opt == pid:
                    self._error("dependency_graph", "SELF_OPTIONAL_DEPENDENCY", rel, f"{pid} cannot optionally depend on itself.")
                elif opt not in node_set:
                    self._error("dependency_graph", "MISSING_OPTIONAL_DEPENDENCY", rel, f"{pid} references nonexistent optional dependency {opt!r}.")
                else:
                    comb_adj[opt].append(pid)
                    opt_edges += 1

        topo_order, cycle_nodes = kahns_topological_sort(nodes, mand_adj)
        if cycle_nodes:
            self._error(
                "dependency_graph",
                "CIRCULAR_DEPENDENCY",
                ".brain/phases",
                f"Cycle detected in mandatory dependency graph involving: {', '.join(cycle_nodes)}",
            )

        _, comb_cycles = kahns_topological_sort(nodes, comb_adj)
        if comb_cycles and not cycle_nodes:
            self._error(
                "dependency_graph",
                "OPTIONAL_CIRCULAR_DEPENDENCY",
                ".brain/phases",
                f"Cycle detected when combining mandatory and optional dependencies: {', '.join(comb_cycles)}",
            )

        chain = longest_chain(topo_order, mand_preds) if not cycle_nodes else []

        # Critical gate checks: P42 and P56 must not have mandatory OPT/FUT ancestors.
        for gate in ("P42", "P56"):
            if gate in self.phases:
                anc = mandatory_ancestors(gate, self.phases)
                blocked_by = sorted(
                    a for a in anc if self.phases[a].get("release_tier") in ("OPT", "FUT")
                )
                if blocked_by:
                    self._error(
                        "dependency_graph",
                        "OPTIONAL_BLOCKS_CORE_GATE",
                        f".brain/phases/{gate}.json",
                        f"{gate} has mandatory OPT/FUT ancestor(s): {', '.join(blocked_by)}",
                    )
                if not cycle_nodes:
                    # Also compute gate-specific longest mandatory chain.
                    gate_topo = [n for n in topo_order if n in anc or n == gate]
                    gate_chain = longest_chain(gate_topo, mand_preds)
                    self.stats[f"longest_chain_to_{gate}"] = {
                        "nodes": len(gate_chain),
                        "edges": max(0, len(gate_chain) - 1),
                        "path": gate_chain,
                    }

        self.stats["mandatory_edges"] = mand_edges
        self.stats["optional_edges"] = opt_edges
        self.stats["topological_order_length"] = len(topo_order)
        self.stats["longest_mandatory_chain"] = {
            "nodes": len(chain),
            "edges": max(0, len(chain) - 1),
            "path": chain,
        }

    def _check_roadmap_traceability(self) -> None:
        roadmap_path = self.brain_dir / "ROADMAP.md"
        if not roadmap_path.is_file():
            return
        parsed = parse_roadmap(roadmap_path.read_text(encoding="utf-8"))
        rm_phases = parsed["phases"]
        rm_feats = parsed["features"]
        rm_rqs = parsed["rqs"]

        if sorted(rm_phases.keys()) != sorted(self.phases.keys()):
            missing_in_rm = sorted(set(self.phases.keys()) - set(rm_phases.keys()))
            missing_in_json = sorted(set(rm_phases.keys()) - set(self.phases.keys()))
            self._error(
                "roadmap",
                "ROADMAP_PHASE_SET_MISMATCH",
                ".brain/ROADMAP.md",
                f"Phase set mismatch (missing_in_roadmap={missing_in_rm}, missing_in_json={missing_in_json}).",
            )

        for pid in sorted(set(rm_phases.keys()) & set(self.phases.keys())):
            rp = rm_phases[pid]
            jp = self.phases[pid]
            rel = f".brain/phases/{pid}.json"
            if jp.get("release_tier") != rp["tier"]:
                self._error(
                    "roadmap",
                    "RELEASE_TIER_MISMATCH",
                    rel,
                    f"{pid} release_tier mismatch: JSON={jp.get('release_tier')!r}, ROADMAP={rp['tier']!r}.",
                )
            raw_j_deps = jp.get("dependencies", [])
            j_deps = sorted(d for d in raw_j_deps if isinstance(d, str)) if isinstance(raw_j_deps, list) else []
            if j_deps != rp["dependencies"]:
                self._error(
                    "roadmap",
                    "MANDATORY_DEP_MISMATCH",
                    rel,
                    f"{pid} dependencies mismatch: JSON={j_deps}, ROADMAP={rp['dependencies']}.",
                )
            raw_j_opt = jp.get("optional_dependencies", [])
            j_opt = sorted(o for o in raw_j_opt if isinstance(o, str)) if isinstance(raw_j_opt, list) else []
            if j_opt != rp["optional_dependencies"]:
                self._error(
                    "roadmap",
                    "OPTIONAL_DEP_MISMATCH",
                    rel,
                    f"{pid} optional_dependencies mismatch: JSON={j_opt}, ROADMAP={rp['optional_dependencies']}.",
                )

        # Feature mappings (F01-F30)
        json_feats: dict[str, list[str]] = {}
        for pid, jp in self.phases.items():
            for fid in jp.get("feature_ids", []):
                json_feats.setdefault(fid, []).append(pid)

        for fid in EXPECTED_FEATURE_IDS:
            rf = sorted(rm_feats.get(fid, []))
            jf = sorted(json_feats.get(fid, []))
            if not rf:
                self._error("roadmap", "MISSING_ROADMAP_FEATURE", ".brain/ROADMAP.md", f"Feature {fid} missing from ROADMAP.md.")
            if not jf:
                self._error("roadmap", "MISSING_JSON_FEATURE", ".brain/phases", f"Feature {fid} not mapped in any phase JSON.")
            if rf != jf:
                self._error(
                    "roadmap",
                    "FEATURE_MAPPING_MISMATCH",
                    ".brain/ROADMAP.md",
                    f"Feature {fid} mismatch: JSON={jf}, ROADMAP={rf}.",
                )

        # Research question mappings (RQ1-RQ7)
        json_rqs: dict[str, list[str]] = {}
        for pid, jp in self.phases.items():
            for rq in jp.get("rq_ids", []):
                json_rqs.setdefault(rq, []).append(pid)

        for rq in EXPECTED_RQ_IDS:
            rr = sorted(rm_rqs.get(rq, []))
            jr = sorted(json_rqs.get(rq, []))
            if not rr:
                self._error("roadmap", "MISSING_ROADMAP_RQ", ".brain/ROADMAP.md", f"Research question {rq} missing from ROADMAP.md.")
            if not jr:
                self._error("roadmap", "MISSING_JSON_RQ", ".brain/phases", f"Research question {rq} not mapped in any phase JSON.")
            if rr != jr:
                self._error(
                    "roadmap",
                    "RQ_MAPPING_MISMATCH",
                    ".brain/ROADMAP.md",
                    f"Research question {rq} mismatch: JSON={jr}, ROADMAP={rr}.",
                )

        self.stats["roadmap_features_checked"] = len(EXPECTED_FEATURE_IDS)
        self.stats["roadmap_rqs_checked"] = len(EXPECTED_RQ_IDS)

    def _is_evidence_associated_with_phase(
        self, ev: dict[str, Any], phase_id: str
    ) -> bool:
        """Return True if evidence links directly or via an unambiguous record to phase_id.

        Accepted associations:
        1. Direct: phase_id appears in ev['associated_refs'].
        2. Linked experiment: an EXP-* ref in associated_refs exists in
           .brain/experiments/ and declares phase_id == phase_id.
        3. Unique task: a TASK-* ref in associated_refs appears in exactly one
           phase record and that phase is phase_id. Ambiguous task IDs shared
           across multiple phases (e.g., TASK-001) do NOT satisfy linkage.
        """
        refs = ev.get("associated_refs", [])
        if not isinstance(refs, list):
            return False
        if phase_id in refs:
            return True

        for ref in refs:
            if not isinstance(ref, str):
                continue
            if ref.startswith("EXP-"):
                exp = self.operational_records.get(f"experiment:{ref}")
                if isinstance(exp, dict) and exp.get("phase_id") == phase_id:
                    return True
            elif ref.startswith("TASK-"):
                owners = [
                    pid
                    for pid, pdata in self.phases.items()
                    if any(
                        isinstance(t, dict) and t.get("task_id") == ref
                        for t in pdata.get("tasks", [])
                    )
                ]
                if owners == [phase_id]:
                    return True
        return False

    def _check_completion_integrity(self) -> None:
        future_phase_nums = set(range(7, 60))

        # Validate every review record's supporting_evidence_ids against actual records.
        for key, rv in sorted(self.operational_records.items()):
            if not key.startswith("review:"):
                continue
            rid = rv.get("id", key.split(":", 1)[1])
            rev_rel = f".brain/reviews/{rid}.json"
            sup_ids = rv.get("supporting_evidence_ids", [])
            if not isinstance(sup_ids, list):
                continue
            for eid in sup_ids:
                if not isinstance(eid, str):
                    continue
                ev_key = f"evidence:{eid}"
                if ev_key in self.ambiguous_operational_keys:
                    self._error(
                        "completion_integrity",
                        "AMBIGUOUS_REFERENCE",
                        rev_rel,
                        f"Review {rid!r} references ambiguous duplicate evidence id {eid!r}.",
                    )
                elif ev_key not in self.operational_records:
                    self._error(
                        "completion_integrity",
                        "MISSING_REVIEW_EVIDENCE_REF",
                        rev_rel,
                        f"Review {rid!r} references nonexistent supporting evidence {eid!r} in .brain/evidence/.",
                    )
                else:
                    ev = self.operational_records[ev_key]
                    ev_status = ev.get("verification_status")
                    if rv.get("verdict") == "pass" and ev_status != "verified":
                        self._error(
                            "completion_integrity",
                            "UNVERIFIED_REVIEW_EVIDENCE_REF",
                            rev_rel,
                            f"Passing review {rid!r} cites supporting evidence {eid!r} with verification_status={ev_status!r} (must be 'verified').",
                        )

        for pid in sorted(self.phases.keys()):
            data = self.phases[pid]
            rel = f".brain/phases/{pid}.json"
            status = data.get("status")
            tasks = data.get("tasks", [])
            if not isinstance(tasks, list):
                tasks = []

            # Duplicate task IDs within phase (skip malformed non-string task IDs).
            tids = [
                t.get("task_id")
                for t in tasks
                if isinstance(t, dict) and isinstance(t.get("task_id"), str) and t.get("task_id")
            ]
            if len(tids) != len(set(tids)):
                self._error("completion_integrity", "DUPLICATE_TASK_ID", rel, f"{pid} contains duplicate task_id values.")

            # Placeholder leakage in real phase record
            for jpath, text in walk_strings(data):
                if any(marker in text for marker in PLACEHOLDER_MARKERS):
                    self._error(
                        "governance_consistency",
                        "PLACEHOLDER_LEAK",
                        rel,
                        f"Unresolved placeholder marker at {jpath}.",
                    )

            # Chronological timestamp check
            started_raw = data.get("started_at")
            completed_raw = data.get("completed_at")
            started_dt = parse_rfc3339_strict(started_raw) if isinstance(started_raw, str) else None
            completed_dt = parse_rfc3339_strict(completed_raw) if isinstance(completed_raw, str) else None
            if started_dt and completed_dt and completed_dt < started_dt:
                self._error(
                    "completion_integrity",
                    "REVERSED_TIMESTAMPS",
                    rel,
                    f"completed_at ({completed_raw}) precedes started_at ({started_raw}).",
                )

            # Status contradictions
            if status == "planned":
                if completed_raw is not None:
                    self._error(
                        "completion_integrity",
                        "PLANNED_HAS_COMPLETED_AT",
                        rel,
                        "Planned phase cannot have a non-null completed_at timestamp.",
                    )
                bad_tasks = [
                    t.get("task_id")
                    for t in tasks
                    if isinstance(t, dict) and t.get("status") in ("completed", "active")
                ]
                if bad_tasks:
                    self._error(
                        "completion_integrity",
                        "PLANNED_PHASE_HAS_COMPLETED_TASK",
                        rel,
                        f"Planned phase {pid} has active/completed task(s): {', '.join(map(str, bad_tasks))}",
                    )
                if pid[1:].isdigit() and int(pid[1:]) in future_phase_nums:
                    pass

            if status == "active" and completed_raw is not None:
                self._error(
                    "completion_integrity",
                    "ACTIVE_HAS_COMPLETED_AT",
                    rel,
                    "Active phase cannot have a non-null completed_at timestamp.",
                )

            if status == "historically_reported_completed":
                hc = data.get("historical_completion")
                if not isinstance(hc, dict) or hc.get("evidence_verified") is not False:
                    self._error(
                        "completion_integrity",
                        "HISTORICAL_CLAIM_MISMARKED",
                        rel,
                        "historically_reported_completed requires historical_completion.evidence_verified == false.",
                    )

            # Validate evidence_ids and review_ids resolve to real operational records (never templates/).
            ev_ids = data.get("evidence_ids", [])
            if isinstance(ev_ids, list):
                for eid in ev_ids:
                    if not isinstance(eid, str):
                        continue
                    key = f"evidence:{eid}"
                    if key in self.ambiguous_operational_keys:
                        self._error(
                            "completion_integrity",
                            "AMBIGUOUS_REFERENCE",
                            rel,
                            f"Phase {pid} references ambiguous duplicate evidence id {eid!r}.",
                        )
                    elif key not in self.operational_records:
                        self._error(
                            "completion_integrity",
                            "MISSING_EVIDENCE_REF",
                            rel,
                            f"Referenced evidence record {eid!r} not found in .brain/evidence/.",
                        )
                    elif status == "completed":
                        ev = self.operational_records[key]
                        ev_status = ev.get("verification_status")
                        if ev_status != "verified":
                            self._error(
                                "completion_integrity",
                                "UNVERIFIED_COMPLETION_EVIDENCE",
                                rel,
                                f"Completed phase {pid} references evidence {eid!r} with verification_status={ev_status!r} (must be 'verified').",
                            )
                        if not self._is_evidence_associated_with_phase(ev, pid):
                            refs = ev.get("associated_refs", [])
                            self._error(
                                "completion_integrity",
                                "UNRELATED_EVIDENCE_REF",
                                rel,
                                f"Completed phase {pid} references evidence {eid!r} not associated with {pid} (associated_refs={refs}).",
                            )

            rev_ids = data.get("review_ids", [])
            if isinstance(rev_ids, list):
                for rid in rev_ids:
                    if not isinstance(rid, str):
                        continue
                    key = f"review:{rid}"
                    if key in self.ambiguous_operational_keys:
                        self._error(
                            "completion_integrity",
                            "AMBIGUOUS_REFERENCE",
                            rel,
                            f"Phase {pid} references ambiguous duplicate review id {rid!r}.",
                        )
                    elif key not in self.operational_records:
                        self._error(
                            "completion_integrity",
                            "MISSING_REVIEW_REF",
                            rel,
                            f"Referenced review record {rid!r} not found in .brain/reviews/.",
                        )
                    else:
                        rv = self.operational_records[key]
                        if status == "completed":
                            rv_verdict = rv.get("verdict")
                            if rv_verdict != "pass":
                                self._error(
                                    "completion_integrity",
                                    "NON_PASSING_REVIEW_REF",
                                    rel,
                                    f"Completed phase {pid} references review {rid!r} with verdict={rv_verdict!r}.",
                                )
                            sup_ids = rv.get("supporting_evidence_ids", [])
                            if isinstance(sup_ids, list):
                                for eid in sup_ids:
                                    if not isinstance(eid, str):
                                        continue
                                    ev_key = f"evidence:{eid}"
                                    if ev_key in self.operational_records:
                                        ev = self.operational_records[ev_key]
                                        if not self._is_evidence_associated_with_phase(ev, pid):
                                            refs = ev.get("associated_refs", [])
                                            self._error(
                                                "completion_integrity",
                                                "UNRELATED_REVIEW_EVIDENCE_REF",
                                                rel,
                                                f"Completed phase {pid} review {rid!r} cites supporting evidence {eid!r} not associated with {pid} (associated_refs={refs}).",
                                            )

            if status == "completed":
                if not isinstance(completed_raw, str):
                    self._error("completion_integrity", "MISSING_COMPLETED_AT", rel, "Completed phase requires non-null completed_at.")
                if not ev_ids:
                    self._error("completion_integrity", "MISSING_COMPLETION_EVIDENCE", rel, "Completed phase requires non-empty evidence_ids.")
                conds = data.get("completion_conditions", [])
                unmet = [c.get("description") for c in conds if isinstance(c, dict) and not c.get("met")]
                if unmet:
                    self._error(
                        "completion_integrity",
                        "UNMET_COMPLETION_CONDITIONS",
                        rel,
                        f"Completed phase has unmet completion condition(s): {len(unmet)}",
                    )
                req_rev = (data.get("review_requirements") or {}).get("independent_review_required", False)
                if req_rev and not rev_ids:
                    self._error(
                        "completion_integrity",
                        "MISSING_COMPLETION_REVIEW",
                        rel,
                        "Completed phase requiring independent review must list review_ids.",
                    )
                if pid[1:].isdigit() and int(pid[1:]) in future_phase_nums and not ev_ids:
                    self._error(
                        "completion_integrity",
                        "FUTURE_PHASE_FALSE_COMPLETION",
                        rel,
                        f"Future phase {pid} marked completed without verified evidence.",
                    )

        # Also check operational record chronological ordering if timestamps exist.
        for key, rec in sorted(self.operational_records.items()):
            started_raw = rec.get("started_at")
            completed_raw = rec.get("completed_at")
            s_dt = parse_rfc3339_strict(started_raw) if isinstance(started_raw, str) else None
            c_dt = parse_rfc3339_strict(completed_raw) if isinstance(completed_raw, str) else None
            if s_dt and c_dt and c_dt < s_dt:
                self._error(
                    "completion_integrity",
                    "REVERSED_TIMESTAMPS",
                    key,
                    f"completed_at ({completed_raw}) precedes started_at ({started_raw}).",
                )
            ts_raw = rec.get("timestamp")
            ver_raw = rec.get("verified_at")
            t_dt = parse_rfc3339_strict(ts_raw) if isinstance(ts_raw, str) else None
            v_dt = parse_rfc3339_strict(ver_raw) if isinstance(ver_raw, str) else None
            if t_dt and v_dt and v_dt < t_dt:
                self._error(
                    "completion_integrity",
                    "REVERSED_TIMESTAMPS",
                    key,
                    f"verified_at ({ver_raw}) precedes timestamp ({ts_raw}).",
                )

    def _check_governance_consistency(self) -> None:
        const_path = self.brain_dir / "CONSTITUTION.md"
        if const_path.is_file():
            text = const_path.read_text(encoding="utf-8")
            missing_policies = [p for p in POLICY_IDS if p not in text]
            if missing_policies:
                self._error(
                    "governance_consistency",
                    "MISSING_POLICY_ID",
                    ".brain/CONSTITUTION.md",
                    f"Missing ratified policy identifier(s): {', '.join(missing_policies)}",
                )
            for pid, anchor in POLICY_ANCHORS:
                if anchor.lower() not in text.lower():
                    self._error(
                        "governance_consistency",
                        "MISSING_POLICY_ANCHOR",
                        ".brain/CONSTITUTION.md",
                        f"Expected anchor phrase {anchor!r} for {pid} not found.",
                    )
            self.stats["policies_verified"] = len(POLICY_IDS) - len(missing_policies)

        for doc in ("CONSTITUTION.md", "PROJECT.md", "START-HERE.md"):
            p = self.brain_dir / doc
            if p.is_file():
                text = p.read_text(encoding="utf-8")
                if "ACTIVE — RATIFIED BY PROJECT OWNER" not in text:
                    self._error(
                        "governance_consistency",
                        "STATUS_HEADER_DRIFT",
                        f".brain/{doc}",
                        "Expected governance status 'ACTIVE — RATIFIED BY PROJECT OWNER' not found.",
                    )
                if "**Version:** `1.0.0`" not in text:
                    self._error(
                        "governance_consistency",
                        "VERSION_HEADER_DRIFT",
                        f".brain/{doc}",
                        "Expected governance version '1.0.0' not found.",
                    )

        # Verify Git commit_sha references on tasks and reviewed_revision.git_commit on reviews.
        checked = 0
        review_checked = 0
        if self._git_available:
            for pid in sorted(self.phases.keys()):
                rel = f".brain/phases/{pid}.json"
                for task in self.phases[pid].get("tasks", []):
                    if isinstance(task, dict) and "commit_sha" in task:
                        sha = task["commit_sha"]
                        checked += 1
                        ok, reason = verify_git_commit(self.repo_root, sha)
                        if not ok:
                            self._error(
                                "governance_consistency",
                                "MISSING_GIT_COMMIT",
                                rel,
                                f"Task {task.get('task_id')} invalid Git commit {sha!r}: {reason}.",
                            )
            for key, rv in sorted(self.operational_records.items()):
                if not key.startswith("review:"):
                    continue
                rid = rv.get("id", key.split(":", 1)[1])
                rev_rel = f".brain/reviews/{rid}.json"
                rev_obj = rv.get("reviewed_revision")
                sha = rev_obj.get("git_commit") if isinstance(rev_obj, dict) else None
                review_checked += 1
                ok, reason = verify_git_commit(self.repo_root, sha)
                if not ok:
                    self._error(
                        "governance_consistency",
                        "MISSING_REVIEW_GIT_COMMIT",
                        rev_rel,
                        f"Review {rid!r} references invalid reviewed_revision.git_commit {sha!r}: {reason}.",
                    )
        else:
            self._warn(
                "governance_consistency",
                "GIT_UNAVAILABLE",
                ".",
                "Git repository check unavailable or skipped (--skip-git); task commit_sha, review reviewed_revision.git_commit verification, and tracked-file hygiene skipped.",
            )
        self.stats["commit_refs_checked"] = checked
        self.stats["review_commit_refs_checked"] = review_checked

    def _check_repository_hygiene(self) -> None:
        if not self._git_available:
            self.stats["tracked_files_checked"] = 0
            return
        tracked = git_ls_files(self.repo_root)
        self.stats["tracked_files_checked"] = len(tracked)
        for rel in tracked:
            low = rel.lower().replace("\\", "/")
            name = Path(low).name
            suffix = Path(low).suffix

            if name in ALLOWED_ENV_EXAMPLES:
                continue
            if name in SUSPICIOUS_BASENAMES:
                self._error(
                    "repository_hygiene",
                    "TRACKED_CREDENTIAL_FILE",
                    rel,
                    "Potentially sensitive credential/env file is tracked in Git (contents not shown).",
                )
            elif suffix in SUSPICIOUS_EXTS:
                self._error(
                    "repository_hygiene",
                    "TRACKED_SENSITIVE_OR_BINARY_ARTIFACT",
                    rel,
                    f"Suspicious binary/artifact/key extension ({suffix}) is tracked in Git.",
                )
            elif any(low.startswith(pref) for pref in SUSPICIOUS_PREFIXES):
                self._error(
                    "repository_hygiene",
                    "TRACKED_RUNTIME_OR_DATA_PATH",
                    rel,
                    "File inside runtime/checkpoint/data path is tracked in Git.",
                )

            # Non-disclosing secret-pattern scan on tracked text files inside governance/docs.
            if low.endswith((".md", ".json", ".txt", ".py", ".yml", ".yaml", ".toml")):
                fpath = self.repo_root / rel
                if fpath.is_file() and fpath.stat().st_size <= 2 * 1024 * 1024:
                    try:
                        txt = fpath.read_text(encoding="utf-8", errors="ignore")
                    except OSError:
                        continue
                    for label, pat in SECRET_PATTERNS:
                        if pat.search(txt):
                            self._error(
                                "repository_hygiene",
                                "SECRET_PATTERN_DETECTED",
                                rel,
                                f"Potential secret pattern '{label}' detected (matched value redacted).",
                            )

    def run(self, elapsed_start: float | None = None) -> dict[str, Any]:
        start = elapsed_start if elapsed_start is not None else time.perf_counter()
        self._run_check("structure", self._check_structure)
        self._run_check("schemas_and_records", self._check_schemas_and_records)
        self._run_check("dependency_graph", self._check_dependency_graph)
        self._run_check("roadmap_traceability", self._check_roadmap_traceability)
        self._run_check("completion_integrity", self._check_completion_integrity)
        self._run_check("governance_consistency", self._check_governance_consistency)
        self._run_check("repository_hygiene", self._check_repository_hygiene)
        elapsed = round(time.perf_counter() - start, 4)

        error_count = sum(1 for f in self.findings if f.severity == "ERROR")
        warning_count = sum(1 for f in self.findings if f.severity == "WARNING")
        passed = error_count == 0

        return {
            "validator_version": VALIDATOR_VERSION,
            "python_version": sys.version.split()[0],
            "jsonschema_version": _get_jsonschema_version(),
            "format_checker_has_datetime": "date-time" in self.format_checker.checkers,
            "repo_root": str(self.repo_root),
            "passed": passed,
            "exit_code": 0 if passed else 1,
            "elapsed_seconds": elapsed,
            "summary": {
                "checks_run": self.checks_run,
                "checks_passed": self.checks_passed,
                "error_count": error_count,
                "warning_count": warning_count,
            },
            "stats": self.stats,
            "findings": [asdict(f) for f in self.findings],
        }


def _get_jsonschema_version() -> str:
    try:
        from importlib.metadata import version

        return version("jsonschema")
    except Exception:
        return "unknown"


def _format_human_report(report: dict[str, Any], verbose: bool) -> str:
    lines: list[str] = []
    status = "PASS" if report["passed"] else "FAIL"
    lines.append(f"MARCUS-1 Static Governance Validation: {status}")
    lines.append(
        f"Validator v{report['validator_version']} | Python {report['python_version']} "
        f"| jsonschema {report['jsonschema_version']} "
        f"| date-time format plugin: {report['format_checker_has_datetime']}"
    )
    lines.append(f"Repository: {report['repo_root']}")
    s = report["summary"]
    lines.append(
        f"Checks: {s['checks_passed']}/{s['checks_run']} passed | "
        f"Errors: {s['error_count']} | Warnings: {s['warning_count']} | "
        f"Time: {report['elapsed_seconds']:.4f}s"
    )

    if verbose:
        st = report["stats"]
        lines.append("")
        lines.append("Statistics:")
        lines.append(f"  Schemas loaded: {st.get('schemas_loaded', 0)} / {len(SCHEMA_NAMES)}")
        lines.append(f"  Templates direct valid: {st.get('templates_direct_valid', [])}")
        lines.append(f"  Templates valid after substitution: {st.get('templates_substituted_valid', [])}")
        lines.append(f"  Phase records loaded: {st.get('phases_loaded', 0)} (tasks: {st.get('total_tasks', 0)})")
        lines.append(f"  Release tiers: {st.get('release_tier_counts', {})}")
        lines.append(f"  Statuses: {st.get('status_counts', {})}")
        lines.append(
            f"  DAG edges: mandatory={st.get('mandatory_edges', 0)}, "
            f"optional={st.get('optional_edges', 0)}, "
            f"topo_len={st.get('topological_order_length', 0)}"
        )
        lc = st.get("longest_mandatory_chain", {})
        if lc:
            lines.append(f"  Longest mandatory chain ({lc.get('nodes')} nodes / {lc.get('edges')} edges): {' -> '.join(lc.get('path', []))}")
        for gate in ("P42", "P56"):
            gc = st.get(f"longest_chain_to_{gate}")
            if gc:
                lines.append(f"  Critical path to {gate} ({gc.get('nodes')} nodes / {gc.get('edges')} edges): {' -> '.join(gc.get('path', []))}")
        lines.append(f"  Roadmap traced: {st.get('roadmap_features_checked', 0)} features, {st.get('roadmap_rqs_checked', 0)} RQs")
        lines.append(f"  Policies verified: {st.get('policies_verified', 0)} / 9")
        lines.append(f"  Commit refs checked: {st.get('commit_refs_checked', 0)}")
        lines.append(f"  Review commit refs checked: {st.get('review_commit_refs_checked', 0)}")
        lines.append(f"  Tracked files checked: {st.get('tracked_files_checked', 0)}")

    if report["findings"]:
        lines.append("")
        lines.append("Findings:")
        for f in report["findings"]:
            lines.append(f"  [{f['severity']}] {f['category']}/{f['code']} ({f['path']}): {f['message']}")
    elif verbose:
        lines.append("")
        lines.append("Findings: none")

    return "\n".join(lines)


def build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="MARCUS-1 read-only static governance validator (distinct from P08 brain.py)."
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Emit structured JSON report to stdout.",
    )
    parser.add_argument(
        "--verbose",
        action="store_true",
        help="Include detailed statistics in human-readable output.",
    )
    parser.add_argument(
        "--repo-root",
        type=Path,
        default=None,
        help="Override repository root path (defaults to parent of .brain/).",
    )
    parser.add_argument(
        "--skip-git",
        action="store_true",
        help="Skip Git commit existence and tracked-file hygiene checks.",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    start = time.perf_counter()
    parser = build_arg_parser()
    try:
        args = parser.parse_args(argv)
    except SystemExit as exc:
        code = exc.code if isinstance(exc.code, int) else 2
        return 0 if code == 0 else 2

    if jsonschema is None:
        msg = (
            "Execution error: required package 'jsonschema' is not installed in this "
            f"Python interpreter ({sys.executable}). {_JSONSCHEMA_IMPORT_ERROR}\n"
            "Do not install packages silently. Run with an interpreter that already has "
            "jsonschema (e.g., global Python 3.10) or request approval to update .venv."
        )
        if args.json:
            print(json.dumps({"passed": False, "exit_code": 2, "error": msg}, indent=2))
        else:
            print(msg, file=sys.stderr)
        return 2

    default_root = Path(__file__).resolve().parents[2]
    repo_root = args.repo_root.resolve() if args.repo_root is not None else default_root
    if not repo_root.is_dir():
        msg = f"Execution error: repository root does not exist or is not a directory: {repo_root}"
        if args.json:
            print(json.dumps({"passed": False, "exit_code": 2, "error": msg}, indent=2))
        else:
            print(msg, file=sys.stderr)
        return 2

    try:
        validator = GovernanceValidator(repo_root=repo_root, check_git=not args.skip_git)
        report = validator.run(elapsed_start=start)
    except Exception as exc:
        msg = f"Execution error: {exc}"
        if args.json:
            print(json.dumps({"passed": False, "exit_code": 2, "error": msg}, indent=2))
        else:
            print(msg, file=sys.stderr)
        return 2

    if args.json:
        print(json.dumps(report, indent=2))
    else:
        print(_format_human_report(report, verbose=args.verbose))
    return int(report["exit_code"])


if __name__ == "__main__":
    raise SystemExit(main())
