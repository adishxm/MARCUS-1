"""Repository discovery, safe path containment, and record file listing.

Aligned with frozen SPEC-001 v1.0.0 (Sec. 05, 09, 21, 23). Strictly stdlib and
read-only — performs no writes, subprocess calls, or network operations.
"""

from __future__ import annotations

import re
from pathlib import Path

REQUIRED_REPO_MARKERS: tuple[tuple[str, str], ...] = (
    (".brain/CONSTITUTION.md", "file"),
    (".brain/phases", "dir"),
)

TEMPLATE_DIR_NAME = "templates"

OPERATIONAL_RECORD_DIRS: dict[str, str] = {
    "phase": "phases",
    "experiment": "experiments",
    "dataset": "datasets",
    "model": "models",
    "evidence": "evidence",
    "review": "reviews",
    "decision": "decisions",
    "checkpoint": "checkpoints",
}

WINDOWS_RESERVED_NAMES: frozenset[str] = frozenset(
    {
        "CON",
        "PRN",
        "AUX",
        "NUL",
        *(f"COM{i}" for i in range(1, 10)),
        *(f"LPT{i}" for i in range(1, 10)),
    }
)

_WINDOWS_DRIVE_RE = re.compile(r"^[A-Za-z]:")


class PathSafetyError(ValueError):
    """Raised when repository discovery or path containment checks fail."""

    def __init__(self, message: str, *, code: str = "PATH_TRAVERSAL_BLOCKED") -> None:
        super().__init__(message)
        self.code = code


def _has_repo_markers(candidate: Path) -> bool:
    """Return True if candidate directory holds required MARCUS-1 markers."""
    if not candidate.is_dir():
        return False
    for rel, kind in REQUIRED_REPO_MARKERS:
        target = candidate / rel
        if kind == "file" and not target.is_file():
            return False
        if kind == "dir" and not target.is_dir():
            return False
    return True


def discover_repo_root(
    start: Path | None = None,
    explicit_root: Path | None = None,
) -> Path:
    """Locate and validate the MARCUS-1 repository root without using cwd.

    When `explicit_root` is provided, it takes strict precedence and must exist
    as a directory containing required governance markers. Otherwise, walks
    upward from `start` (defaulting to this module's directory).
    """
    if explicit_root is not None:
        if not isinstance(explicit_root, (str, Path)):
            raise PathSafetyError(
                f"Invalid explicit repository root type: {type(explicit_root).__name__}",
                code="INVALID_REPO_ROOT",
            )
        root = Path(explicit_root).resolve()
        if not root.exists():
            raise PathSafetyError(
                f"Explicit repository root does not exist: {root}",
                code="INVALID_REPO_ROOT",
            )
        if not root.is_dir():
            raise PathSafetyError(
                f"Explicit repository root is not a directory: {root}",
                code="INVALID_REPO_ROOT",
            )
        if not _has_repo_markers(root):
            raise PathSafetyError(
                f"Explicit repository root is missing required .brain/ markers: {root}",
                code="INVALID_REPO_ROOT",
            )
        return root

    origin = Path(start).resolve() if start is not None else Path(__file__).resolve().parent
    if origin.is_file():
        origin = origin.parent

    for candidate in (origin, *origin.parents):
        if _has_repo_markers(candidate):
            return candidate.resolve()

    raise PathSafetyError(
        f"Could not locate MARCUS-1 repository root walking upward from: {origin}",
        code="INVALID_REPO_ROOT",
    )


def _is_windows_reserved_component(segment: str) -> bool:
    """Return True if a path segment matches a Windows reserved device name."""
    cleaned = segment.rstrip(" .")
    if not cleaned:
        return False
    stem = cleaned.split(".", 1)[0].upper()
    return stem in WINDOWS_RESERVED_NAMES


def resolve_safe(
    repo_root: Path,
    rel_path: str | Path,
    *,
    must_exist: bool = False,
    expect_file: bool | None = None,
) -> Path:
    """Resolve a repository-relative path while enforcing strict containment.

    Rejects empty/blank inputs, null bytes, POSIX/Windows absolute paths,
    drive-qualified relative paths (e.g. ``D:file``), UNC paths, Windows
    reserved device names, ``..`` escapes, and symlink/junction escapes outside
    ``repo_root.resolve()``.
    """
    if not isinstance(rel_path, (str, Path)):
        raise PathSafetyError(
            f"Path input must be str or Path, got {type(rel_path).__name__}."
        )
    raw = str(rel_path)
    if not raw or not raw.strip():
        raise PathSafetyError("Path input must not be empty or whitespace-only.")
    if "\x00" in raw:
        raise PathSafetyError("Path input must not contain null bytes.")
    if raw.startswith(("\\\\", "//")):
        raise PathSafetyError(f"UNC or network path is not permitted: {raw!r}")
    if _WINDOWS_DRIVE_RE.match(raw):
        raise PathSafetyError(f"Drive-qualified path is not permitted: {raw!r}")
    if raw.startswith(("/", "\\")):
        raise PathSafetyError(f"Absolute path is not permitted: {raw!r}")

    parts = [seg for seg in re.split(r"[\\/]+", raw) if seg not in ("", ".")]
    if not parts:
        raise PathSafetyError(f"Path input resolves to no relative components: {raw!r}")
    for seg in parts:
        if _is_windows_reserved_component(seg):
            raise PathSafetyError(
                f"Windows reserved device name is not permitted: {seg!r}"
            )

    root_resolved = Path(repo_root).resolve()
    candidate = root_resolved.joinpath(*parts)
    resolved = candidate.resolve(strict=False)

    if not resolved.is_relative_to(root_resolved):
        raise PathSafetyError(
            f"Path escapes repository root boundary: {raw!r}"
        )

    if must_exist and not resolved.exists():
        raise FileNotFoundError(f"Required artifact not found: {raw!r}")

    if expect_file is True and resolved.exists() and not resolved.is_file():
        raise PathSafetyError(f"Expected a file but found a directory: {raw!r}")
    if expect_file is False and resolved.exists() and not resolved.is_dir():
        raise PathSafetyError(f"Expected a directory but found a file: {raw!r}")

    return resolved


def is_template_path(repo_root: Path, candidate: Path) -> bool:
    """Return True if candidate resides inside `<repo_root>/.brain/templates/`."""
    root_resolved = Path(repo_root).resolve()
    templates_dir = (root_resolved / ".brain" / TEMPLATE_DIR_NAME).resolve(strict=False)
    cand_resolved = Path(candidate).resolve(strict=False)
    return cand_resolved.is_relative_to(templates_dir)


def list_record_files(repo_root: Path, record_type: str) -> list[Path]:
    """Return sorted operational `*.json` record paths for a known record type.

    Explicitly verifies resolved-path containment for both the operational
    directory and every discovered JSON file via `resolve_safe()`. Returns an
    empty list when optional approved directories (such as `.brain/models/` or
    `.brain/checkpoints/`) do not exist yet. Templates are always excluded.
    """
    if not isinstance(record_type, str) or record_type not in OPERATIONAL_RECORD_DIRS:
        raise ValueError(
            f"Unknown record_type {record_type!r} (expected one of {sorted(OPERATIONAL_RECORD_DIRS)})."
        )
    root_resolved = Path(repo_root).resolve()
    dirname = OPERATIONAL_RECORD_DIRS[record_type]
    raw_dir = root_resolved / ".brain" / dirname
    if not raw_dir.exists() and not raw_dir.is_symlink():
        return []

    rec_dir = resolve_safe(
        root_resolved,
        f".brain/{dirname}",
        must_exist=True,
        expect_file=False,
    )
    files: list[Path] = []
    for entry in rec_dir.glob("*.json"):
        if not entry.is_file():
            continue
        resolved = resolve_safe(
            root_resolved,
            f".brain/{dirname}/{entry.name}",
            must_exist=True,
            expect_file=True,
        )
        if not is_template_path(root_resolved, resolved):
            files.append(resolved)
    return sorted(files, key=lambda p: p.name)
