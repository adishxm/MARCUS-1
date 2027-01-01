#!/usr/bin/env python3
"""TDD RED tests for MARCUS-1 P08 controller path safety & repo discovery.

Interface alignment with frozen SPEC-001 v1.0.0 (Sec. 05, 09, 21, 23, 24):
- Prescribed by SPEC-001: `paths.resolve_safe(repo_root, rel_path, ...)`
- Additional proposed interfaces (not prescribed by exact name in SPEC-001):
  `PathSafetyError`, `discover_repo_root`, `is_template_path`, `list_record_files`.

Uses lazy imports so `unittest` discovers every individual test method even
before `.brain/controller/paths.py` is implemented (RED phase).

Run with project .venv Python:
    .\\.venv\\Scripts\\python.exe -B -m unittest discover -s .brain/controller/tests -p "test_*.py" -v
"""

from __future__ import annotations

import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from types import ModuleType
from unittest import mock

REPO_ROOT = Path(__file__).resolve().parents[3]
BRAIN_DIR = REPO_ROOT / ".brain"


def _load_paths() -> ModuleType:
    """Lazy-import `controller.paths` so unittest discovers all tests in RED."""
    if str(BRAIN_DIR) not in sys.path:
        sys.path.insert(0, str(BRAIN_DIR))
    from controller import paths  # type: ignore[import-not-found]

    return paths


def _make_minimal_repo(base: Path, name: str = "repo") -> Path:
    """Create a minimal valid MARCUS-1 repository marker layout inside base."""
    repo = base / name
    (repo / ".brain" / "phases").mkdir(parents=True)
    (repo / ".brain" / "CONSTITUTION.md").write_text("# Constitution\n", encoding="utf-8")
    (repo / ".brain" / "templates").mkdir(parents=True)
    return repo


class TestRepositoryDiscovery(unittest.TestCase):
    """SPEC-001 Sec. 09: Repository-root discovery."""

    def test_01_valid_repo_root_discovered_directly(self) -> None:
        cp = _load_paths()
        with tempfile.TemporaryDirectory() as td:
            repo = _make_minimal_repo(Path(td))
            found = cp.discover_repo_root(start=repo)
            self.assertEqual(found, repo.resolve())

    def test_02_discovery_from_deeply_nested_directory(self) -> None:
        cp = _load_paths()
        with tempfile.TemporaryDirectory() as td:
            repo = _make_minimal_repo(Path(td))
            nested = repo / ".brain" / "specifications" / "sub" / "deep"
            nested.mkdir(parents=True)
            found = cp.discover_repo_root(start=nested)
            self.assertEqual(found, repo.resolve())

    def test_03_explicit_repo_root_override_wins(self) -> None:
        cp = _load_paths()
        with tempfile.TemporaryDirectory() as td:
            repo_a = _make_minimal_repo(Path(td), "repo_a")
            repo_b = _make_minimal_repo(Path(td), "repo_b")
            found = cp.discover_repo_root(start=repo_a, explicit_root=repo_b)
            self.assertEqual(found, repo_b.resolve())

    def test_04_missing_repository_markers_rejected(self) -> None:
        cp = _load_paths()
        with tempfile.TemporaryDirectory() as td:
            empty = Path(td) / "not_a_repo"
            (empty / ".brain").mkdir(parents=True)
            with self.assertRaises(cp.PathSafetyError):
                cp.discover_repo_root(start=empty)

    def test_05_nonexistent_explicit_root_rejected(self) -> None:
        cp = _load_paths()
        with tempfile.TemporaryDirectory() as td:
            missing = Path(td) / "does_not_exist"
            with self.assertRaises(cp.PathSafetyError):
                cp.discover_repo_root(explicit_root=missing)

    def test_06_explicit_root_pointing_to_file_rejected(self) -> None:
        cp = _load_paths()
        with tempfile.TemporaryDirectory() as td:
            f = Path(td) / "plain_file.txt"
            f.write_text("hello", encoding="utf-8")
            with self.assertRaises(cp.PathSafetyError):
                cp.discover_repo_root(explicit_root=f)

    def test_07_repo_path_with_spaces_supported(self) -> None:
        cp = _load_paths()
        with tempfile.TemporaryDirectory() as td:
            repo = _make_minimal_repo(Path(td), "MARCUS 1 research repo")
            nested = repo / "sub dir with spaces"
            nested.mkdir()
            self.assertEqual(cp.discover_repo_root(start=nested), repo.resolve())

    def test_08_repo_path_with_unicode_supported(self) -> None:
        cp = _load_paths()
        with tempfile.TemporaryDirectory() as td:
            repo = _make_minimal_repo(Path(td), "MARCUS-1-अनुसंधान")
            self.assertEqual(cp.discover_repo_root(start=repo), repo.resolve())

    def test_09_discovery_is_deterministic_across_repeated_calls(self) -> None:
        cp = _load_paths()
        with tempfile.TemporaryDirectory() as td:
            repo = _make_minimal_repo(Path(td))
            nested = repo / "a" / "b"
            nested.mkdir(parents=True)
            results = [cp.discover_repo_root(start=nested) for _ in range(5)]
            self.assertEqual(len(set(results)), 1)
            self.assertEqual(results[0], repo.resolve())

    def test_10_discovery_is_read_only_and_creates_no_files(self) -> None:
        cp = _load_paths()
        with tempfile.TemporaryDirectory() as td:
            repo = _make_minimal_repo(Path(td))
            before = sorted(p.relative_to(repo) for p in repo.rglob("*"))
            _ = cp.discover_repo_root(start=repo / ".brain" / "phases")
            after = sorted(p.relative_to(repo) for p in repo.rglob("*"))
            self.assertEqual(before, after)


class TestSafePathContainment(unittest.TestCase):
    """SPEC-001 Sec. 09, 21, 23: Safe path resolution (`paths.resolve_safe`)."""

    def test_11_valid_relative_posix_and_windows_separators(self) -> None:
        cp = _load_paths()
        with tempfile.TemporaryDirectory() as td:
            repo = _make_minimal_repo(Path(td))
            target = repo / ".brain" / "phases" / "P08.json"
            target.write_text("{}", encoding="utf-8")
            p_posix = cp.resolve_safe(repo, ".brain/phases/P08.json", must_exist=True, expect_file=True)
            p_win = cp.resolve_safe(repo, r".brain\phases\P08.json", must_exist=True, expect_file=True)
            self.assertEqual(p_posix, target.resolve())
            self.assertEqual(p_win, target.resolve())

    def test_12_parent_directory_traversal_rejected(self) -> None:
        cp = _load_paths()
        with tempfile.TemporaryDirectory() as td:
            repo = _make_minimal_repo(Path(td))
            for bad in ("../outside.txt", ".brain/../../outside.txt", r"..\outside.txt"):
                with self.subTest(bad=bad):
                    with self.assertRaises(cp.PathSafetyError):
                        cp.resolve_safe(repo, bad)

    def test_13_absolute_paths_rejected(self) -> None:
        cp = _load_paths()
        with tempfile.TemporaryDirectory() as td:
            repo = _make_minimal_repo(Path(td))
            for bad in ("/etc/passwd", r"\Windows\System32", str(repo / "README.md")):
                with self.subTest(bad=bad):
                    with self.assertRaises(cp.PathSafetyError):
                        cp.resolve_safe(repo, bad)

    def test_14_windows_drive_qualified_and_unc_paths_rejected(self) -> None:
        cp = _load_paths()
        with tempfile.TemporaryDirectory() as td:
            repo = _make_minimal_repo(Path(td))
            for bad in (r"C:\Windows\win.ini", r"D:relative_drive.txt", r"\\server\share\file.json"):
                with self.subTest(bad=bad):
                    with self.assertRaises(cp.PathSafetyError):
                        cp.resolve_safe(repo, bad)

    def test_15_windows_reserved_device_names_rejected(self) -> None:
        cp = _load_paths()
        with tempfile.TemporaryDirectory() as td:
            repo = _make_minimal_repo(Path(td))
            for bad in ("CON", "CON.json", "NUL.txt", "aux.json", "COM1.json", "LPT9.md"):
                with self.subTest(bad=bad):
                    with self.assertRaises(cp.PathSafetyError):
                        cp.resolve_safe(repo, f".brain/evidence/{bad}")

    def test_16_null_byte_and_empty_inputs_rejected(self) -> None:
        cp = _load_paths()
        with tempfile.TemporaryDirectory() as td:
            repo = _make_minimal_repo(Path(td))
            for bad in ("", "   ", "a\x00b.json"):
                with self.subTest(bad=bad):
                    with self.assertRaises(cp.PathSafetyError):
                        cp.resolve_safe(repo, bad)

    def test_17_missing_artifact_rejected_when_must_exist(self) -> None:
        cp = _load_paths()
        with tempfile.TemporaryDirectory() as td:
            repo = _make_minimal_repo(Path(td))
            with self.assertRaises((FileNotFoundError, cp.PathSafetyError)):
                cp.resolve_safe(repo, ".brain/evidence/EV-999.json", must_exist=True)

    def test_18_file_vs_directory_expectation_enforced(self) -> None:
        cp = _load_paths()
        with tempfile.TemporaryDirectory() as td:
            repo = _make_minimal_repo(Path(td))
            f = repo / ".brain" / "phases" / "P08.json"
            f.write_text("{}", encoding="utf-8")
            with self.assertRaises(cp.PathSafetyError):
                cp.resolve_safe(repo, ".brain/phases", must_exist=True, expect_file=True)
            with self.assertRaises(cp.PathSafetyError):
                cp.resolve_safe(repo, ".brain/phases/P08.json", must_exist=True, expect_file=False)

    def test_19_symlink_escape_rejected_mocked(self) -> None:
        """Platform-independent containment check simulating symlink/junction escape."""
        cp = _load_paths()
        with tempfile.TemporaryDirectory() as td:
            base = Path(td)
            repo = _make_minimal_repo(base)
            outside = (base / "outside_secret.json").resolve()
            real_resolve = Path.resolve
            repo_resolved = real_resolve(repo)

            def fake_resolve(self: Path, strict: bool = False) -> Path:
                if self.name == "escape_link.json":
                    return outside
                if self == repo:
                    return repo_resolved
                return real_resolve(self, strict=strict)

            with mock.patch.object(Path, "resolve", fake_resolve):
                with self.assertRaises(cp.PathSafetyError):
                    cp.resolve_safe(repo, ".brain/evidence/escape_link.json")

    def test_20_template_path_detection_and_optional_empty_dirs(self) -> None:
        cp = _load_paths()
        with tempfile.TemporaryDirectory() as td:
            repo = _make_minimal_repo(Path(td))
            tpl = repo / ".brain" / "templates" / "evidence.template.json"
            tpl.write_text("{}", encoding="utf-8")
            ev_dir = repo / ".brain" / "evidence"
            ev_dir.mkdir(parents=True)
            ev = ev_dir / "EV-9001.json"
            ev.write_text("{}", encoding="utf-8")

            self.assertTrue(cp.is_template_path(repo, tpl))
            self.assertFalse(cp.is_template_path(repo, ev))
            # Optional approved directories (.brain/models/, .brain/checkpoints/) return [] when absent.
            self.assertEqual(cp.list_record_files(repo, "model"), [])
            self.assertEqual(cp.list_record_files(repo, "checkpoint"), [])
            self.assertEqual(cp.list_record_files(repo, "evidence"), [ev.resolve()])

    def test_21_symlink_escape_rejected_real_fs(self) -> None:
        """Real filesystem symlink escape integration test (skips only if OS denies symlink privilege)."""
        cp = _load_paths()
        with tempfile.TemporaryDirectory() as td:
            base = Path(td)
            repo = _make_minimal_repo(base)
            outside = base / "secret.txt"
            outside.write_text("outside", encoding="utf-8")
            ev_dir = repo / ".brain" / "evidence"
            ev_dir.mkdir(parents=True)
            escape = ev_dir / "escape.json"
            try:
                os.symlink(outside, escape)
            except (OSError, NotImplementedError) as exc:
                self.skipTest(f"OS symlink privilege unavailable on this environment: {exc}")
            with self.assertRaises(cp.PathSafetyError):
                cp.resolve_safe(repo, ".brain/evidence/escape.json", must_exist=True)

    def test_22_windows_junction_escape_rejected_real_fs(self) -> None:
        """Real Windows NTFS junction escape test (runs unprivileged on Windows where mklink /J works)."""
        cp = _load_paths()
        if sys.platform != "win32":
            self.skipTest("Windows NTFS junction test applies only on win32.")
        with tempfile.TemporaryDirectory() as td:
            base = Path(td)
            repo = _make_minimal_repo(base)
            outside_dir = base / "outside_dir"
            outside_dir.mkdir()
            (outside_dir / "secret.json").write_text("{}", encoding="utf-8")
            ev_dir = repo / ".brain" / "evidence"
            ev_dir.mkdir(parents=True)
            junction = ev_dir / "junc_escape"
            proc = subprocess.run(
                ["cmd", "/c", "mklink", "/J", str(junction), str(outside_dir)],
                capture_output=True,
                text=True,
            )
            if proc.returncode != 0:
                self.skipTest(f"Windows junction creation unavailable: {proc.stderr.strip() or proc.stdout.strip()}")
            try:
                with self.assertRaises(cp.PathSafetyError):
                    cp.resolve_safe(repo, ".brain/evidence/junc_escape/secret.json", must_exist=True)
            finally:
                if junction.exists():
                    subprocess.run(["cmd", "/c", "rmdir", str(junction)], capture_output=True)


class TestOperationalRecordDiscoveryContainment(unittest.TestCase):
    """TASK-002B-R1: Explicit directory- and file-level containment in list_record_files()."""

    def test_23_list_record_files_valid_sorted_and_excludes_templates(self) -> None:
        cp = _load_paths()
        with tempfile.TemporaryDirectory() as td:
            repo = _make_minimal_repo(Path(td))
            ev_dir = repo / ".brain" / "evidence"
            ev_dir.mkdir(parents=True)
            for name in ("EV-9003.json", "EV-9001.json", "EV-9002.json", "notes.md"):
                (ev_dir / name).write_text("{}", encoding="utf-8")
            (repo / ".brain" / "templates" / "EV-9000.json").write_text("{}", encoding="utf-8")

            found = cp.list_record_files(repo, "evidence")
            self.assertEqual([p.name for p in found], ["EV-9001.json", "EV-9002.json", "EV-9003.json"])

    def test_24_list_record_files_rejects_directory_escape_mocked(self) -> None:
        cp = _load_paths()
        with tempfile.TemporaryDirectory() as td:
            base = Path(td)
            repo = _make_minimal_repo(base)
            ev_dir = repo / ".brain" / "evidence"
            ev_dir.mkdir(parents=True)
            (ev_dir / "EV-9001.json").write_text("{}", encoding="utf-8")
            outside_dir = (base / "outside_evidence").resolve()
            outside_dir.mkdir()
            real_resolve = Path.resolve
            repo_resolved = real_resolve(repo)

            def fake_resolve(self: Path, strict: bool = False) -> Path:
                if self.name == "evidence" and self.parent.name == ".brain":
                    return outside_dir
                if self == repo:
                    return repo_resolved
                return real_resolve(self, strict=strict)

            with mock.patch.object(Path, "resolve", fake_resolve):
                with self.assertRaises(cp.PathSafetyError):
                    cp.list_record_files(repo, "evidence")

    def test_25_list_record_files_rejects_file_escape_mocked(self) -> None:
        cp = _load_paths()
        with tempfile.TemporaryDirectory() as td:
            base = Path(td)
            repo = _make_minimal_repo(base)
            ev_dir = repo / ".brain" / "evidence"
            ev_dir.mkdir(parents=True)
            (ev_dir / "escape_ev.json").write_text("{}", encoding="utf-8")
            outside_file = (base / "outside.json").resolve()
            real_resolve = Path.resolve
            repo_resolved = real_resolve(repo)

            def fake_resolve(self: Path, strict: bool = False) -> Path:
                if self.name == "escape_ev.json":
                    return outside_file
                if self == repo:
                    return repo_resolved
                return real_resolve(self, strict=strict)

            with mock.patch.object(Path, "resolve", fake_resolve):
                with self.assertRaises(cp.PathSafetyError):
                    cp.list_record_files(repo, "evidence")

    def test_26_list_record_files_rejects_windows_junction_directory_escape(self) -> None:
        cp = _load_paths()
        if sys.platform != "win32":
            self.skipTest("Windows NTFS junction test applies only on win32.")
        with tempfile.TemporaryDirectory() as td:
            base = Path(td)
            repo = _make_minimal_repo(base)
            outside_dir = base / "outside_models"
            outside_dir.mkdir()
            (outside_dir / "MDL-9001.json").write_text("{}", encoding="utf-8")
            models_dir = repo / ".brain" / "models"
            proc = subprocess.run(
                ["cmd", "/c", "mklink", "/J", str(models_dir), str(outside_dir)],
                capture_output=True,
                text=True,
            )
            if proc.returncode != 0:
                self.skipTest(f"Windows junction creation unavailable: {proc.stderr.strip() or proc.stdout.strip()}")
            try:
                with self.assertRaises(cp.PathSafetyError):
                    cp.list_record_files(repo, "model")
            finally:
                if models_dir.exists():
                    subprocess.run(["cmd", "/c", "rmdir", str(models_dir)], capture_output=True)

    def test_27_list_record_files_rejects_symlink_file_escape_real_fs(self) -> None:
        cp = _load_paths()
        with tempfile.TemporaryDirectory() as td:
            base = Path(td)
            repo = _make_minimal_repo(base)
            outside = base / "outside_ev.json"
            outside.write_text("{}", encoding="utf-8")
            ev_dir = repo / ".brain" / "evidence"
            ev_dir.mkdir(parents=True)
            link = ev_dir / "EV-9099.json"
            try:
                os.symlink(outside, link)
            except (OSError, NotImplementedError) as exc:
                self.skipTest(f"OS symlink privilege unavailable on this environment: {exc}")
            with self.assertRaises(cp.PathSafetyError):
                cp.list_record_files(repo, "evidence")


if __name__ == "__main__":
    unittest.main()
