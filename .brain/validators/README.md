# MARCUS-1 Static Governance Validator (`.brain/validators/`)

**Phase / Task:** `P06 / TASK-007` (rev. `TASK-007-R1`, `TASK-007-R2`, `TASK-007-R4`/`R5` fixtures; `P08 / TASK-002D-2` maintenance)<br>
**Validator:** [validate_governance.py](validate_governance.py) (`v1.0.1`)<br>
**Regression Tests:** [test_validate_governance.py](test_validate_governance.py) (`156` isolated `unittest` tests)<br>
**Scope:** Strictly **read-only static validation** — never repairs, modifies, or deletes repository files. Distinct from the future **`P08` `brain.py`** runtime orchestration controller.

---

## 1. What Static Validation Means & Why It Matters

**Static validation** inspects repository artifacts *at rest* (documents, JSON schemas, templates, phase records, Git metadata) without executing training, downloading datasets, or mutating any files.

Why it matters for MARCUS-1:
- Catches broken schema fields, duplicate JSON keys, dangling dependencies, circular graphs, false completion claims, reversed timestamps, and accidentally tracked secrets/weights **before** they waste hours of RTX 4050 compute or corrupt research integrity.
- Guarantees that `ROADMAP.md` (human-readable) and `.brain/phases/P00.json`–`P59.json` (machine-readable) stay mathematically consistent.
- Produces deterministic, auditable exit codes (`0` pass, `1` fail, `2` environment/execution error) and structured JSON for reviewers and future CI (`P09`).

---

## 2. How the Validator Works

### 2.1 JSON Schema Draft 2020-12 Validation
Each record type has a JSON Schema contract in `.brain/schemas/*.schema.json`:
1. `load_json_strict()` parses UTF-8 JSON using Python's `object_pairs_hook` to reject **duplicate keys**, `parse_constant` to reject non-standard constants (`NaN`, `Infinity`, `-Infinity`), and `parse_float` with `math.isfinite()` to reject numeric overflow tokens such as `1e999` / `-1e999` / `1e309` (valid finite floats, large arbitrary-precision integers, and quoted strings like `"NaN"` or `"1e999"` remain accepted; finite underflow such as `1e-400 -> 0.0` is unchanged). All four call sites (schemas, templates, phases, operational records) convert parser `ValueError` into structured `MALFORMED_JSON` findings.
2. `Draft202012Validator.check_schema()` confirms each schema itself is valid Draft 2020-12.
3. Each phase record (`P00`–`P59`), template, and any populated operational record (`experiments/`, `datasets/`, `evidence/`, `reviews/`, `decisions/`) is validated against its schema and checked for supported `schema_version`.
4. **Template handling:** `phase`, `experiment`, `dataset`, `model`, and `decision` validate directly; `evidence`, `review`, and `checkpoint` use documented in-memory substitutions (`<REPLACE_RFC3339_TIMESTAMP>`, `<REPLACE_GIT_COMMIT_SHA>`) without ever modifying template files or treating templates as operational evidence.
5. **Calendar & ordering checks:** Because global `jsonschema 4.26.0` lacks the optional `'date-time'` format-checker plugin, the validator runs its own strict RFC 3339 regex **plus** `datetime.fromisoformat()` calendar verification (rejecting `2027-02-30`, non-leap `2027-02-29`, missing timezones) and verifies chronological order (`completed_at >= started_at`, `verified_at >= timestamp`).

### 2.2 Graph Representation of Phases
The 60 phases form a **directed acyclic graph (DAG)**:
- **Vertices ($V$):** Phase IDs `P00` through `P59` (`|V| = 60`).
- **Directed edges ($E$):** An edge `u -> v` means phase `u` must finish before phase `v` starts (`u` is in `v.dependencies`).
- Stored as **adjacency lists** (`mand_adj: dict[str, list[str]]` for forward edges, `mand_preds: dict[str, list[str]]` for reverse edges) and a combined graph (`comb_adj`) adding `optional_dependencies`.

### 2.3 Kahn's Topological Sorting & Cycle Detection
`kahns_topological_sort()` orders vertices so every prerequisite appears before its dependents:
1. Compute `indeg[v]` (number of incoming prerequisite edges) for every node `v`.
2. Push all nodes with `indeg[v] == 0` into a FIFO queue (sorted for determinism).
3. Repeatedly pop `u`, append `u` to `order`, and decrement `indeg[v]` for each outgoing neighbor `v`. If `indeg[v]` hits `0`, push `v`.
4. **Cycle detection:** If `len(order) < |V|`, every node still stuck with `indeg > 0` could never be freed — the graph **contains a cycle**, and those remaining nodes are reported in `CIRCULAR_DEPENDENCY`.

Once topological order is confirmed acyclic, `longest_chain()` runs dynamic programming along `order`:
- `dist[v] = 1 + max(dist[p] for p in predecessors[v])` (or `1` if `v` has no predecessors).
- Backtracking via `parent[v]` recovers the exact critical path (`P00 -> ... -> P42`, `P00 -> ... -> P56`, and overall longest chain).

### 2.4 Time and Space Complexity
Let `V = |phases|`, `E = |mandatory_edges| + |optional_edges|`:
- **Kahn's algorithm:** `O(V + E)` time (with deterministic sorting of small neighbor lists: `O(V log V + E log E)` in this implementation), `O(V + E)` space.
- **Longest chain DP:** `O(V + E)` time, `O(V)` space.
- **Mandatory ancestor check (`P42`, `P56`):** DFS `O(V + E)` time, `O(V)` space.
- **JSON parsing & schema validation:** Linear in total record byte size plus validator rule evaluation; full live repo run takes ~1–2 seconds.

### 2.5 Completion Integrity & Evidence Association (`TASK-007-R1`)
When a phase enters `status == "completed"`, static validation strictly enforces:
1. **Verified status only:** Every cited `EV-*` record in `evidence_ids` must have `verification_status == "verified"` — `draft`, `recorded`, `disputed`, and `invalidated` are all rejected as completion proof (`UNVERIFIED_COMPLETION_EVIDENCE`). Incomplete phases (`active`, `in_review`, `planned`, `blocked`, `historically_reported_completed`) may still reference `recorded`/`draft` research records without failing completion checks.
2. **Phase association:** Every cited `EV-*` record must link to the claiming phase either directly (`phase_id` in `associated_refs`, including shared multi-phase refs like `["P07", "P12"]`), via an existing `.brain/experiments/EXP-*.json` whose `phase_id` matches, or via a unique `TASK-*` ID belonging exclusively to that phase (`UNRELATED_EVIDENCE_REF`). Ambiguous task IDs shared across multiple phases do **not** satisfy implicit linkage.
3. **Review supporting evidence:** Every review's `supporting_evidence_ids` must exist in `.brain/evidence/` (`MISSING_REVIEW_EVIDENCE_REF`; templates never count). A single global check verifies that **passing** reviews cite `verified` evidence (`UNVERIFIED_REVIEW_EVIDENCE_REF` at `.brain/reviews/<id>.json`), while non-passing interim or historical reviews may retain `recorded` evidence. Completed phases separately reject non-passing reviews (`NON_PASSING_REVIEW_REF`) and require supporting evidence to associate with the claiming phase (`UNRELATED_REVIEW_EVIDENCE_REF`). *(In `v1.0.1` / `TASK-002D-2`, the redundant inverted local verification check was removed so non-passing reviews on completed phases no longer trigger spurious `UNVERIFIED_REVIEW_EVIDENCE_REF` findings.)*
4. **Duplicate operational identifiers & ambiguity (`v1.0.1` / `TASK-002D-2`, Option C):** Duplicate `(record_type, id)` entries across separate operational files are no longer silently overwritten. Instead, each colliding group emits one `DUPLICATE_RECORD_ID` error (listing all conflicting file paths in sorted order), is removed from single-entry resolution in `operational_records`, and is recorded in `ambiguous_operational_keys` so downstream references report `AMBIGUOUS_REFERENCE` rather than `MISSING_*_REF` or choosing an arbitrary first/last record. Repeated phase-local `TASK-*` IDs across separate phases remain valid, and `DUPLICATE_PHASE_ID` continues to handle phase IDs.
5. **Defensive malformed identifier handling (`v1.0.1` / `TASK-002D-2`):** Dependency collections (`dependencies`, `optional_dependencies`), `mandatory_ancestors()`, roadmap comparison, and phase task-ID duplicate checks validate collection-root and element types before `set()`, sorting, or iteration — preventing uncontrolled `TypeError` on malformed inputs such as `[[]]` or `null` while preserving `PHASE_SCHEMA_ERROR` diagnostics.
6. **Review revision integrity (`TASK-007-R2`):** When Git-backed validation is enabled and available, every operational review record's `reviewed_revision.git_commit` (never `.brain/templates/review.template.json`) must uniquely resolve to a real Git **commit** object (`MISSING_REVIEW_GIT_COMMIT`). All-zero placeholder hashes, nonexistent SHAs, ambiguous abbreviated hashes, and non-commit objects (`blob`, `tree`, `tag`) are rejected. Legitimate historical commits (not necessarily `HEAD`) remain valid. Passing `--skip-git` skips both task and review commit checks and explicitly reports that omission in a `GIT_UNAVAILABLE` warning.

*(Static checks verify declared references and statuses on disk; historical evidence/review records `EV-001`–`EV-005` and `REV-001`–`REV-002` preserve their original `v1.0.0` provenance. Cryptographic proof of reviewer identity, approval artifact authenticity, and live hardware/budget gates remain future `P08` `brain.py` duties.)*

---

## 3. Connection to DSA in C

If you know C and DSA in C, every core concept here maps directly:

| Validator Concept (Python) | C / DSA Equivalent | Where the Analogy Breaks Down |
| :--- | :--- | :--- |
| `dict[str, list[str]]` adjacency list | Array of linked lists (`Node* adj[N]`) indexed by vertex ID | Python hashes string keys (`"P06"`) dynamically instead of fixed integer array indexing |
| `collections.deque` in Kahn's algorithm | Circular queue (`int q[N], head, tail`) | Python `deque` resizes automatically and holds arbitrary heap objects |
| `indeg[v]` array | `int indegree[N] = {0};` | Identical algorithm and invariant |
| `load_json_strict()` duplicate-key hook | Parsing JSON into a `struct` while rejecting repeated field assignments | C compilers reject duplicate struct field names at compile time; JSON is parsed at runtime |
| `@dataclass Finding` | `typedef struct { char severity[8]; ... } Finding;` | Python dataclasses are heap-allocated objects with dynamic string fields |
| `Draft202012Validator` | Writing a hand-rolled `validate_record(const Record* r)` function | JSON Schema is *declarative* data describing rules rather than imperative C `if` statements |

---

## 4. Python Implementation Concepts Used

- `from __future__ import annotations` — enables modern type syntax (`dict[str, list[str]]`, `X | None`) cleanly on Python 3.10+.
- `@dataclass` + `asdict()` — compact structured records that serialize directly to JSON.
- `pathlib.Path` — cross-platform Windows/POSIX path handling (`/` operator, `.resolve()`, `.glob()`).
- `object_pairs_hook` in `json.loads()` — custom callback receiving raw `(key, value)` pairs before dict deduplication.
- `subprocess.run(..., capture_output=True, text=True)` — safe read-only Git queries without invoking a shell.
- `argparse` — standard CLI parser (`--help`, `--json`, `--verbose`, `--repo-root`, `--skip-git`).
- `tempfile.TemporaryDirectory()` (in tests) — copies governance files **and** existing operational `*.json` records into isolated temp storage so tests never mutate live repo files; synthetic test records use reserved non-colliding IDs (`EV-9001`, `EV-9002`, `REV-9001`, `EXP-9001`), and Git-backed fixtures deterministically remap inherited source-repo commit SHAs onto real commits created inside the temporary repository (preserving distinctness across unique historical SHAs and avoiding hardcoded review counts).

---

## 5. Running the Validator & Regression Tests

### Environment Requirement
- **Required external package:** `jsonschema` (Draft 2020-12 support).
- **Current verified project environment:** `.\.venv\Scripts\python.exe` (`Python 3.12.16`, `jsonschema 4.26.0`, `referencing 0.37.0`, RFC 3339 `'date-time'` format plugin enabled). Global `Python 3.10.11` (`jsonschema 4.26.0`, without the `'date-time'` plugin) also remains supported through the built-in strict RFC 3339 calendar check.
- Compatibility: written to run on both **Python 3.10** and **Python 3.12** (standard library + `jsonschema`).

### Commands (Windows PowerShell 5.1)

```powershell
# Human-readable summary
.\.venv\Scripts\python.exe -B .brain/validators/validate_governance.py

# Detailed stats (DAG edges, critical paths, tiers, commits)
.\.venv\Scripts\python.exe -B .brain/validators/validate_governance.py --verbose

# Machine-readable JSON output
.\.venv\Scripts\python.exe -B .brain/validators/validate_governance.py --json

# CLI help
.\.venv\Scripts\python.exe -B .brain/validators/validate_governance.py --help

# Run full isolated regression suite (156 tests)
.\.venv\Scripts\python.exe -B -m unittest discover -s .brain/validators -p "test_*.py" -v
```

### Exit Codes
- `0` — Validation passed (`0` errors; warnings allowed if any, e.g., `--skip-git`).
- `1` — Governance validation failed (one or more `ERROR` findings).
- `2` — Execution or dependency error (missing `jsonschema`, invalid `--repo-root`, bad CLI flag).

---

## 6. Common Failures & Recovery

| Error Code | Meaning | Recovery |
| :--- | :--- | :--- |
| `DUPLICATE_JSON_KEY` | Same key appears twice in one JSON object | Keep one canonical key and re-run |
| `MALFORMED_JSON` | Invalid syntax, UTF-8, `NaN`/`Infinity`/`-Infinity`, or overflowing float (`1e999`) | Replace with valid finite JSON values and re-run |
| `DUPLICATE_RECORD_ID` / `AMBIGUOUS_REFERENCE` | Multiple operational files share one `(record_type, id)` | Assign unique canonical IDs matching filenames; neither duplicate satisfies mandatory references |
| `CIRCULAR_DEPENDENCY` | Cycle in mandatory `dependencies` | Break the edge so phase order forms a DAG |
| `OPTIONAL_BLOCKS_CORE_GATE` | `P42` or `P56` transitively requires an `OPT`/`FUT` phase | Move the link to `optional_dependencies` |
| `RELEASE_TIER_MISMATCH` / `FEATURE_MAPPING_MISMATCH` | `ROADMAP.md` disagrees with `.brain/phases/P*.json` | Reconcile explicitly (never silently auto-edit) |
| `MISSING_EVIDENCE_REF` / `MISSING_REVIEW_EVIDENCE_REF` | Phase or review cites missing `EV-*` (templates never count) | Create `.brain/evidence/EV-*.json` |
| `UNVERIFIED_COMPLETION_EVIDENCE` / `UNVERIFIED_REVIEW_EVIDENCE_REF` | Completed phase or passing review cites `draft`/`recorded`/`disputed`/`invalidated` evidence | Complete independent verification (`verification_status: "verified"`) |
| `UNRELATED_EVIDENCE_REF` / `UNRELATED_REVIEW_EVIDENCE_REF` | Completed phase or its review cites evidence not associated with that phase | Add the claiming phase (or valid linked `EXP-*`/unique `TASK-*`) to `associated_refs`, or cite phase-specific evidence |
| `MISSING_REVIEW_GIT_COMMIT` | Operational review cites nonexistent, all-zero, ambiguous, or non-commit `reviewed_revision.git_commit` | Replace with a real existing commit SHA in this repository |
| `INVALID_TIMESTAMP` / `REVERSED_TIMESTAMPS` | Bad calendar date or `completed_at < started_at` | Fix to real UTC/offset RFC 3339 timestamp |
| `PLACEHOLDER_LEAK` | Leftover `REPLACE:` or `<REPLACE_...>` in a real record | Replace with real data before committing |
| `TRACKED_SENSITIVE_OR_BINARY_ARTIFACT` / `SECRET_PATTERN_DETECTED` | Weight/credential file or secret pattern tracked in Git | Stop, do not push; if secret leaked, **revoke/rotate immediately** |

---

## 7. Static Validator (`P06 / TASK-007`) vs Future `brain.py` (`P08`)

| Aspect | Static Validator (`validate_governance.py`) | Future `brain.py` (`P08`) |
| :--- | :--- | :--- |
| Mode | Strictly **read-only** static audit | Runtime orchestration & gate controller |
| Mutates state? | **No** (never writes/repairs/deletes) | Creates/advances run records & logs when authorized |
| Checks schemas & DAG? | Yes | Yes (reuses static checks) |
| Live GPU / disk / budget enforcement? | No (`Policy #1`–`#4`, `#7`–`#9` runtime gates) | Yes (checks live `C: >= 8 GiB`, cumulative GPU mins, write bytes) |
| Approval artifact authenticity? | Reference presence check only | Verifies signed/recorded owner approval artifacts |
| Launches training/experiments? | **Never** | Coordinates authorized steps only |
