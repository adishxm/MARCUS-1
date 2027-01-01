#!/usr/bin/env python3
"""TDD RED tests for MARCUS-1 P08 strict JSON loading, schemas & timestamps.

Interface alignment with frozen SPEC-001 v1.0.0 (Sec. 05, 10, 12, 24):
- Prescribed / reused from validate_governance.py: `load_json_strict` (extended
  here with NaN/Infinity rejection without modifying validate_governance.py).
- Additional proposed module & interfaces (exact names not prescribed by
  SPEC-001): `controller.schema_loading` (`SchemaValidationError`, `SCHEMA_NAMES`,
  `SUPPORTED_SCHEMA_VERSIONS`, `EXAMPLE_IDS`, `load_schemas`, `validate_record`,
  `validate_timestamp`, `check_chronological_order`).

Uses lazy imports so `unittest` discovers every individual test method even
before `.brain/controller/schema_loading.py` is implemented (RED phase).

Run with project .venv Python:
    .\\.venv\\Scripts\\python.exe -B -m unittest discover -s .brain/controller/tests -p "test_*.py" -v
"""

from __future__ import annotations

import json
import shutil
import socket
import sys
import tempfile
import unittest
from pathlib import Path
from types import ModuleType
from unittest import mock

REPO_ROOT = Path(__file__).resolve().parents[3]
BRAIN_DIR = REPO_ROOT / ".brain"


def _load_schema_loading() -> ModuleType:
    """Lazy-import `controller.schema_loading` so unittest discovers all tests in RED."""
    if str(BRAIN_DIR) not in sys.path:
        sys.path.insert(0, str(BRAIN_DIR))
    from controller import schema_loading  # type: ignore[import-not-found]

    return schema_loading


def _make_schema_repo(base: Path) -> Path:
    """Copy real schemas and templates into an isolated temporary repository."""
    repo = base / "repo"
    (repo / ".brain" / "phases").mkdir(parents=True)
    (repo / ".brain" / "CONSTITUTION.md").write_text("# Constitution\n", encoding="utf-8")
    shutil.copytree(BRAIN_DIR / "schemas", repo / ".brain" / "schemas")
    shutil.copytree(BRAIN_DIR / "templates", repo / ".brain" / "templates")
    return repo


def _load_template(repo: Path, name: str) -> dict:
    tpl = json.loads((repo / ".brain" / "templates" / f"{name}.template.json").read_text(encoding="utf-8"))
    raw = json.dumps(tpl)
    raw = raw.replace("<REPLACE_RFC3339_TIMESTAMP>", "2027-01-01T10:00:00Z")
    raw = raw.replace("<REPLACE_GIT_COMMIT_SHA>", "abcdef1")
    return json.loads(raw)


class TestStrictJsonLoading(unittest.TestCase):
    """SPEC-001 Sec. 10: Strict UTF-8 JSON loading."""

    def test_01_valid_utf8_json_loads(self) -> None:
        sl = _load_schema_loading()
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "ok.json"
            p.write_text('{"id": "P08", "note": "अनुसंधान"}', encoding="utf-8")
            data = sl.load_json_strict(p)
            self.assertEqual(data["id"], "P08")
            self.assertEqual(data["note"], "अनुसंधान")

    def test_02_malformed_json_rejected(self) -> None:
        sl = _load_schema_loading()
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "bad.json"
            p.write_text('{"id": "P08",}', encoding="utf-8")
            with self.assertRaises(json.JSONDecodeError):
                sl.load_json_strict(p)

    def test_03_duplicate_top_level_key_rejected(self) -> None:
        sl = _load_schema_loading()
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "dup_top.json"
            p.write_text('{"a": 1, "a": 2}', encoding="utf-8")
            with self.assertRaises(ValueError):
                sl.load_json_strict(p)

    def test_04_duplicate_nested_key_rejected(self) -> None:
        sl = _load_schema_loading()
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "dup_nested.json"
            p.write_text('{"outer": {"x": 1, "y": {"z": 2, "z": 3}}}', encoding="utf-8")
            with self.assertRaises(ValueError):
                sl.load_json_strict(p)

    def test_05_invalid_utf8_bytes_rejected(self) -> None:
        sl = _load_schema_loading()
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "bad_utf8.json"
            p.write_bytes(b'{"a": "\xff\xfe"}')
            with self.assertRaises(UnicodeDecodeError):
                sl.load_json_strict(p)

    def test_06_nonstandard_nan_and_infinity_rejected(self) -> None:
        sl = _load_schema_loading()
        with tempfile.TemporaryDirectory() as td:
            for payload in ('{"v": NaN}', '{"v": Infinity}', '{"v": -Infinity}'):
                with self.subTest(payload=payload):
                    p = Path(td) / "nonstd.json"
                    p.write_text(payload, encoding="utf-8")
                    with self.assertRaises(ValueError):
                        sl.load_json_strict(p)


class TestSchemaLoadingAndValidation(unittest.TestCase):
    """SPEC-001 Sec. 10: Draft 2020-12 schema loading & all 8 record types."""

    def test_07_all_eight_live_schemas_load_and_validate_offline(self) -> None:
        sl = _load_schema_loading()
        with tempfile.TemporaryDirectory() as td:
            repo = _make_schema_repo(Path(td))
            with (
                mock.patch("urllib.request.urlopen", side_effect=AssertionError("Network access forbidden")) as m_url,
                mock.patch.object(socket, "create_connection", side_effect=AssertionError("Socket connection forbidden")) as m_conn,
                mock.patch.object(socket.socket, "connect", side_effect=AssertionError("Socket connect forbidden")) as m_sconn,
            ):
                schemas = sl.load_schemas(repo)
            m_url.assert_not_called()
            m_conn.assert_not_called()
            m_sconn.assert_not_called()
            self.assertEqual(set(schemas.keys()), set(sl.SCHEMA_NAMES))
            self.assertEqual(len(schemas), 8)

    def test_08_missing_schema_file_rejected(self) -> None:
        sl = _load_schema_loading()
        with tempfile.TemporaryDirectory() as td:
            repo = _make_schema_repo(Path(td))
            (repo / ".brain" / "schemas" / "model.schema.json").unlink()
            with self.assertRaises(sl.SchemaValidationError):
                sl.load_schemas(repo)

    def test_09_invalid_local_ref_in_schema_rejected(self) -> None:
        sl = _load_schema_loading()
        with tempfile.TemporaryDirectory() as td:
            repo = _make_schema_repo(Path(td))
            target = repo / ".brain" / "schemas" / "model.schema.json"
            s = json.loads(target.read_text(encoding="utf-8"))
            s["properties"]["id"] = {"$ref": "#/$defs/nonexistent_def"}
            target.write_text(json.dumps(s), encoding="utf-8")
            with self.assertRaises(sl.SchemaValidationError):
                sl.load_schemas(repo)

    def test_10_unexpected_external_ref_in_schema_rejected_without_network(self) -> None:
        sl = _load_schema_loading()
        with tempfile.TemporaryDirectory() as td:
            repo = _make_schema_repo(Path(td))
            target = repo / ".brain" / "schemas" / "model.schema.json"
            s = json.loads(target.read_text(encoding="utf-8"))
            s["properties"]["id"] = {"$ref": "https://example.invalid/remote.schema.json"}
            target.write_text(json.dumps(s), encoding="utf-8")
            with (
                mock.patch("urllib.request.urlopen", side_effect=AssertionError("Network access forbidden")) as m_url,
                mock.patch.object(socket, "create_connection", side_effect=AssertionError("Socket connection forbidden")) as m_conn,
                mock.patch.object(socket.socket, "connect", side_effect=AssertionError("Socket connect forbidden")) as m_sconn,
            ):
                with self.assertRaises(sl.SchemaValidationError):
                    sl.load_schemas(repo)
            m_url.assert_not_called()
            m_conn.assert_not_called()
            m_sconn.assert_not_called()

    def test_11_all_eight_record_types_validate_when_placeholders_allowed(self) -> None:
        sl = _load_schema_loading()
        with tempfile.TemporaryDirectory() as td:
            repo = _make_schema_repo(Path(td))
            schemas = sl.load_schemas(repo)
            for name in sl.SCHEMA_NAMES:
                with self.subTest(record_type=name):
                    rec = _load_template(repo, name)
                    findings = sl.validate_record(rec, name, schemas, allow_template=True)
                    errors = [f for f in findings if f["severity"] == "ERROR"]
                    self.assertEqual(errors, [], f"{name} failed template validation: {errors}")

    def test_12_missing_required_property_rejected(self) -> None:
        sl = _load_schema_loading()
        with tempfile.TemporaryDirectory() as td:
            repo = _make_schema_repo(Path(td))
            schemas = sl.load_schemas(repo)
            rec = _load_template(repo, "phase")
            del rec["title"]
            findings = sl.validate_record(rec, "phase", schemas, allow_template=True)
            self.assertTrue(any(f["severity"] == "ERROR" for f in findings))

    def test_13_unknown_property_rejected(self) -> None:
        sl = _load_schema_loading()
        with tempfile.TemporaryDirectory() as td:
            repo = _make_schema_repo(Path(td))
            schemas = sl.load_schemas(repo)
            rec = _load_template(repo, "decision")
            rec["unexpected_field"] = "should_fail"
            findings = sl.validate_record(rec, "decision", schemas, allow_template=True)
            self.assertTrue(any(f["severity"] == "ERROR" for f in findings))

    def test_14_invalid_record_type_rejected(self) -> None:
        sl = _load_schema_loading()
        with tempfile.TemporaryDirectory() as td:
            repo = _make_schema_repo(Path(td))
            schemas = sl.load_schemas(repo)
            rec = _load_template(repo, "dataset")
            rec["record_type"] = "model"
            findings = sl.validate_record(rec, "dataset", schemas, allow_template=True)
            self.assertTrue(any(f["severity"] == "ERROR" for f in findings))

    def test_15_unsupported_schema_version_rejected(self) -> None:
        sl = _load_schema_loading()
        with tempfile.TemporaryDirectory() as td:
            repo = _make_schema_repo(Path(td))
            schemas = sl.load_schemas(repo)
            rec = _load_template(repo, "evidence")
            rec["schema_version"] = "9.9.9"
            findings = sl.validate_record(rec, "evidence", schemas, allow_template=True)
            self.assertTrue(any(f["code"] == "UNSUPPORTED_SCHEMA_VERSION" for f in findings))

    def test_16_example_id_and_placeholder_rejected_in_operational_mode(self) -> None:
        sl = _load_schema_loading()
        with tempfile.TemporaryDirectory() as td:
            repo = _make_schema_repo(Path(td))
            schemas = sl.load_schemas(repo)
            rec = _load_template(repo, "evidence")  # contains example id EV-000 & REPLACE: text
            findings = sl.validate_record(rec, "evidence", schemas, allow_template=False)
            codes = {f["code"] for f in findings if f["severity"] == "ERROR"}
            self.assertIn("TEMPLATE_EXAMPLE_ID_LEAK", codes)
            self.assertIn("PLACEHOLDER_LEAK", codes)


class TestTimestampValidation(unittest.TestCase):
    """SPEC-001 Sec. 12: Strict RFC 3339 calendar & chronological validation."""

    def test_17_valid_utc_offset_and_fractional_timestamps(self) -> None:
        sl = _load_schema_loading()
        for ts in (
            "2027-01-01T12:30:45Z",
            "2027-01-01T18:00:45+05:30",
            "2027-01-01T07:00:45.123456Z",
            "2027-01-01T07:00:45.1234567+05:30",
            "2028-02-29T00:00:00Z",  # valid leap year
        ):
            with self.subTest(ts=ts):
                dt = sl.validate_timestamp(ts)
                self.assertIsNotNone(dt)
                self.assertIsNotNone(dt.tzinfo)

    def test_18_invalid_calendar_missing_tz_and_non_leap_rejected(self) -> None:
        sl = _load_schema_loading()
        for ts in (
            "bogus",
            "2027-01-01",
            "2027-01-01T12:00:00",  # missing timezone
            "2027-02-30T00:00:00Z",  # impossible calendar date
            "2027-02-29T00:00:00Z",  # non-leap year
            "2027-04-31T00:00:00Z",  # April has 30 days
            "2027-13-01T00:00:00Z",  # month 13
            "2027-01-01T25:00:00Z",  # hour 25
            "   ",
        ):
            with self.subTest(ts=ts):
                self.assertIsNone(sl.validate_timestamp(ts))

    def test_19_chronological_ordering_across_timezones(self) -> None:
        sl = _load_schema_loading()
        # 2027-01-01T18:00:00+05:30 == 2027-01-01T12:30:00Z
        self.assertTrue(sl.check_chronological_order("2027-01-01T12:30:00Z", "2027-01-01T18:00:00+05:30"))
        self.assertTrue(sl.check_chronological_order("2027-01-01T12:00:00Z", "2027-01-01T18:00:00+05:30"))
        self.assertFalse(sl.check_chronological_order("2027-01-01T13:00:00Z", "2027-01-01T18:00:00+05:30"))
        self.assertFalse(sl.check_chronological_order("2027-02-30T00:00:00Z", "2027-03-01T00:00:00Z"))


if __name__ == "__main__":
    unittest.main()
