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


class TestDefensiveValidationR1(unittest.TestCase):
    """TASK-002B-R1: Malformed field types, sub-microsecond order, and $dynamicRef."""

    def test_20_unhashable_and_malformed_top_level_fields_do_not_crash(self) -> None:
        sl = _load_schema_loading()
        with tempfile.TemporaryDirectory() as td:
            repo = _make_schema_repo(Path(td))
            schemas = sl.load_schemas(repo)
            bad_values: list[object] = [[], {}, None, 123, True, False, ""]
            for field in ("schema_version", "id", "record_type"):
                for val in bad_values:
                    with self.subTest(field=field, val=val):
                        rec = _load_template(repo, "phase")
                        rec[field] = val
                        findings = sl.validate_record(rec, "phase", schemas, allow_template=False)
                        self.assertTrue(
                            any(f["severity"] == "ERROR" for f in findings),
                            f"Expected ERROR finding for {field}={val!r}, got {findings}",
                        )

    def test_21_malformed_nested_task_records_do_not_crash(self) -> None:
        sl = _load_schema_loading()
        with tempfile.TemporaryDirectory() as td:
            repo = _make_schema_repo(Path(td))
            schemas = sl.load_schemas(repo)
            bad_tasks: list[object] = [
                [{"task_id": [], "title": "x", "status": "planned"}],
                [{"task_id": {}, "title": "x", "status": "planned"}],
                [{"task_id": None, "title": "x", "status": "planned"}],
                [{"task_id": 123, "title": "x", "status": "planned"}],
                [{"task_id": True, "title": "x", "status": "planned"}],
                [{"task_id": "", "title": "x", "status": "planned"}],
                [{"title": "missing task_id", "status": "planned"}],
                ["not-a-dict"],
            ]
            for tasks in bad_tasks:
                with self.subTest(tasks=tasks):
                    rec = _load_template(repo, "phase")
                    rec["id"] = "P08"
                    rec["tasks"] = tasks
                    findings = sl.validate_record(rec, "phase", schemas, allow_template=False)
                    self.assertTrue(
                        any(f["severity"] == "ERROR" for f in findings),
                        f"Expected ERROR finding for tasks={tasks!r}, got {findings}",
                    )

    def test_22_sub_microsecond_chronological_ordering_exact(self) -> None:
        sl = _load_schema_loading()
        # Exact reproduced bug: 7th fractional digit truncated by datetime.fromisoformat
        self.assertFalse(
            sl.check_chronological_order(
                "2027-01-01T00:00:00.1234569Z",
                "2027-01-01T00:00:00.1234561Z",
            )
        )
        self.assertTrue(
            sl.check_chronological_order(
                "2027-01-01T00:00:00.1234561Z",
                "2027-01-01T00:00:00.1234569Z",
            )
        )
        # 9 fractional digits (nanoseconds)
        self.assertFalse(
            sl.check_chronological_order(
                "2027-01-01T00:00:00.000000002Z",
                "2027-01-01T00:00:00.000000001Z",
            )
        )
        # Longer than float64 precision (18 fractional digits)
        self.assertFalse(
            sl.check_chronological_order(
                "2027-01-01T00:00:00.123456789012345679Z",
                "2027-01-01T00:00:00.123456789012345678Z",
            )
        )
        # Equal values with differing trailing zeroes
        self.assertTrue(
            sl.check_chronological_order(
                "2027-01-01T00:00:00.5Z",
                "2027-01-01T00:00:00.500000000Z",
            )
        )
        self.assertTrue(
            sl.check_chronological_order(
                "2027-01-01T00:00:00.0000000Z",
                "2027-01-01T00:00:00Z",
            )
        )
        # Different timezone offsets representing equal or reversed sub-microsecond instants
        self.assertTrue(
            sl.check_chronological_order(
                "2027-01-01T12:30:00.1234567Z",
                "2027-01-01T18:00:00.123456700+05:30",
            )
        )
        self.assertFalse(
            sl.check_chronological_order(
                "2027-01-01T12:30:00.12345671Z",
                "2027-01-01T18:00:00.12345670+05:30",
            )
        )
        # Second, minute, hour, and date/year boundaries
        self.assertTrue(
            sl.check_chronological_order(
                "2026-12-31T23:59:59.999999999Z",
                "2027-01-01T00:00:00.000000000Z",
            )
        )
        self.assertFalse(
            sl.check_chronological_order(
                "2027-01-01T00:00:00.000000000Z",
                "2026-12-31T23:59:59.999999999Z",
            )
        )

    def test_23_external_dynamic_ref_rejected_without_network(self) -> None:
        sl = _load_schema_loading()
        with tempfile.TemporaryDirectory() as td:
            repo = _make_schema_repo(Path(td))
            target = repo / ".brain" / "schemas" / "model.schema.json"
            s = json.loads(target.read_text(encoding="utf-8"))
            s["properties"]["id"] = {"$dynamicRef": "https://example.invalid/dyn.schema.json"}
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

    def test_24_invalid_local_dynamic_ref_and_malformed_schema_rejected(self) -> None:
        sl = _load_schema_loading()
        with tempfile.TemporaryDirectory() as td:
            repo = _make_schema_repo(Path(td))
            target = repo / ".brain" / "schemas" / "model.schema.json"
            s = json.loads(target.read_text(encoding="utf-8"))
            s["properties"]["id"] = {"$dynamicRef": "#/$defs/missing_dyn"}
            target.write_text(json.dumps(s), encoding="utf-8")
            with self.assertRaises(sl.SchemaValidationError):
                sl.load_schemas(repo)

            # Non-object schema root rejected cleanly
            target.write_text("[]", encoding="utf-8")
            with self.assertRaises(sl.SchemaValidationError):
                sl.load_schemas(repo)

    def test_25_leap_second_chronological_ordering_exact(self) -> None:
        sl = _load_schema_loading()
        # Both independently reproduced failures:
        self.assertTrue(
            sl.check_chronological_order(
                "2016-12-31T23:59:60.9Z",
                "2017-01-01T00:00:00Z",
            )
        )
        self.assertFalse(
            sl.check_chronological_order(
                "2017-01-01T00:00:00Z",
                "2016-12-31T23:59:60Z",
            )
        )
        # Strict chain: ordinary second < leap second < fractional leap < following midnight
        chain = [
            "2016-12-31T23:59:59.999999999Z",
            "2016-12-31T23:59:60Z",
            "2016-12-31T23:59:60.000000001Z",
            "2016-12-31T23:59:60.9Z",
            "2016-12-31T23:59:60.999999999Z",
            "2017-01-01T00:00:00Z",
            "2017-01-01T00:00:00.000000001Z",
        ]
        for i in range(len(chain)):
            self.assertTrue(sl.check_chronological_order(chain[i], chain[i]), chain[i])
            for j in range(i + 1, len(chain)):
                with self.subTest(earlier=chain[i], later=chain[j]):
                    self.assertTrue(sl.check_chronological_order(chain[i], chain[j]))
                    self.assertFalse(sl.check_chronological_order(chain[j], chain[i]))

        # Equivalent timezone offsets and trailing zeroes on leap seconds
        self.assertTrue(
            sl.check_chronological_order(
                "2016-12-31T23:59:60.5Z",
                "2017-01-01T05:29:60.5000000+05:30",
            )
        )
        self.assertTrue(
            sl.check_chronological_order(
                "2017-01-01T05:29:60.5000000+05:30",
                "2016-12-31T23:59:60.5Z",
            )
        )
        self.assertFalse(
            sl.check_chronological_order(
                "2017-01-01T05:29:60.5000001+05:30",
                "2016-12-31T23:59:60.5000000Z",
            )
        )


class TestSharedValidationKernelC3R1(unittest.TestCase):
    """TASK-002C-3-R1: Reusable compiled-validator kernel & offline checks."""

    def test_26_compile_schema_validators_and_kernel_parity(self) -> None:
        sl = _load_schema_loading()
        with tempfile.TemporaryDirectory() as td:
            repo = _make_schema_repo(Path(td))
            schemas = sl.load_schemas(repo)
            validators = sl.compile_schema_validators(schemas)
            self.assertEqual(set(validators.keys()), set(sl.SCHEMA_NAMES))

            # Operational template record must yield identical findings via both paths.
            rec = _load_template(repo, "evidence")
            f_pub = sl.validate_record(rec, "evidence", schemas, allow_template=False)
            f_kern = sl.validate_record_with_validator(
                rec, "evidence", schemas["evidence"], validators["evidence"], allow_template=False
            )
            self.assertEqual(f_pub, f_kern)
            codes = {f["code"] for f in f_kern if f["severity"] == "ERROR"}
            self.assertIn("TEMPLATE_EXAMPLE_ID_LEAK", codes)
            self.assertIn("PLACEHOLDER_LEAK", codes)

            # Template mode still permits placeholder/example template records.
            f_tpl = sl.validate_record_with_validator(
                rec, "evidence", schemas["evidence"], validators["evidence"], allow_template=True
            )
            self.assertEqual([f for f in f_tpl if f["severity"] == "ERROR"], [])

    def test_27_validate_supplied_schemas_rejects_external_ref_offline(self) -> None:
        sl = _load_schema_loading()
        with tempfile.TemporaryDirectory() as td:
            repo = _make_schema_repo(Path(td))
            schemas = sl.load_schemas(repo)
            bad = json.loads(json.dumps(schemas))
            bad["model"]["properties"]["id"] = {"$ref": "https://example.invalid/ext.json"}
            with (
                mock.patch("urllib.request.urlopen", side_effect=AssertionError("Network forbidden")),
                mock.patch.object(socket, "create_connection", side_effect=AssertionError("Socket forbidden")),
                mock.patch.object(socket.socket, "connect", side_effect=AssertionError("Socket forbidden")),
            ):
                with self.assertRaises(sl.SchemaValidationError):
                    sl.compile_schema_validators(bad)


class TestSchemaIntegrityAndKeysC3R2(unittest.TestCase):
    """TASK-002C-3-R2: AUDIT-05 strict equality & AUDIT-06 defensive key checks."""

    def test_28_json_strict_equal_distinguishes_bool_int_and_key_order(self) -> None:
        sl = _load_schema_loading()
        self.assertTrue(sl.json_strict_equal({"a": 1, "b": [True, None, "x"]}, {"b": [True, None, "x"], "a": 1}))
        self.assertFalse(sl.json_strict_equal({"a": True}, {"a": 1}))
        self.assertFalse(sl.json_strict_equal({"a": False}, {"a": 0}))
        self.assertFalse(sl.json_strict_equal({"a": 1}, {"a": 1.0}))
        self.assertFalse(sl.json_strict_equal({"a": [1, 2]}, {"a": [2, 1]}))
        self.assertFalse(sl.json_strict_equal({"a": float("nan")}, {"a": float("nan")}))
        self.assertFalse(sl.json_strict_equal({1: "x"}, {1: "x"}))  # type: ignore[dict-item]
        self.assertFalse(sl.json_strict_equal({"a": 1}, {"a": 1, "b": 2}))

    def test_29_compile_schema_validators_rejects_malformed_keys_deterministically(self) -> None:
        sl = _load_schema_loading()
        with tempfile.TemporaryDirectory() as td:
            repo = _make_schema_repo(Path(td))
            base = sl.load_schemas(repo)
            bad_keys = [123, True, False, None, "", "   ", ("ev",)]
            for bad_key in bad_keys:
                with self.subTest(bad_key_type=type(bad_key).__name__, is_blank=(bad_key == "" or bad_key == "   ")):
                    mapping = dict(base)
                    mapping[bad_key] = {}  # type: ignore[index]
                    snapshot = dict(mapping)
                    with self.assertRaises(sl.SchemaValidationError) as ctx:
                        sl.compile_schema_validators(mapping)
                    self.assertEqual(ctx.exception.code, "INVALID_SCHEMA_KEY")
                    self.assertEqual(ctx.exception.path, ".brain/schemas")
                    self.assertEqual(set(mapping.keys()), set(snapshot.keys()))


class TestNumericOverflowParityD06(unittest.TestCase):
    """TASK-002D-1 (conditional): Controller parity RED tests for D-06 overflow."""

    def test_30_load_json_strict_rejects_overflow_tokens(self) -> None:
        sl = _load_schema_loading()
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
                        sl.load_json_strict(fp)

    def test_31_load_json_strict_accepts_finite_boundaries_and_big_int(self) -> None:
        sl = _load_schema_loading()
        raw = (
            '{"z": 0, "nz": -0, "maxf": 1.7976931348623157e308, '
            '"big_int": 99999999999999999999999999999999999999999, "str": "1e999"}'
        )
        with tempfile.TemporaryDirectory() as td:
            fp = Path(td) / "finite.json"
            fp.write_text(raw, encoding="utf-8")
            parsed = sl.load_json_strict(fp)
            self.assertEqual(parsed["maxf"], 1.7976931348623157e308)
            self.assertEqual(parsed["big_int"], 99999999999999999999999999999999999999999)
            self.assertEqual(parsed["str"], "1e999")


if __name__ == "__main__":
    unittest.main()
