# MARCUS-1 — `brain.py` Research Controller Specification (`SPEC-001`)

**Specification ID:** `SPEC-001`<br>
**Phase / Task:** `P08` (`Brain Controller & Record Validator (brain.py)`) / `TASK-001` *(rev. `TASK-001-R4` — Formal Freeze)*<br>
**Version:** `1.0.0` *(specification version — distinct from future unimplemented `brain.py` software version `0.1.0`)*<br>
**Status:** `FROZEN — OWNER APPROVED`<br>
**Approval Date:** `2027-01-01`<br>
**Owner Approval:** Aditya Kumar Sharma — `"Approve SPEC-001 v1.0.0 freeze"`<br>
**Independent Reviewer:** ChatGPT Codex *(reviewed draft `v0.1.3`, SHA-256 `916b8fbcd43cfefe7042ae1dab8cb882cfe584f1ad67b5648a9d7db7d3d71597`; no formal `REV-*` / `EV-*` record assigned yet)*<br>
**Date Drafted:** `2027-01-01` *(frozen `2027-01-01`, `TASK-001-R4`)*<br>
**Branch Baseline:** `research/brain-controller` @ `b6261cb` *(identical to `main` / `origin/main`)*<br>
**Owner Architecture Approval:** `"Approve P08 architecture and TASK-001"` (Aditya Kumar Sharma, `2027-01-01`)

> **Freeze & Execution Boundary Notice (`v1.0.0`):** This approval applies **exclusively** to freezing `SPEC-001` (`v1.0.0`). **No `brain.py`, `.brain/controller/` module, or controller test suite exists yet** (`brain.py` `v1.0.0` is **not** implemented or released). Freezing this specification does **not** authorize `TASK-002`, Python implementation, dependency installation (including `jsonschema` in `.venv`), phase-state mutations, training (`Policy #7`), public releases (`Policy #8`), or financial expenditure (`Policy #9`). Subsequent changes to this frozen specification require an explicit versioned revision and appropriate independent review.
>
> **Approval Attribution:**
> - **Existing ratified policies (`[APPROVED RULE]`):** `Policy #1`–`Policy #9` in `CONSTITUTION.md` (`v1.0.0`, ratified `2027-01-01`).
> - **Owner-approved specification (`[APPROVED REQUIREMENT]`):** `SPEC-001` `v1.0.0` implementation contract for read-only `P08` `brain.py` (approved `2027-01-01`, independent draft review by ChatGPT Codex at `v0.1.3`).
> - **Not promoted by this freeze:** `[PROPOSED]` future extensions (e.g., `transition`, `io_safe.py`, `experiment.schema.json` `v1.1.0` fields, `checkpoint.schema.json` multi-role change, dedicated approval-artifact schema), `[UNRESOLVED]` decisions, and `[FUTURE]` unimplemented functionality remain **unapproved/unimplemented** as labeled.
>
> **Revision History:**
> - **`v1.0.0` (`TASK-001-R4`, `2027-01-01`):** Owner-approved specification freeze (`"Approve SPEC-001 v1.0.0 freeze"`, Aditya Kumar Sharma); reviewed draft `v0.1.3` (SHA-256 `916b8fbcd43cfefe7042ae1dab8cb882cfe584f1ad67b5648a9d7db7d3d71597`, independent reviewer: ChatGPT Codex). Separated specification version (`1.0.0`) from future controller software version (`0.1.0`). Subsequent changes require an explicit versioned revision and appropriate review.
> - **`v0.1.3` (`TASK-001-R3`, `2027-01-01`):** Invalid experiment accounting — added `invalid` experiment status to Sec. 19 lifecycle accounting (retaining consumption, attempts, failure reports, and invalidation reasons; excluding invalid metrics from scientific comparisons; never restoring budgets), explicitly separated retries (attempt relationship) from schema statuses, and extended the acceptance-test matrix.
> - **`v0.1.2` (`TASK-001-R2`, `2027-01-01`):** Budget and hash verification corrections — distinguished declared/reserved/measured GPU budgets from wall-clock and CPU durations (documenting the missing measured GPU-duration field in `experiment.schema.json`), removed ambiguous CLI flag combinations via a deterministic flag matrix (and forbade `--commit` overriding recorded provenance), and specified strict `ARTIFACT_EOL_DIFF` failure/separate-reporting semantics with chunk-boundary-safe streaming CRLF handling.
> - **`v0.1.1` (`TASK-001-R1`, `2027-01-01`):** Integrity and runtime corrections — historical dependency semantics, partial validation (`PASS`/`FAIL`/`INCOMPLETE`), fail-closed approval verification, `Policy #5` checkpoint retention edge cases and schema limitation, `doctor` exit codes, Python `3.12` target runtime clarity, bounded-memory streaming SHA-256 verification, and `Policy #1` integer-byte `C:` volume protection.
> - **`v0.1.0` (`TASK-001`, `2027-01-01`):** Initial specification draft (28 sections, 5 Mermaid diagrams, read-only CLI contracts, 8-schema and 9-policy coverage).

> **Scope & Authority Notice:** This document specifies the interface contract for the future **`P08` `brain.py`** read-only research controller. **No `brain.py`, `.brain/controller/` module, or controller test suite exists yet.** Creating this specification does **not** authorize `TASK-002` implementation, package installs (including `jsonschema` in `.venv`), state mutations, training (`Policy #7`), public releases (`Policy #8`), or financial expenditure (`Policy #9`). Epistemic labels follow `CONSTITUTION.md` and `AGENTS.md`: `[VERIFIED FACT]`, `[APPROVED REQUIREMENT]`, `[PROPOSED]`, `[FUTURE]`, `[UNRESOLVED]`.

---

## 01. Purpose and Scope

- **Purpose `[APPROVED REQUIREMENT]`:** Define an unambiguous, testable engineering contract for `.brain/brain.py` and its internal `.brain/controller/` package before writing any Python implementation code (`P08 / TASK-001`).
- **In Scope (`P08` initial release) `[APPROVED REQUIREMENT]` / `[PROPOSED]`:**
  - Read-only CLI commands (`status`, `phase <phase_id>`, `next`, `validate`, `doctor`, `history`).
  - Reuse of existing static governance validator (`v1.0.0`) logic without duplicating authoritative rules.
  - Validation across all **eight** Draft 2020-12 JSON schemas (including `.brain/models/` and `.brain/checkpoints/` metadata directories).
  - Cross-record referential integrity, SHA-256 artifact digest checks (disk bytes & canonical Git blobs), DAG readiness resolution, live `C:` disk reserve checks, `Policy #1`–`#9` gate checks, and approval-artifact verification design.
  - Structured human-readable and `--json` output, deterministic exit codes (`0`/`1`/`2`), and isolated `unittest` acceptance criteria.
- **Explicitly Out of Scope (`[FUTURE]` / Deferred):**
  - Persistent writes, state-mutating CLI commands (`transition`), multi-file transactions, and lockfiles/journaling (deferred pending separate owner approval).
  - Installing `jsonschema` into `.venv`, modifying `requirements.txt`, `pyproject.toml`, or `src/marcus/`.
  - Modifying existing schemas, templates, historical records, or `validate_governance.py`.
  - Launching training runs, downloading datasets, running Git commits/pushes, or executing `P09`+ phases.

---

## 02. Authoritative Requirements and References

| Source | Role | Relevant Scope |
| :--- | :--- | :--- |
| [P08.json](../../.brain/phases/P08.json) | Authoritative phase contract (`[APPROVED REQUIREMENT]`) | Objectives, `TASK-001`–`TASK-005`, acceptance criteria, escalation conditions, `F13` |
| [CONSTITUTION.md](../../.brain/CONSTITUTION.md) | Founding governance (`v1.0.0`, `[APPROVED RULE]` / `[APPROVED REQUIREMENT]`) | `Policy #1`–`#9`, scientific integrity, random init, credentials, 10-part lesson spec |
| [PROJECT.md](../../.brain/PROJECT.md) | Charter & open decisions (`UD-001`–`UD-014`) | Objectives, model tiers, hardware baselines, `UD-010` |
| [ROADMAP.md](../../.brain/ROADMAP.md) | 60-phase dependency DAG & feature/RQ map | `P08` row, downstream dependents (`P09`, `P11`, `P18`, `P33`), `F13` |
| [ADR-001.json](../decisions/ADR-001.json) | Licensing decision (`owner_approved`) | `Apache-2.0` code/framework; weights deferred (`UD-001` partial) |
| [ADR-002.json](../decisions/ADR-002.json) | Architecture decision (`owner_approved`, `UD-011`) | `.brain/` separated from `src/marcus/`; `unittest`; no circular imports |
| [AGENTS.md](../../AGENTS.md) | Agent operating rules | PowerShell 5.1, `.venv`, authority boundaries, evidence & privacy rules |
| [START-HERE.md](../START-HERE.md) | Onboarding & state taxonomy | Persistent knowledge vs historical evidence vs live state vs future work |
| [validate_governance.py](../validators/validate_governance.py) | Existing static validator `v1.0.0` (`[VERIFIED FACT]`) | Reusable parsing, schema, RFC 3339, DAG, Git, and hygiene functions |
| [test_validate_governance.py](../validators/test_validate_governance.py) | Existing regression baseline (`114` tests) | Future-proof isolated fixture helpers (`_make_fixture`, `_allocate_synthetic_ids`) |
| [schemas/](../schemas/) | Eight Draft 2020-12 JSON schemas | Authoritative record contracts (`phase` `v1.1.0`; 7 others `v1.0.0`) |
| [templates/README.md](../templates/README.md) | Template rules & ID conventions | Template exclusion, substitution markers, example IDs |
| [P06-AUDIT.md](../reviews/P06-AUDIT.md), [P07-AUDIT.md](../reviews/P07-AUDIT.md) | Closed-phase audit precedents | Independent review attribution, canonical Git blob SHA-256 digests |

**Owner-Approved `P08` Architectural Decisions (`2027-01-01`, `[APPROVED REQUIREMENT]`):**
1. Option B — Thin modular controller (`.brain/brain.py` + `.brain/controller/`).
2. CLI framework: stdlib `argparse`; testing framework: stdlib `unittest`.
3. Target runtime: **project Python `3.12`**; `jsonschema` designated as a **future development dependency** (not installed yet).
4. Initial CLI operations are **strictly read-only**; state mutation deferred.
5. Preserve and reuse existing static governance validator (`validate_governance.py`).
6. Metadata directories designated: **`.brain/models/`** (`model` records) and **`.brain/checkpoints/`** (`checkpoint` metadata JSON; binary weights remain gitignored).

---

## 03. Existing Infrastructure and Limitations `[VERIFIED FACT]`

- **Repository baseline:** Branch `research/brain-controller` at `b6261cb` (clean working tree; `P06` and `P07` `completed`; `P00`–`P05` `historically_reported_completed` with `evidence_verified: false`; `P08`–`P59` `planned`).
- **Existing static validator (`v1.0.0`, `1,643` lines):** Covers structure, Draft 2020-12 schemas, templates, 60 phase records (`205` tasks), DAG integrity, `ROADMAP.md` traceability, completion integrity, Git commit verification, and tracked-file hygiene (`7/7 PASS`, `0` errors, `0` warnings).
- **Existing regression baseline:** `114` isolated `unittest` tests (`test_validate_governance.py`, `1,586` lines).
- **Known gaps & limitations in `v1.0.0`:**
  1. `OPERATIONAL_RECORD_DIRS` covers only 5 subdirectories (`experiments`, `datasets`, `evidence`, `reviews`, `decisions`); **`.brain/models/` and `.brain/checkpoints/` do not exist yet and are not scanned**.
  2. No SHA-256 byte-level verification against local files or canonical Git blobs.
  3. No live `C:` disk space check (`Policy #1`), runtime budget summation (`Policies #2–#4`), or checkpoint retention check (`Policy #5`).
  4. No approval-artifact authenticity verification (`owner_approval_ref` / `bounded_plan_ref` only checked for non-blank syntax inside JSON Schema).
  5. No example-ID guard (`P99`, `TASK-000`, `EXP-000`, `EV-000`, `REV-000`, `ADR-000`, `DS-EXAMPLE-01`, `MDL-EXAMPLE-001`, `CKPT-EXAMPLE-000`).
  6. **Project `.venv` (`Python 3.12.16`) lacks `jsonschema`**; `validate_governance.py` currently runs on global `Python 3.10.11` (`jsonschema 4.26.0`, no `'date-time'` format plugin).
  7. `validate_governance.py` hardcodes `EXPECTED_PHASE_IDS` (`P00`–`P59`, `60` files) and `future_phase_nums = set(range(7, 60))` (line `1074`; stale after `P07` closure, currently harmless).
  8. **Issue flagged for investigation (`[UNRESOLVED]`):** At [validate_governance.py:1255](../validators/validate_governance.py#L1255), inside `if status == "completed":` for referenced `review_ids`, the condition reads `if rv_verdict != "pass" and ev_status != "verified":` (`UNVERIFIED_REVIEW_EVIDENCE_REF`). Line `1241` already emits `NON_PASSING_REVIEW_REF` when `rv_verdict != "pass"`, and line `1094` globally checks `if rv.get("verdict") == "pass" and ev_status != "verified":` for every review record. This conditional appears inverted relative to intent; **do not silently patch it or assume it is exploitable** without isolated regression proof and dedicated review.

---

## 04. Architectural Overview `[PROPOSED]`

Option B keeps `.brain/brain.py` thin (CLI parsing, dispatch, formatting, exit codes) and places focused, side-effect-free logic inside `.brain/controller/`. Existing governance rules stay in `.brain/validators/validate_governance.py` (never duplicated, never mutated).

```mermaid
flowchart TD
    subgraph CLI["Entry Point (.brain/brain.py)"]
        ARGS["argparse Subparsers<br/>status | phase | next | validate | doctor | history"]
    end

    subgraph CTRL["Controller Package (.brain/controller/)"]
        PATHS["paths.py<br/>Root discovery, containment, template exclusion"]
        HASHES["hashes.py<br/>Raw file & canonical Git blob SHA-256"]
        POL["policies.py<br/>Policies #1-#9, live disk, approval verification"]
        READY["readiness.py<br/>DAG eligibility & historical ancestor flags"]
        FMT["output.py<br/>Human & deterministic JSON formatting"]
    end

    subgraph REUSE["Existing Read-Only Baseline (Unchanged)"]
        VAL["validate_governance.py v1.0.0<br/>Schemas, strict JSON, RFC 3339, Kahn's DAG, Git, hygiene"]
    end

    subgraph DATA["Repository Artifacts (Read-Only)"]
        REC[".brain/ schemas, phases, models,<br/>checkpoints, experiments, datasets,<br/>evidence, reviews, decisions"]
        GIT["Git Object Database<br/>& Working Tree / C: Disk"]
    end

    ARGS --> PATHS
    ARGS --> FMT
    ARGS --> READY
    ARGS --> POL
    ARGS --> HASHES
    READY --> VAL
    POL --> VAL
    HASHES --> VAL
    PATHS --> REC
    VAL --> REC
    HASHES --> GIT
    POL --> GIT

    classDef accent stroke:#FF5C35,stroke-width:2px
    class ARGS,POL,VAL accent
```

*Governance isolation (`ADR-002`):* Nothing inside `src/marcus/` imports `.brain/`, and nothing inside `.brain/` imports `src/marcus/` or `torch`.

---

## 05. Module Responsibilities and Dependency Direction `[PROPOSED]`

| Module Path *(Future)* | Responsibility | Allowed Imports | Prohibited |
| :--- | :--- | :--- | :--- |
| `.brain/brain.py` | CLI entry point, subcommands, top-level error boundary, exit codes `0`/`1`/`2` | stdlib, `controller.*`, `validate_governance` | Business rules, file writes, `src/marcus/` |
| `.brain/controller/__init__.py` | Package marker & `CONTROLLER_VERSION` (`"0.1.0"`) | none | Side effects on import |
| `.brain/controller/paths.py` | Repo-root discovery, containment check, record directory catalog (8 types including `models/`, `checkpoints/`), template exclusion | stdlib (`pathlib`) | Network, subprocess, writes |
| `.brain/controller/hashes.py` | Streaming raw-file SHA-256, canonical Git-blob SHA-256 (`git show <sha>:<path>`), LF/CRLF mismatch diagnostics | stdlib (`hashlib`, `subprocess`, `pathlib`), `paths` | Text-mode hashing of binaries, silent normalization |
| `.brain/controller/policies.py` | `Policy #1`–`#9` evaluation, `shutil.disk_usage()` check (injectable), budget aggregation, approval-artifact verification | stdlib, `paths`, `validate_governance` | Launching training, auto-approving, writes |
| `.brain/controller/readiness.py` | Phase eligibility (`next`), dependency satisfaction classification (`verified` vs `historical_unverified`), blocker reporting, deterministic sorting | stdlib, `validate_governance` | Re-implementing Kahn's algorithm, authorizing execution |
| `.brain/controller/output.py` | Stable human-readable tables/cards and deterministic JSON envelope serialization | stdlib (`json`, `dataclasses`) | Mutating data, printing secrets |

**Acyclic dependency order:** `paths` → `hashes` → `policies` / `readiness` → `output` → `brain.py`. Zero circular imports.

### Reused Functions & Classes from `validate_governance.py` (`[VERIFIED FACT]` exact names & signatures)

| Symbol | Location | Exact Signature | Reuse Role in `brain.py` |
| :--- | :--- | :--- | :--- |
| `Finding` | `L164` | `class Finding(severity: str, category: str, code: str, path: str, message: str)` | Shared finding structure |
| `DuplicateKeyError` | `L172` | `class DuplicateKeyError(ValueError)` | Strict JSON duplicate-key detection |
| `load_json_strict` | `L176` | `def load_json_strict(path: Path)` | All JSON record & schema loading |
| `parse_rfc3339_strict` | `L191` | `def parse_rfc3339_strict(value: str)` | Calendar & timezone validation |
| `walk_strings` | `L224` | `def walk_strings(obj: Any, path: str='$')` | Placeholder & example-ID scanning |
| `collect_date_time_values` | `L238` | `def collect_date_time_values(obj: Any, schema: dict[str, Any], root_schema: dict[str, Any], path: str='$')` | Format-plugin-independent timestamp discovery |
| `substitute_exact` | `L278` | `def substitute_exact(obj: Any, mapping: dict[str, str])` | Template verification only |
| `is_git_repo` | `L297` | `def is_git_repo(repo_root: Path)` | Safe Git detection |
| `verify_git_commit` | `L310` | `def verify_git_commit(repo_root: Path, sha: str)` | Commit-object verification |
| `git_ls_files` | `L348` | `def git_ls_files(repo_root: Path)` | Tracked-file hygiene inspection |
| `kahns_topological_sort` | `L360` | `def kahns_topological_sort(nodes: list[str], adj: dict[str, list[str]])` | Cycle detection & topological order |
| `longest_chain` | `L390` | `def longest_chain(topo_order: list[str], predecessors: dict[str, list[str]])` | Critical path reporting |
| `mandatory_ancestors` | `L419` | `def mandatory_ancestors(target: str, phases: dict[str, dict[str, Any]])` | Core-gate blocking check |
| `parse_roadmap` | `L432` | `def parse_roadmap(roadmap_text: str)` | `ROADMAP.md` traceability |
| `GovernanceValidator` | `L476` | `class GovernanceValidator(repo_root: Path, check_git: bool=True)` + `.run(elapsed_start: float \| None=None)` | Complete static check pass |

*(Note: `git_commit_exists` [`L343`] wraps `verify_git_commit` and returns `bool`; prefer `verify_git_commit` directly so exact failure reasons are preserved.)*

---

## 06. CLI Command Contracts `[PROPOSED]` *(Not Implemented)*

**Standard Global Flags:** `--help` / `-h`, `--repo-root <path>`, `--json`, `--verbose`, `--skip-git`. *(Flag conflict rule: contradictory combinations — see Sec. 06.4 flag matrix — are rejected immediately with `exit 2` and `CONFLICTING_CLI_OPTIONS`.)*

```mermaid
flowchart TD
    CMD["User / Reviewer / CI invokes<br/>brain.py &lt;subcommand&gt; [flags]"] --> PARSE["Parse argv via argparse"]
    PARSE -->|Bad syntax / conflicting flags| E2["exit 2 (CLI_USAGE_ERROR /<br/>CONFLICTING_CLI_OPTIONS)"]
    PARSE -->|OK| ROOT["Discover & validate repo_root<br/>(paths.py)"]
    ROOT -->|Invalid root| E2R["exit 2 (INVALID_REPO_ROOT)"]
    ROOT -->|OK| DEP{"Command requires<br/>jsonschema?"}
    DEP -->|Yes & missing| E2D["exit 2 (MISSING_DEPENDENCY)"]
    DEP -->|No (doctor) or present| DISP["Dispatch read-only handler<br/>status | phase | next | validate | doctor | history"]
    DISP --> CLASSIFY{"Outcome classification"}
    CLASSIFY -->|PASS| E0["exit 0"]
    CLASSIFY -->|FAIL or INCOMPLETE| E1["exit 1 (fail-closed)"]

    classDef accent stroke:#FF5C35,stroke-width:2px
    class DISP,CLASSIFY accent
```

### 6.1 `brain.py status`
- **Purpose:** Compact read-only repository, phase, storage, Git, and operational-record snapshot.
- **Syntax:** `brain.py status [--json] [--verbose] [--repo-root PATH] [--skip-git]`
- **Input validation:** Global flags only.
- **Human output:** Branch/`HEAD`/dirty state, phase counts by status, closed phases, active/in-review phases, live `C:` free GiB vs `8 GiB` reserve, record counts across all 8 types (note `models/` & `checkpoints/` may be absent → `0` records, not an error).
- **JSON contract:** `data: { git, phases: { total, status_counts, completed, active, in_review, historical_unverified }, records: { ...8 types... }, storage: { free_gib, total_gib, reserve_gib, reserve_ok } }`.
- **Exit codes:** `0` success (even if working tree dirty or disk low unless future `--strict` flag requested); `2` bad repo root / corrupt unreadable structure / missing dependency.
- **Failure conditions:** Corrupt phase JSON (`1`), missing `.brain/` (`2`), disk-usage OS error (warning, `free_gib: null`).
- **Example:** `.\.venv\Scripts\python.exe -B .brain/brain.py status --verbose` *(once `jsonschema` is approved in `.venv`, or global Python 3.10 today)*.
- **Acceptance tests:** Valid snapshot; dirty-tree reporting; missing optional `models/`/`checkpoints/` dirs report `0`; `<8 GiB` mocked reserve flagged clearly; zero file writes.

### 6.2 `brain.py phase <phase_id>`
- **Purpose:** Inspect one phase record, its dependency satisfaction, tasks, conditions, linked `EV-*`/`REV-*`, and blockers.
- **Syntax:** `brain.py phase <phase_id> [--json] [--verbose] [--repo-root PATH] [--skip-git]`
- **Input validation:** `phase_id` must match `^P[0-9]{2,3}$` (`exit 2` otherwise); unknown ID returns `exit 1` (`PHASE_NOT_FOUND`).
- **Human output:** Card showing ID, title, tier, status, objectives, mandatory/optional deps with each dep's status & `historical_unverified` flag, tasks + commit SHAs, completion conditions, linked `EV-*`/`REV-*`, review & owner gates, and `eligible_to_start`.
- **JSON contract:** `data: { phase: {...}, dependencies: { mandatory: [...], optional: [...] }, evidence: [...], reviews: [...], eligible_to_start: bool, blockers: [...] }`.
- **Exit codes:** `0` found; `1` unknown ID or invalid record; `2` malformed `phase_id` syntax / bad root / missing dependency.
- **Failure conditions:** Invalid pattern (`P8`), missing `P99`, corrupt JSON (`DUPLICATE_JSON_KEY` / `MALFORMED_JSON`).
- **Example:** `python -B .brain/brain.py phase P08 --json`
- **Acceptance tests:** Closed phase (`P07`), planned ready phase (`P08`), planned blocked phase (`P18`), historical phase (`P00`), unknown ID (`P99`), malformed ID (`abc`).

### 6.3 `brain.py next`
- **Purpose:** List phases eligible to start based on DAG dependencies — **advisory only, never authorizes execution**.
- **Syntax:** `brain.py next [--tier CORE|REL|OPT|FUT] [--include-deferred] [--json] [--verbose] [--repo-root PATH]`
- **Input validation:** `--tier` validated by `argparse` `choices`; `deferred` phases are **never** placed in `eligible`. When `--include-deferred` is passed, `deferred` phases are emitted in a **separate `deferred_advisory` category** (showing their deps and owner deferral note) so they are visible without appearing eligible to start.
- **Human output:** Deterministic sorted `eligible` list (`(tier_priority, phase_id)`) showing ID, title, tier, direct mandatory deps (`completed` vs `historically_reported_completed` — latter does **not** satisfy verified completion!), transitive `historical_unverified` ancestor warnings, optional deps, and required owner gates. Optional separate `Deferred (advisory — not eligible)` section when `--include-deferred` is set.
- **JSON contract:** `data: { eligible: [...], deferred_advisory: [...], blocked: [...], historical_warning: bool, advisory_only: true }`.
- **Exit codes:** `0` computed (including empty eligible list); `1` DAG cycle or missing dependency; `2` CLI/root/dep error.
- **Failure conditions:** Cycle in mandatory dependencies (`CIRCULAR_DEPENDENCY`), invalid `--tier` (`2`).
- **Example:** `.\.venv\Scripts\python.exe -B .brain/brain.py next --tier CORE --include-deferred`
- **Acceptance tests:** `P08` appears eligible (direct deps `P06` and `P07` are `completed`, with transitive `P00`–`P05` historical warning); `P18` blocked by `P08`; direct `historically_reported_completed` dep does not auto-satisfy verified completion; `OPT` never blocks `CORE`; `--include-deferred` places deferred phases in `deferred_advisory` only; cycle returns `1`.

### 6.4 `brain.py validate`
- **Purpose:** Full governance validation combining `validate_governance.py` (`v1.0.0`) with extended `P08` checks (8 schemas, bounded-memory SHA-256 digests, live `C:` disk reserve, `Policy #1`–`#9`, fail-closed approval verification, example-ID guards).
- **Syntax:** `brain.py validate [--check-hashes] [--hash-mode git|worktree|both] [--commit SHA] [--check-disk] [--strict-approvals] [--json] [--verbose] [--repo-root PATH] [--skip-git]`
- **Input validation & deterministic flag matrix:**
  - `--hash-mode` defaults to `git` **only** when `--check-hashes` is passed **without** `--skip-git`.
  - **Provenance lock rule:** A user-supplied `--commit` selects a revision **only** for artifacts without a recorded `git_commit` (or to verify consistency). **Never** allow `--commit` to silently override an evidence/manifest record's own `git_commit`; if both are present and disagree, fail with **`REVISION_MISMATCH`** (`ERROR`, `exit 1`).

  | Flag Combination | Valid? | Outcome / Exit Code | Acceptance Test |
  | :--- | :---: | :--- | :--- |
  | `validate` *(no hash flags)* | Yes | `PASS` (`0`) or `FAIL` (`1`) | Static + 8-schema baseline |
  | `validate --skip-git` | Yes | `INCOMPLETE` (`1`) — Git checks skipped | Partial validation test |
  | `validate --check-hashes` | Yes | Defaults to `--hash-mode git`; `PASS` (`0`), `FAIL` (`1`), or `INCOMPLETE` (`1`) | Default canonical hash test |
  | `validate --check-hashes --hash-mode git\|both\|worktree` | Yes | Executes declared mode (`both` reports canonical & worktree separately) | Mode-specific hash tests |
  | `validate --check-hashes --hash-mode git --commit <sha>` | Yes | Uses `<sha>` for unpinned items; flags `REVISION_MISMATCH` (`1`) if record pins a different commit | Commit override rejection test |
  | `validate --check-hashes --hash-mode both --commit <sha>` | Yes | Same provenance lock rule for canonical side; also checks worktree bytes | Both-mode revision lock test |
  | `validate --check-hashes --skip-git --hash-mode worktree` | Yes | Runs worktree byte hashes; overall **`INCOMPLETE` (`1`)** (Git provenance skipped) | Explicit offline worktree hash test |
  | `validate --check-hashes --skip-git` *(no `--hash-mode`)* | **No** | **`exit 2`** / `CONFLICTING_CLI_OPTIONS` *(refuses silent downgrade from canonical `git` mode)* | Ambiguous offline hash rejection test |
  | `validate --commit <sha>` *(no `--check-hashes`)* | **No** | **`exit 2`** / `CONFLICTING_CLI_OPTIONS` | Commit-without-hash rejection test |
  | `validate --hash-mode <any>` *(no `--check-hashes`)* | **No** | **`exit 2`** / `CONFLICTING_CLI_OPTIONS` | Mode-without-hash rejection test |
  | `validate --check-hashes --hash-mode worktree --commit <sha>` | **No** | **`exit 2`** / `CONFLICTING_CLI_OPTIONS` | Worktree-with-commit rejection test |
  | `validate --skip-git` + (`--hash-mode git` \| `--hash-mode both` \| `--commit <sha>`) | **No** | **`exit 2`** / `CONFLICTING_CLI_OPTIONS` | Skip-Git conflict matrix tests |
- **Validation command outcomes** *(command outcomes only — NOT phase statuses!)*:
  - **`PASS` (`exit 0`):** Zero `ERROR` findings **and** `validation_complete == true` (all requested/required checks actually executed).
  - **`FAIL` (`exit 1`):** One or more `ERROR` findings (regardless of whether additional checks were skipped).
  - **`INCOMPLETE` (`exit 1`, fail-closed):** Zero `ERROR` findings **but** `validation_complete == false` (one or more requested/required checks could not execute — e.g., `--skip-git`, missing `git` executable, missing artifact revision, missing approval evidence, unavailable runtime measurements, or missing dependency). **Never report unconditional `PASS` when checks were skipped.**
  - *Backward-compatibility note:* Unmodified `validate_governance.py` `v1.0.0` continues to exit `0` with a `GIT_UNAVAILABLE` warning on `--skip-git`; `brain.py validate` wraps it with stricter fail-closed `INCOMPLETE` semantics.
- **Human output:** Outcome banner (`PASS` / `FAIL` / `INCOMPLETE`), `checks_executed` vs `checks_requested`, skipped checks + reasons, error/warning counts, runtime, extended statistics, and findings.
- **JSON contract:** Mirrors `validate_governance.py` report plus `outcome` (`"PASS"|"FAIL"|"INCOMPLETE"`), `validation_complete` (`bool`), `checks_requested` (`list[str]`), `checks_executed` (`list[str]`), `checks_skipped` (`list[str]`), `skip_reasons` (`dict[str, str]`), `controller_version`, and `hash_summary`.
- **Exit codes:** `0` = `PASS` only; `1` = `FAIL` or `INCOMPLETE`; `2` = CLI usage error, conflicting flags, invalid `--repo-root`, missing `jsonschema`, or unexpected execution error.
- **Failure conditions:** Any static error, tampered/missing artifact hash, `< 8 * 1024**3` free bytes on `C:` (with `--check-disk`), unverified/missing/superseded/expired approval ref (with `--strict-approvals`), skipped requested check (`INCOMPLETE`), template example ID leaked in operational record.
- **Example:** `.\.venv\Scripts\python.exe -B .brain/brain.py validate --check-hashes --hash-mode git --check-disk --strict-approvals --verbose`
- **Acceptance tests:** Live repo returns `PASS` (`validation_complete: true`, `exit 0`); `--skip-git` returns `INCOMPLETE` (`validation_complete: false`, `exit 1`); `--skip-git --hash-mode git` returns `exit 2` (`CONFLICTING_CLI_OPTIONS`); missing `git` binary yields `INCOMPLETE`; missing revision/approval/runtime measurement yields `INCOMPLETE` (or `FAIL` under `--strict-approvals` where missing approval is an error); each defect class produces its exact code and `exit 1`.

### 6.5 `brain.py doctor`
- **Purpose:** Read-only environment & toolchain diagnostic — **must remain usable even when `jsonschema` is missing** (does not activate `.venv` or install packages).
- **Syntax:** `brain.py doctor [--json] [--verbose] [--repo-root PATH]`
- **Input validation:** Global flags only; **no hard `jsonschema` import gate** at startup.
- **Human output:** Table of checks: Python version (official target **`3.12`**, flagging `3.10` as temporary legacy validator runtime), `jsonschema` presence/version & `'date-time'` plugin status (emitting actionable escalation guidance referencing `P08.json` when absent — never auto-install), `setuptools`/`pyyaml`/`tomllib`, `.venv`, Git executable & version, protected **`C:`** free bytes vs `8 * 1024**3` bytes, and `validate_governance.py` importability.
- **JSON contract:** `data: { python: {...}, target_runtime: "3.12", packages: {...}, venv: {...}, git: {...}, storage_c: {...}, validator_importable: bool, remediation: [...] }`.
- **Exit codes (unambiguous):**
  - **`0`** — Diagnostics completed and all critical checks are healthy (informational warnings allowed, e.g., absent `'date-time'` format plugin).
  - **`1`** — Diagnostics executed successfully, but one or more critical checks failed (e.g., missing `jsonschema` in the active interpreter, `< 8 * 1024**3` free bytes on `C:`, missing Git, or missing core `.brain/` files).
  - **`2`** — CLI usage error, invalid `--repo-root`, or unexpected execution failure preventing diagnosis from running.
- **Example:** `.\.venv\Scripts\python.exe -B .brain/brain.py doctor`
- **Acceptance tests:** Runs cleanly without `jsonschema` returning `exit 1` + actionable escalation message; healthy env returns `exit 0`; bad `--repo-root` returns `exit 2`; reports `3.12` target vs `3.10` temporary runtime accurately; zero writes.

### 6.6 `brain.py history`
- **Purpose:** Read-only chronological summary of closed/in-review phases, `EV-*`, `REV-*`, `ADR-*`, and recorded failures (`.brain/failures/`).
- **Syntax:** `brain.py history [--limit N] [--phase P##] [--type phase|evidence|review|decision|experiment|failure|all] [--json] [--verbose] [--repo-root PATH]`
- **Input validation:** `--limit` positive integer (`>= 1`); `--phase` valid `P##` pattern; `--type` from enum choices.
- **Human output:** Sorted timeline (newest or chronological — specify ascending UTC timestamp with `record_id` tie-breaker for determinism), showing timestamp, record ID, type, status/verdict, Git commit (if present), and 1-line summary.
- **JSON contract:** `data: { events: [...], total_events: int, truncated: bool }`.
- **Exit codes:** `0` success; `1` corrupt record encountered; `2` invalid flags / bad root.
- **Failure conditions:** Non-positive `--limit`, invalid `--phase`, malformed JSON in operational record.
- **Example:** `python -B .brain/brain.py history --phase P07 --json`
- **Acceptance tests:** Deterministic sort order across timezone offsets (`+05:30` vs `Z`); `--limit` truncation flag accurate; empty `failures/` handled cleanly; zero writes.

---

## 07. Human-Readable and Machine-Readable Output `[PROPOSED]`

- **Human output:** Concise plain ASCII/UTF-8 text (no ANSI escape sequences when redirected or on legacy consoles; no emojis required). Respects `--verbose` for extended stats and lists.
- **JSON envelope (all `--json` responses):**
  ```json
  {
    "schema_version": "1.0.0",
    "spec_version": "1.0.0",
    "controller_version": "0.1.0",
    "command": "validate",
    "repo_root": "<resolved absolute path>",
    "python_version": "3.12.16",
    "jsonschema_version": "4.26.0",
    "format_checker_has_datetime": false,
    "outcome": "PASS",
    "validation_complete": true,
    "passed": true,
    "exit_code": 0,
    "checks_requested": ["structure", "schemas", "dag", "roadmap", "completion", "governance", "hygiene"],
    "checks_executed": ["structure", "schemas", "dag", "roadmap", "completion", "governance", "hygiene"],
    "checks_skipped": [],
    "skip_reasons": {},
    "elapsed_seconds": 0.1234,
    "summary": { "checks_run": 7, "checks_passed": 7, "error_count": 0, "warning_count": 0 },
    "findings": [],
    "data": {}
  }
  ```
  *Note: `outcome` is a validation command outcome (`"PASS"`, `"FAIL"`, or `"INCOMPLETE"`), never a phase status. `passed` is `true` **only** when `outcome == "PASS"` (`error_count == 0` and `validation_complete == true`). `spec_version` (`"1.0.0"`) is separate from the future unimplemented `brain.py` software version `controller_version` (`"0.1.0"`).*
- **Channel discipline:** When `--json` is passed, **only valid UTF-8 JSON** goes to `stdout`; unexpected diagnostic text goes to `stderr`. Sort keys/lists deterministically (`elapsed_seconds` is the only non-deterministic field, excluded from deterministic snapshot tests).
- **Redaction rule:** Never emit raw secret values, `.env` contents, tokens, or personal emails in either human or JSON output.

---

## 08. Exit Codes and Structured Errors `[PROPOSED]`

Matches [validate_governance.py](../validators/validate_governance.py#L14-L17) exit-code scale (`0` / `1` / `2`) with stricter fail-closed `INCOMPLETE` semantics in `brain.py`:
- **`0`** — Command succeeded (`PASS`: `0` `ERROR` findings **and** `validation_complete == true`; for `doctor`, diagnostics healthy).
- **`1`** — Governance, validation, policy, hash, readiness, lookup, or critical `doctor` check failure — **or `INCOMPLETE`** (requested/required checks skipped or unavailable, e.g., `--skip-git`, missing Git, missing revision/measurements/approvals).
- **`2`** — Execution error, CLI usage error, conflicting flags (`CONFLICTING_CLI_OPTIONS`), invalid `--repo-root`, or missing hard dependency (`jsonschema` on schema-validating commands; **not** `doctor`, which catches missing `jsonschema` and exits `1`).

**Structured finding format** (reuses `Finding` dataclass): `{ severity: "ERROR"|"WARNING", category, code, path, message }`.

**Proposed new `P08` error codes** *(in addition to all existing `validate_governance.py` codes)*:
- `PHASE_NOT_FOUND`, `CONFLICTING_CLI_OPTIONS`, `VALIDATION_INCOMPLETE`, `PATH_TRAVERSAL_BLOCKED`, `TEMPLATE_EXAMPLE_ID_LEAK`
- `ARTIFACT_HASH_MISMATCH`, `ARTIFACT_HASH_MISSING`, `ARTIFACT_EOL_DIFF`, `ARTIFACT_STREAM_INCOMPLETE`, `ARTIFACT_MODIFIED_DURING_READ`, `REVISION_MISMATCH`
- `DISK_RESERVE_BELOW_MIN` (`Policy #1`)
- `GPU_BUDGET_EXCEEDED_NO_APPROVAL` (`Policy #2`), `DISK_WRITE_BUDGET_EXCEEDED_NO_APPROVAL` (`Policy #3`), `BOUNDED_PLAN_EXCEEDED` (`Policy #4`)
- `CHECKPOINT_RETENTION_VIOLATION` (`Policy #5`), `FAILURE_REPORT_MISSING` (`Policy #6`)
- `MISSING_MAIN_PRETRAIN_APPROVAL` (`Policy #7`), `MISSING_RELEASE_APPROVAL` (`Policy #8`), `MISSING_EXPENDITURE_APPROVAL` (`Policy #9`)
- `APPROVAL_MISSING`, `APPROVAL_INVALID`, `APPROVAL_UNVERIFIABLE`, `APPROVAL_EXPIRED`, `APPROVAL_SUPERSEDED`, `APPROVAL_SCOPE_MISMATCH`, `APPROVAL_BUDGET_MISMATCH`, `APPROVAL_CONFIG_MISMATCH`, `APPROVAL_REPLAY_DETECTED`, `APPROVAL_CONFLICT`

### Validation Pipeline Diagram (`PASS` / `FAIL` / `INCOMPLETE`)

```mermaid
flowchart TD
    START["brain.py validate [options]"] --> STATIC["Static checks<br/>(validate_governance.py v1.0.0)"]
    STATIC --> EXT["Extended 8-schema, cross-ref,<br/>example-ID & Policy #1-#9 checks"]
    EXT --> OPT["Optional / requested checks:<br/>SHA-256 stream | C: disk bytes | strict approvals"]
    OPT --> RECORD["Record checks_requested,<br/>checks_executed, checks_skipped, skip_reasons"]
    RECORD --> ERR{"error_count > 0?"}
    ERR -->|Yes| FAIL["outcome: FAIL | passed: false | exit 1"]
    ERR -->|No| COMP{"checks_skipped empty?<br/>(validation_complete == true)"}
    COMP -->|No| INC["outcome: INCOMPLETE | passed: false | exit 1"]
    COMP -->|Yes| PASS["outcome: PASS | passed: true | exit 0"]

    classDef accent stroke:#FF5C35,stroke-width:2px
    class EXT,ERR,COMP accent
```

---

## 09. Repository Discovery and Path Safety `[PROPOSED]`

1. **Discovery precedence:** Explicit `--repo-root PATH` → walk upward from `Path(__file__).resolve().parent` until finding a directory containing both `.brain/CONSTITUTION.md` and `.brain/phases/`. Never silently assume `Path.cwd()` is the repo root.
2. **Containment check (`paths.resolve_safe(repo_root, rel_path)`):**
   - Reject absolute paths when a repository-relative path is expected (including Windows drive-qualified `C:\...` and UNC `\\server\...` paths).
   - Resolve with `Path.resolve(strict=False)` and enforce `resolved.is_relative_to(repo_root.resolve())` (blocks `../` escapes, mixed `/` and `\` separators, and symlinks/junctions pointing outside the repo).
   - Reject null bytes (`\x00`) and Windows reserved device names (`CON`, `PRN`, `AUX`, `NUL`, `COM1`–`COM9`, `LPT1`–`LPT9`) as record filenames.
3. **Template exclusion:** `.brain/templates/` is **always excluded** when indexing operational records (`phases`, `models`, `checkpoints`, `experiments`, `datasets`, `evidence`, `reviews`, `decisions`).

---

## 10. Strict JSON Loading and Schema Validation `[APPROVED REQUIREMENT]` / `[PROPOSED]`

- Load **every** schema and record via `load_json_strict()` (`UTF-8`, rejects duplicate JSON object keys via `object_pairs_hook`, wraps `UnicodeDecodeError` and `json.JSONDecodeError` as structured findings).
- Validate each schema itself using `Draft202012Validator.check_schema()`.
- Enforce supported `schema_version` (`phase`: `{"1.0.0", "1.1.0"}`; all other 7 schemas: `{"1.0.0"}`).
- Reject non-object JSON roots, filename-stem vs internal `id` mismatches, `PLACEHOLDER_MARKERS` (`REPLACE:`, `<REPLACE_`), and template example IDs (`P99`, `TASK-000`, `EXP-000`, `EV-000`, `REV-000`, `ADR-000`, `DS-EXAMPLE-01`, `MDL-EXAMPLE-001`, `CKPT-EXAMPLE-000`) inside operational records.

**Coverage of all 8 Draft 2020-12 schemas:**

| # | Schema | Version | Operational Directory | Current Status (`b6261cb`) |
| :---: | :--- | :---: | :--- | :--- |
| 1 | `phase.schema.json` | `1.1.0` | `.brain/phases/` | `60` records |
| 2 | `experiment.schema.json` | `1.0.0` | `.brain/experiments/` | `0` records |
| 3 | `dataset.schema.json` | `1.0.0` | `.brain/datasets/` | `0` records |
| 4 | `model.schema.json` | `1.0.0` | **`.brain/models/`** *(approved `P08` convention)* | Dir not created yet (`0` records) |
| 5 | `evidence.schema.json` | `1.0.0` | `.brain/evidence/` | `5` JSON records (`EV-001`–`EV-005`) |
| 6 | `review.schema.json` | `1.0.0` | `.brain/reviews/` | `2` JSON records (`REV-001`–`REV-002`) |
| 7 | `decision.schema.json` | `1.0.0` | `.brain/decisions/` | `2` JSON records (`ADR-001`–`ADR-002`) |
| 8 | `checkpoint.schema.json` | `1.0.0` | **`.brain/checkpoints/`** *(approved `P08` convention)* | Dir not created yet (`0` records; binaries stay gitignored) |

*(Missing empty `.brain/models/` or `.brain/checkpoints/` directories are treated as `0` records during read-only inspection, not errors.)*

---

## 11. Cross-Record Referential Integrity `[PROPOSED]`

Extends `validate_governance.py`'s existing `EV-*` / `REV-*` / `EXP-*` checks across all 8 record types:
- **`phase`:** `dependencies`/`optional_dependencies` → `phase`; `evidence_ids` → `evidence` (`verified` & associated when `completed`); `review_ids` → `review` (`pass` & independent when `completed`).
- **`experiment`:** `phase_id` → `phase`; `dataset_refs[].dataset_id` → `dataset`; `model_config.model_id` → `model`; `evidence_ids` → `evidence`; `checkpoint_ids` → `checkpoint`; `failure_report_ref` → existing file under `.brain/failures/` (when `failed`/`invalid`); `owner_approval_ref`/`bounded_plan_ref` → approval artifact (Sec. 17).
- **`dataset`:** `evidence_ids` → `evidence`; `contamination_checks[].evidence_id` → `evidence`.
- **`model`:** `parent_model_id` → `model` (acyclic lineage check, `null` for `random_init`); `training_history[].experiment_id` → `experiment`; `checkpoint_id` → `checkpoint`; `evaluation_refs` → `evidence`/`experiment`; `release_readiness.independent_review_id` → `review`; `release_readiness.owner_approval_ref` → approval artifact.
- **`evidence`:** `associated_refs` → valid entity ID pattern (existing record check when referenced type is populated); `git_commit` → `verify_git_commit()` when Git enabled.
- **`review`:** `supporting_evidence_ids` → `evidence`; `reviewed_revision.git_commit` → `verify_git_commit()` when Git enabled.
- **`decision`:** `superseded_decisions` / `superseded_by` → `decision` (acyclic supersession check); `evidence_ids` → `evidence`.
- **`checkpoint`:** `model_id` → `model`; `experiment_id` → `experiment`; `recovery_verification.evidence_id` → `evidence`; `failure_report_ref` → file under `.brain/failures/` when `corrupt`.

---

## 12. Timestamp and Chronological Validation `[APPROVED REQUIREMENT]`

Reuse `collect_date_time_values()` and `parse_rfc3339_strict()` (mandatory because global `jsonschema 4.26.0` lacks the `'date-time'` format plugin; also ensures consistent behavior on Python 3.12 regardless of optional plugins):
- Rejects missing timezone offsets, invalid months/days (e.g., `2027-02-30`), non-leap `2027-02-29`, malformed offsets, and whitespace-only strings.
- Handles leap years (`2028-02-29`), leap second `:60`, and arbitrary fractional seconds cleanly on both Python 3.10 and 3.12.
- Enforces chronological invariants: `phase.completed_at >= phase.started_at`; `experiment.completed_at >= experiment.started_at`; `evidence.verified_at >= evidence.timestamp`; `checkpoint.recovery_verification.verified_at >= checkpoint.created_at`.

---

## 13. SHA-256 Artifact Verification (Bounded-Memory Streaming) `[PROPOSED]`

Designed specifically for the owner's `16 GB` (`15.71 GiB`) RAM laptop so multi-hundred-MB datasets or checkpoints are **never** buffered whole in memory:

- **Fixed-size chunked streaming (`CHUNK_SIZE = 1024 * 1024`, i.e., `1 MiB`):**
  - **Working-tree files (`--hash-mode worktree`):** Open in binary mode (`open(path, "rb")`), record `(st_size, st_mtime_ns)` before reading, feed `hashlib.sha256().update(chunk)` per chunk until EOF, then re-stat `(st_size, st_mtime_ns)` after reading. If size or mtime changed mid-read, reject with `ARTIFACT_MODIFIED_DURING_READ` (do not emit a torn digest).
  - **Canonical Git blobs (`--hash-mode git`):** Stream directly via `subprocess.Popen(["git", "-C", str(repo_root), "show", f"{commit}:{rel_path}"], stdout=subprocess.PIPE, stderr=subprocess.PIPE, shell=False)` (**never** `subprocess.check_output()`, which loads the entire artifact into RAM!). Read `proc.stdout.read(CHUNK_SIZE)` iteratively, drain `stderr` safely (bounded buffer), call `proc.wait(timeout=...)`, and **require `proc.returncode == 0`** before accepting any digest. Non-zero exit yields `ARTIFACT_HASH_MISSING` (if object missing) or `ARTIFACT_STREAM_INCOMPLETE` (truncated/errored pipe).
  - **Both mode (`--hash-mode both`):** Stream both independently and compare against recorded digest; never silently normalize binary artifacts or treat mismatched hashes as valid.
- **Strict binary & line-ending (`ARTIFACT_EOL_DIFF`) semantics:**
  - Zero newline normalization inside the SHA-256 hash calculation.
  - **Binary artifacts** (weights, checkpoints, tokenized shards, archives, images): **Always** require exact byte-level equality; **never** apply EOL normalization or classify mismatches as EOL-only.
  - **Canonical `git` mode:** Verify recorded SHA-256 strictly against raw canonical Git blob bytes. Exact match → `PASS`; mismatch → `ARTIFACT_HASH_MISMATCH` (`ERROR`, `exit 1`). If `--commit` disagrees with a record's pinned `git_commit`, fail with `REVISION_MISMATCH` (`ERROR`, `exit 1`).
  - **Working-tree `worktree` mode:** Verify recorded SHA-256 strictly against raw working-tree bytes. **A raw-byte digest mismatch remains a verification failure (`ERROR`, `exit 1`), including EOL-only differences.** When Git is available and a streaming comparator proves the text mismatch is strictly CRLF/LF-only, emit `ARTIFACT_EOL_DIFF` alongside the failure diagnosis.
  - **`both` mode:** Report `canonical_git` and `working_tree` results **separately** inside `hash_summary`. If canonical bytes match **but** working-tree bytes differ solely by CRLF/LF, explicitly report `ARTIFACT_EOL_DIFF` **and** mark the working-tree check **non-passing** (`ERROR` / `FAIL`) — **never** falsely report byte equality.
  - **Chunk-boundary-safe streaming EOL comparator:** Carry a 1-byte pending-CR flag (`prev_ended_with_cr: bool`) across consecutive `1 MiB` chunk reads so a `\r\n` (`0x0D 0x0A`) sequence split across two chunk boundaries is collapsed accurately during text-only EOL *diagnosis* (never mutating the SHA-256 stream).
  - Any non-EOL byte difference → `ARTIFACT_HASH_MISMATCH` (`ERROR`). Missing local file or Git object → `ARTIFACT_HASH_MISSING` (`ERROR`). Interrupted/short stream (e.g., byte count mismatch against `size_bytes`) → `ARTIFACT_STREAM_INCOMPLETE` (`ERROR`).
- **Binary checkpoint integrity:** Verify `checkpoint.artifact_hash` and `checkpoint.storage_size_bytes` via streaming file reads; enforce path containment and confirm checkpoint binaries are not tracked in Git.

---

## 14. Dependency Graph and Readiness Resolution `[PROPOSED]`

Three concepts are strictly separated and must **never** be conflated:
1. **Direct mandatory dependency readiness** (is each direct `d` in `phase.dependencies` satisfied?)
2. **Transitive historical verification completeness** (are any transitive ancestors `historically_reported_completed` with `evidence_verified: false`?)
3. **Execution authorization** (readiness is **strictly advisory** — never authorizes starting a phase, running training, installing packages, or spending money!)

```mermaid
flowchart TD
    LOAD["Load all phase JSON records"] --> CHECK["Check self-loops, duplicates,<br/>missing IDs, M∩O == ∅"]
    CHECK -->|Error| FAIL["exit 1 (DAG invariant error)"]
    CHECK -->|OK| KAHN["kahns_topological_sort()<br/>(mandatory + combined graphs)"]
    KAHN -->|Cycle| CYC["exit 1 (CIRCULAR_DEPENDENCY)"]
    KAHN -->|Acyclic| SPLIT["Separate deferred phases<br/>(--include-deferred -> deferred_advisory)"]
    SPLIT --> SCAN["For each planned phase"]
    SCAN --> DIRECT{"Direct mandatory deps:<br/>all status == 'completed'?"}
    DIRECT -->|Direct dep is historical<br/>or incomplete| BLK["NOT verified-ready<br/>(report direct blocker / historical status)"]
    DIRECT -->|Yes (all completed)| TRANS{"Any transitive ancestor<br/>historically_reported_completed?"}
    TRANS -->|Yes| WARN["ELIGIBLE (advisory) + WARNING<br/>historical_unverified_ancestors"]
    TRANS -->|No| CLEAN["ELIGIBLE (advisory,<br/>fully_verified_ancestors)"]
    WARN --> SORT["Sort deterministically:<br/>(tier_priority, phase_id)"]
    CLEAN --> SORT
    SORT --> NOTE["Does NOT grant execution authorization"]

    classDef accent stroke:#FF5C35,stroke-width:2px
    class KAHN,DIRECT,TRANS accent
```

- **Direct historical dependency rule:** A direct mandatory dependency with `status == "historically_reported_completed"` does **not** automatically satisfy a verified completion requirement (`evidence_verified: false` is preserved and explicitly surfaced). `completed` and reviewed direct dependencies remain recognized as `completed`.
- **Transitive historical ancestors & `P08` baseline (`[VERIFIED FACT]`):** `P00`–`P05` retain `historically_reported_completed`. Owner-approved closures of `P06` and `P07` are **not** retroactively invalidated. Specifically for **`P08`**:
  - Direct mandatory dependencies `P06` and `P07` are both **`completed`** (and independently reviewed).
  - Transitive ancestors `P00`–`P05` are surfaced as explicit `historical_unverified` warnings.
  - Eligibility to start `P08` does **not** itself grant execution authorization.
- **Deferred phases (`--include-deferred`):** Never placed in `eligible`; emitted in a separate `deferred_advisory` list so they cannot be confused with runnable work.
- **Mandatory vs optional & determinism:** Optional deps never block readiness or `P42`/`P56` gates (`mandatory_ancestors()` reused). Eligible list sorted by `(tier_priority [CORE:0, REL:1, OPT:2, FUT:3], phase_id)`.

---

## 15. Phase Lifecycle and Transition Semantics `[PROPOSED]`

Exact permitted statuses from [phase.schema.json](../schemas/phase.schema.json#L49-L57): `planned`, `active`, `blocked`, `in_review`, `historically_reported_completed`, `completed`, `deferred`. *(No new statuses invented.)*

- **Legal transitions (reference model for future mutating controller; read-only `P08` validates current state only):**
  - `planned` → `active` | `deferred`; `deferred` → `planned`
  - `active` → `blocked` | `in_review`; `blocked` → `active`
  - `in_review` → `active` | `completed`
  - `historically_reported_completed` → `in_review` *(only when genuine independent verification audit begins; never jumps directly to `completed`)*
- **Illegal / prohibited:** `planned` → `completed`, `completed` → `active`/`planned`, skipping `evidence_ids`/`review_ids`/`completed_at` on `completed`, or fabricating records.
- **Task-level invariants:** `planned` phases cannot contain `active`/`completed` tasks; `completed` phases require all tasks `completed`/`skipped` and all `completion_conditions` `met: true`.

---

## 16. Evidence and Independent Review Verification `[PROPOSED]`

- **Completion proof allowlist:** Only `verification_status == "verified"` counts (`draft`, `recorded`, `disputed`, `invalidated` rejected for completion proof and passing reviews).
- **Phase association:** Reuse `_is_evidence_associated_with_phase()` semantics (direct `phase_id` in `associated_refs`, linked `EXP-*` with matching `phase_id`, or unique unambiguous `TASK-*`).
- **Independence:** `verdict == "pass"` requires `independent_review.is_independent == true`, `kind != self` (separate agent / external human / human owner), and **zero** unresolved `severity == "blocker"` findings.
- **Git commit revision:** Every operational review's `reviewed_revision.git_commit` must pass `verify_git_commit()` when Git is enabled (rejecting all-zero placeholders, nonexistent SHAs, ambiguous short SHAs, and non-commit objects).

---

## 17. Owner Authorization and Approval Artifacts (Fail-Closed) `[PROPOSED]` / `[UNRESOLVED]`

> **Fail-Closed Rule:** Only **`verified`** authorization may satisfy a mandatory execution authorization gate. Never treat a boolean (`owner_approval_required: true`) or arbitrary non-blank string (`owner_approval_ref: "approved"`) alone as proof of authorization.

**Six distinct authorization states:**

| State | Meaning | Satisfies Mandatory Gate? | Error Code |
| :--- | :--- | :---: | :--- |
| **`verified`** | Referenced artifact exists outside `templates/`, validates against schema, `status == "accepted"`, `approval_status == "owner_approved"`, not superseded/expired/replayed, scope + exact config SHA-256 + numeric budgets match | **Yes** *(within local-file limits)* | — |
| **`missing`** | Required approval reference absent, `null`, or blank | **No** | `APPROVAL_MISSING` |
| **`invalid`** | Referenced artifact violates schema, has wrong status (`rejected`/`proposed`/`deferred`), mismatches scope/exact config SHA-256, exceeds budget ceilings, or conflicts with another accepted decision | **No** | `APPROVAL_INVALID` / `APPROVAL_*_MISMATCH` / `APPROVAL_CONFLICT` |
| **`unverifiable`** | Referenced ID/file not found on disk, unreadable, or lacks required metadata to evaluate scope/budget/hash | **No** | `APPROVAL_UNVERIFIABLE` |
| **`expired`** | Referenced bounded plan or approval window timestamp has elapsed before execution timestamp | **No** | `APPROVAL_EXPIRED` |
| **`superseded`** | Referenced decision has `status == "superseded"` or non-null `superseded_by` | **No** | `APPROVAL_SUPERSEDED` |

```mermaid
flowchart TD
    REQ["Gated Action / Record<br/>(main pretrain, >15m GPU, >1 GiB write,<br/>release, spend, phase closure)"] --> PRESENT{"approval_ref present?"}
    PRESENT -->|No| S_MISS["MISSING (fail-closed)"]
    PRESENT -->|Yes| LOOK["Resolve ref in .brain/decisions/<br/>(never templates/)"]
    LOOK -->|Not found / unreadable| S_UNV["UNVERIFIABLE (fail-closed)"]
    LOOK -->|Found| SUP{"status == 'superseded' or<br/>superseded_by set?"}
    SUP -->|Yes| S_SUP["SUPERSEDED (fail-closed)"]
    SUP -->|No| VER{"accepted + owner_approved +<br/>exact config SHA-256 + budget <= cap + scope?"}
    VER -->|No| S_INV["INVALID (fail-closed)"]
    VER -->|Yes| EXP{"Expired window or<br/>single-use replay?"}
    EXP -->|Yes| S_EXP["EXPIRED / REPLAY (fail-closed)"]
    EXP -->|No| S_OK["VERIFIED<br/>(metadata matched; NOT cryptographic proof of author)"]

    classDef accent stroke:#FF5C35,stroke-width:2px
    class VER,S_OK accent
```

**Important boundaries (`[UNRESOLVED]`):**
- **No dedicated approval-artifact format is ratified yet:** Only `decision.schema.json` (`ADR-*` / `UD-*`) exists today. This spec does **not** invent a new owner-approved approval schema or signature scheme.
- **Metadata match vs author proof:** Matching recorded `approved_by` / `approved_at` JSON fields confirms *internal metadata consistency*, **not** cryptographic identity of the human author (Git-tracked plain JSON can be edited by anyone with repo write access until signed commits/detached signatures are adopted `[FUTURE]`).

---

## 18. Enforcement of All Nine Ratified Policies

> **Boundary Honesty:** A **read-only** controller validates recorded state and live disk measurements when invoked. It **cannot** physically block operations executed outside its process boundary (e.g., running `python train.py` directly or deleting files in Explorer).

| Policy | Rule (`[APPROVED RULE]`) | Source of Truth | Check Type | Required Inputs | Logic / Failure / Error Code | Test Scenario |
| :---: | :--- | :--- | :--- | :--- | :--- | :--- |
| **`#1`** | Min **`8 GiB`** free storage on **`C:`** | `CONSTITUTION.md:181`, `experiment.schema.json:93` | **Live runtime** (+ schema `>= 8`) | `shutil.disk_usage("C:\\").free` (+ target volume separately) | Fail if `free_bytes < 8 * 1024**3` (`8,589,934,592` B, unrounded!) → `DISK_RESERVE_BELOW_MIN` | `8*1024**3 - 1` fail; `8*1024**3` pass; `8*1024**3 + 1` pass |
| **`#2`** | Max **`15 min`** GPU outside approved batch | `CONSTITUTION.md:259`, `experiment.schema.json:274` | **Static + runtime** | `max_gpu_minutes`, `owner_approval_ref`, `bounded_plan_ref` | Running/completed `> 15` without `verified` approval/plan → `GPU_BUDGET_EXCEEDED_NO_APPROVAL` | `15.0` pass; `15.1` unapproved fail |
| **`#3`** | Max **`1 GiB`** disk writes outside approved batch | `CONSTITUTION.md:259`, `experiment.schema.json:278` | **Static + runtime** | `max_disk_write_gib`, approval/plan ref | Running/completed `> 1.0` without `verified` approval/plan → `DISK_WRITE_BUDGET_EXCEEDED_NO_APPROVAL` | `1.0` pass; `1.01` unapproved fail |
| **`#4`** | Autonomous within approved **Bounded Experiment Plan** | `CONSTITUTION.md:251`, `L295-L310` | **Static + cumulative runtime** | All `EXP-*` citing `bounded_plan_ref` | Check declared/reserved/measured budgets & attempts separately (see Sec. 19; `UNMEASURED` → `INCOMPLETE`) → `BOUNDED_PLAN_EXCEEDED` | 2 measured runs within cap pass; 3rd exceeds fail; unmeasured → `INCOMPLETE` |
| **`#5`** | Retain **best and latest** checkpoints | `CONSTITUTION.md:184`, `checkpoint.schema.json:33` | **Static + future execution** | `.brain/checkpoints/CKPT-*.json` per `EXP-*` | Evaluate lifecycle-aware retention table below (no false positives pre-checkpoint) → `CHECKPOINT_RETENTION_VIOLATION` | All 7 retention scenarios below |
| **`#6`** | Permanently preserve **failed experiment reports** | `CONSTITUTION.md:191`, `experiment.schema.json:197` | **Static + Git history** | `EXP-*` `failed`/`invalid` + `failure_report_ref` | Missing report file or deleted tracked failure record → `FAILURE_REPORT_MISSING` | Valid failure + report pass; missing fail |
| **`#7`** | Explicit approval for **main pretraining** | `CONSTITUTION.md:260`, `experiment.schema.json:245` | **Static + approval verification** | `is_main_pretraining: true`, `owner_approval_ref` | Bounded plan **cannot** substitute; `verified` owner approval required → `MISSING_MAIN_PRETRAIN_APPROVAL` | Bounded-plan-only bypass rejected |
| **`#8`** | Explicit approval for **public model releases** | `CONSTITUTION.md:316`, `model.schema.json:145` | **Static + approval verification** | `MDL-*` `status == "released"`, `release_readiness` | Require `owner_approved: true`, `verified` `owner_approval_ref`, `pass` `REV-*`, card, SPDX license, SHA-256 → `MISSING_RELEASE_APPROVAL` | Fake approval ref rejected |
| **`#9`** | Explicit approval for **financial expenditure** | `CONSTITUTION.md:260` | **Future execution / manual gate** | Any decision/plan declaring cost `> 0` | Cannot observe external credit cards/cloud consoles; check declared expenditure refs → `MISSING_EXPENDITURE_APPROVAL` | Cost flag without approval fails |

### `Policy #5` Lifecycle-Aware Checkpoint Retention Rules (`[PROPOSED]`)

| Scenario | Expected Retention Evaluation | False-Positive Guard |
| :--- | :--- | :--- |
| 1. Experiment before first checkpoint (`planned`, or early `running` with `0` saved checkpoints) | **PASS** (no violation) | Do not require checkpoints before first save step |
| 2. First checkpoint serves as **both `best` and `latest`** | **PASS** (satisfies both roles via single saved/verified checkpoint) | See single-`retention_role` schema limitation below |
| 3. Multiple checkpoints saved | **PASS** iff highest-step active checkpoint (`latest`) AND best-metric checkpoint (`best`) are retained (not `pruned`/`corrupt`/missing) | Intermediate/older checkpoints may be `pruned` |
| 4. Improved validation metric on newer checkpoint | Previous `best` becomes eligible for pruning only *after* new `best` is `saved`/`verified` | Never prune old `best` while new checkpoint is `writing` |
| 5. No validation metric available yet (e.g., loss-only/pre-eval) | Latest saved/verified checkpoint satisfies `latest`; `best` deferred as `UNMEASURED` (`WARNING`, not `ERROR`) | Avoid false `CHECKPOINT_RETENTION_VIOLATION` |
| 6. Interrupted training (`aborted` / `failed` mid-run) | Latest complete checkpoint (`saved`/`verified`) + prior `best` (if any) must remain retained; `writing`/`corrupt` record preserved as diagnostic (with `failure_report_ref` if `corrupt`) | Never delete partial failure evidence (`Policy #6`) |
| 7. Missing or `corrupt` retained (`best` or `latest`) checkpoint | **FAIL** → `CHECKPOINT_RETENTION_VIOLATION` (unless replaced by another intact `best`/`latest` & failure report exists) | Always verify `corrupt` has `failure_report_ref` |

> **Schema Limitation (`[VERIFIED FACT]` — do NOT amend schema in `TASK-001-R1`):** [checkpoint.schema.json:31-35](../schemas/checkpoint.schema.json#L31-L35) defines `retention_role` as a **single scalar enum** (`"best"`, `"latest"`, `"milestone"`, `"intermediate"`, `"released"`), not an array. One checkpoint file serving as *both* `best` and `latest` cannot express both roles simultaneously in `retention_role` alone; the controller infers dual satisfaction when only one `saved`/`verified` checkpoint exists (or when the highest-step checkpoint also holds the best metric).

---

## 19. Resource Budgets and Live Storage Checks `[PROPOSED]`

- **Protected `C:` drive rule (`Policy #1`):** **Always** inspect the protected `C:\` volume via `shutil.disk_usage("C:\\")` **even when `--repo-root` points to a different volume** (e.g., `D:\`). When `--repo-root` or a target artifact path resides on a different drive, inspect **that volume separately** as an additional check without replacing the `C:` check.
- **Exact integer byte comparison (zero rounding):**
  - `MIN_FREE_DISK_BYTES = 8 * 1024**3` (`8,589,934,592` bytes).
  - Pass iff `free_bytes >= MIN_FREE_DISK_BYTES`; fail iff `free_bytes < MIN_FREE_DISK_BYTES` (`DISK_RESERVE_BELOW_MIN`).
  - Human display may format GiB to 2 decimal places, **never** before evaluating the threshold (`8,589,934,591` bytes displays `8.00 GiB` rounded but **MUST FAIL**!).
  - Injectable disk-probe callable enables deterministic boundary tests (`MIN - 1`, `MIN`, `MIN + 1`).
- **GPU & Resource Budget Accounting (strictly separated quantities):**
  1. **Declared GPU budget** (`resource_budget.max_gpu_minutes`): Maximum ceiling an experiment declares before running — **never** actual consumption.
  2. **Reserved GPU budget:** Sum of `max_gpu_minutes` committed to `planned`/`running` experiments under a bounded plan (ceiling allocation, not measured usage).
  3. **Measured GPU usage:** Actual GPU-active duration measured by hardware/profiler telemetry (`[FUTURE]` — see schema gap below).
  4. **Wall-clock duration** (`results.wall_clock_minutes`): Total elapsed start-to-end time (includes CPU loading, pauses, I/O, thermal waits) — **never equate `wall_clock_minutes` with measured GPU usage!**
  5. **CPU preprocessing duration:** Time spent on non-GPU tokenization, data loading, or evaluation (`[FUTURE]` — tracked separately from GPU time).
  6. **Disk-write consumption** (`results.disk_written_gib` vs `resource_budget.max_disk_write_gib`): Actual bytes written vs declared ceiling.

  > **Verified Schema Gap (`[VERIFIED FACT]` — do NOT modify schema in `TASK-001-R2`):** [experiment.schema.json](../schemas/experiment.schema.json) `results` contains `['summary', 'hypothesis_outcome', 'wall_clock_minutes', 'peak_vram_mib', 'tokens_per_second', 'disk_written_gib', 'final_free_disk_gib']` — it has **no dedicated measured GPU-duration field** and **no CPU preprocessing duration field**. *Proposed future schema evolution (`[FUTURE]`, separate approval required):* add optional nullable `measured_gpu_minutes` and `cpu_preprocessing_minutes` (plus `measurement_source`) in a backward-compatible `experiment.schema.json` `v1.1.0`.

- **Budget evaluation by experiment lifecycle state** *(all 6 exact `experiment.schema.json` `status` enum values: `planned`, `running`, `completed`, `aborted`, `failed`, `invalid`)*:

  | Experiment Status | Accounting Treatment | Missing Required Measurement |
  | :--- | :--- | :--- |
  | `planned` | Counts toward **reserved** GPU/disk budget & attempt count only (`0` actual usage claimed only *after* confirming never started) | Execution authorization denied if budget/approval unverified |
  | `running` | Counts toward **reserved** ceiling; actual GPU usage reported `UNMEASURED` unless live telemetry exists | `INCOMPLETE` for measured-usage audit; never report `0` |
  | `completed` | Uses `measured_gpu_minutes` when available (`[FUTURE]`); keeps `wall_clock_minutes` labeled strictly as wall-clock | **`UNMEASURED` → `INCOMPLETE`** (never substitute `wall_clock_minutes` or `max_gpu_minutes` as GPU usage!) |
  | `failed` | Preserves actual measured/wall-clock values if recorded + `failure_report_ref` (`Policy #6`); counts as **1 attempt** | `UNMEASURED` → `INCOMPLETE` for budget reconciliation; never zeroed out |
  | `aborted` *(interrupted)* | Counts as **1 attempt**; retains partial measured usage if logged | `UNMEASURED` → `INCOMPLETE`; never assume `0` consumed |
  | `invalid` | Retains all recorded resource consumption, counts actual execution attempt(s), preserves `failure_report_ref` & `invalidation_reason`, **excludes scientific metrics from comparisons**, and **never restores consumed budgets automatically** | **`UNMEASURED` → `INCOMPLETE`**; never treat missing consumption as `0` |

  *Retry note:* **Retry is an attempt relationship (`attempt_number > 1` or linked follow-up `EXP-*`), NOT an additional schema status.** Each retry attempt counts separately toward `max_attempts`, and cumulative reserved & measured totals are tracked separately across all attempts (including `failed`, `aborted`, and `invalid` runs). Any attempt lacking required measurements marks the cumulative measured total `INCOMPLETE`.

- **Fail-closed on unmeasured budgets:** Never fabricate `0` consumption, never equate declared ceilings or `wall_clock_minutes` to GPU usage, and **never grant execution authorization** when required budget or measurement evidence is unavailable (`UNMEASURED` / `INCOMPLETE`).

---

## 20. Failure Handling and Recovery `[PROPOSED]`

- **Fail-closed on corrupt inputs:** Duplicate JSON keys, malformed UTF-8/JSON, invalid schema, or unreadable files produce structured `ERROR` findings (`exit 1`) — never swallowed silently.
- **No partial writes:** Initial `P08` CLI is strictly read-only. Future mutating commands (`transition`, deferred) must use same-directory `tempfile` → `flush()` → `os.fsync()` → `os.replace()` (handling Windows `PermissionError`), pre-write SHA-256 optimistic concurrency checks, and `--dry-run`.
- **Clear escalation:** Missing `jsonschema` in `.venv` emits an explicit escalation message referencing `P08.json` (never runs `pip install`).

---

## 21. Security, Privacy and Credential Protection `[APPROVED REQUIREMENT]` / `[PROPOSED]`

- **Path safety:** Strict containment (`is_relative_to`), symlink escape checks, reserved Windows device name checks.
- **Subprocess safety:** List-form `subprocess.run([...], shell=False, timeout=10..15)` only — zero shell interpolation.
- **Secret protection:** Reuse `SECRET_PATTERNS` non-disclosing scan; never read `.env`, SSH keys, tokens, or `HF_TOKEN`; never echo matched secret strings or local user directory credentials in reports or errors.
- **Prompt/data hygiene:** Treat JSON record contents strictly as untrusted data (never `eval`, `exec`, or dynamic imports from record fields).

---

## 22. Determinism and Reproducibility `[PROPOSED]`

- Sort all directory globs, dependency lists, eligible-phase lists, findings `(severity, category, code, path, message)`, and JSON object keys deterministically (except timestamp/elapsed metadata fields explicitly marked volatile).
- Pin canonical byte reading (`encoding="utf-8"` for text/JSON, `"rb"` / binary `git show` for hashes).
- Isolate every test via `tempfile.TemporaryDirectory()` with zero dependency on network, GPU, or wall-clock race conditions.

---

## 23. Windows PowerShell 5.1 Compatibility `[VERIFIED FACT]` / `[PROPOSED]`

- **Shell:** Document examples with `;` chaining (never `&&` / `||`) and PowerShell `$env:LOCALAPPDATA` syntax.
- **Path handling:** `pathlib.Path` everywhere; normalize `\` → `/` in canonical finding paths and Git blob paths (`git show <sha>:a/b/c`).
- **Dual Python trap & official target runtime:** **Official controller target is project Python `3.12`** (`.\.venv\Scripts\python.exe`, `3.12.16`). Global `Python 3.10.11` (`jsonschema 4.26.0`) is strictly a **temporary existing validator environment** — do **not** impose mandatory Python `3.10` compatibility on `brain.py` without explicit owner approval (existing `validate_governance.py` remains untouched and Python 3.10-compatible). `jsonschema` is designated as a future development dependency requiring separate owner approval before installing into `.venv`.
- **File locking:** Guard file reads against transient `PermissionError` and handle Windows CRLF vs Git LF explicitly in hash reporting.

---

## 24. Testing and Acceptance Matrix `[PROPOSED]`

Preserves all **114** existing tests in [test_validate_governance.py](../validators/test_validate_governance.py) untouched. New tests live in `.brain/validators/test_brain.py` using isolated temp dirs, dynamic baselines, and collision-free `_allocate_synthetic_ids()`.

| Category | Required Scenarios | Expected Result |
| :--- | :--- | :--- |
| Valid repo | Live repo `validate`, `status`, `phase P08`, `next`, `doctor`, `history` | `exit 0`, zero false positives |
| Malformed / dup keys | Invalid JSON, non-UTF-8, duplicate object key | `exit 1`, `MALFORMED_JSON` / `DUPLICATE_JSON_KEY` |
| Schema violations | All 8 schemas (incl. `models/`, `checkpoints/`) missing/extra/bad fields | `exit 1`, schema error code |
| Broken references | Missing `EV-*`, `REV-*`, `EXP-*`, `DS-*`, `MDL-*`, `CKPT-*`, template drop-in | `exit 1`, exact ref error code |
| DAG errors | Cycle, self-loop, `M ∩ O` overlap, `OPT` blocking `P42` | `exit 1`, DAG error code |
| Timestamps | `2027-02-30`, non-leap `2027-02-29`, missing TZ, `completed_at < started_at` | `exit 1`, `INVALID_TIMESTAMP` / `REVERSED_TIMESTAMPS` |
| Authorization | Fake `owner_approval_ref`, main pretrain w/ `bounded_plan_ref` only, superseded/rejected `ADR`, budget/config mismatch, replay | `exit 1`, exact `APPROVAL_*` / `MISSING_*_APPROVAL` code |
| Tampered evidence | 1-byte flip on artifact, missing file, CRLF vs LF text diff, binary checkpoint mismatch | `exit 1` (mismatch/missing); explicit EOL diagnostic |
| Review revisions | All-zero SHA, nonexistent SHA, blob SHA, unresolved `blocker` in `pass` review | `exit 1`, `MISSING_REVIEW_GIT_COMMIT` / schema error |
| Budget & storage | `8*1024**3 - 1` (fail), `8*1024**3` (pass), `8*1024**3 + 1` (pass), `--repo-root` on non-`C:` drive still checks `C:`, `15.1m` GPU, `1.1 GiB` write, cumulative bounded-plan overflow | `exit 1`, exact integer-byte threshold |
| Partial validation & flag matrix | Every valid & invalid row of Sec. 06.4 table (`--skip-git`, `--commit` w/o `--check-hashes`, `--hash-mode` w/o `--check-hashes`, `--commit` w/ `worktree`, `--check-hashes --skip-git` w/o `--hash-mode`, `--commit` overriding pinned `git_commit`) | `INCOMPLETE` (`exit 1`), `REVISION_MISMATCH` (`exit 1`), or `CONFLICTING_CLI_OPTIONS` (`exit 2`) |
| GPU budget accounting | Separate declared/reserved/measured/wall-clock/CPU/disk; all 6 statuses (`planned`/`running`/`completed`/`aborted`/`failed`/`invalid`) + retries as attempt relationship; missing measured GPU field → `UNMEASURED` / `INCOMPLETE` | Never equates `wall_clock_minutes` or `max_gpu_minutes` to GPU usage |
| Invalid experiment accounting | (a) `invalid` with measured resource usage; (b) `invalid` with missing measurements; (c) invalidated run followed by retry; (d) invalid metrics excluded from scientific comparisons while consumption remains counted | Budget never restored; attempt counted; metrics excluded; missing usage → `INCOMPLETE` |
| Historical & deferred deps | Direct `historically_reported_completed` dep, transitive `P00`–`P05` warning on `P08`, `--include-deferred` separates `deferred_advisory` | Never auto-satisfies verified completion or eligibility |
| Checkpoint retention (`Policy #5`) | Pre-first checkpoint, single `best`+`latest` checkpoint, multiple checkpoints, improved metric, no metric, interrupted training, missing/corrupt retained checkpoint | Zero false positives; corrupt/missing caught |
| `doctor` without `jsonschema` | Mocked missing `jsonschema` returns `exit 1` + actionable escalation; healthy env `exit 0`; bad root `exit 2` | Usable without `jsonschema` |
| Streaming SHA-256 & EOL | Large synthetic artifact read in `1 MiB` chunks, Git non-zero exit, truncated pipe, mid-read file modification, `\r\n` split across chunk boundary, binary artifact untouched, `both` mode reporting EOL non-passing worktree separately | Bounded memory; incomplete streams & EOL mismatches fail cleanly |
| Path safety | `../escape`, absolute Windows path, symlink escape, reserved device name (`CON.json`) | `exit 1`, `PATH_TRAVERSAL_BLOCKED` |
| Windows & determinism | Mixed `/` & `\` paths, repeated `--json` runs byte-identical (excluding `elapsed_seconds`) | Exact match, `exit 0` |
| Read-only immutability | Pre/post SHA-256 of all live `.brain/` JSON & docs across every CLI command | `100%` byte-identical |
| ID collision safety | Inherited live records + dynamic synthetic allocator + mismatched filenames | Zero collisions/overwrites |

*(No test count is invented ahead of implementation.)*

---

## 25. Implementation Sequence Mapped to Existing Tasks `[APPROVED REQUIREMENT]` / `[PROPOSED]`

```mermaid
flowchart TD
    T1["TASK-001 (Current)<br/>SPEC-001 brain-controller-spec.md"] --> T2["TASK-002<br/>brain.py + controller/paths, hashes, output<br/>8-schema, cross-ref, RFC 3339, SHA-256"]
    T2 --> T3["TASK-003<br/>controller/readiness, policies<br/>DAG readiness, live disk, Policy #1-#9, approvals"]
    T3 --> T4["TASK-004<br/>test_brain.py isolated adversarial suite<br/>(+ keep 114 baseline tests green)"]
    T4 --> T5["TASK-005<br/>10-part P08 lesson + independent review"]

    classDef accent stroke:#FF5C35,stroke-width:2px
    class T1,T3 accent
```

- **Mapped strictly to existing `P08.json` task IDs (`TASK-001`–`TASK-005`)** — no new approved task IDs invented.
- **Proposed optional future subtasks (NOT approved, separate from `P08` read-only gate):**
  - Installing `jsonschema` into `.venv` (`Python 3.12.16`) and updating `requirements.txt`.
  - Investigating & writing regression proof for [validate_governance.py:1255](../validators/validate_governance.py#L1255).
  - Adding state-mutating `transition` command + `controller/io_safe.py` atomic writer + optimistic concurrency checks.
  - Adding `plan`, `evidence verify`, and `review check` convenience subcommands.

---

## 26. Known Limitations and Unresolved Decisions `[UNRESOLVED]`

1. **`jsonschema` absent in `.venv` (`Python 3.12.16`):** Target runtime is Python `3.12`, so owner approval is required before installing `jsonschema` into `.venv` (currently runs on global `Python 3.10.11`).
2. **Approval-artifact schema/convention:** `ADR-*.json` exists today (`decision.schema.json`), but no dedicated experiment/release approval record type is ratified yet.
3. **Cryptographic authenticity:** Plain local JSON files cannot prove human authorship without external signing (e.g., GPG/SSH-signed commits).
4. **External enforcement limit:** Read-only `brain.py` cannot intercept direct shell commands, unlogged training runs, manual file deletions, or external billing (`Policy #9`).
5. **`validate_governance.py:1255`:** Suspected inverted conditional (`rv_verdict != "pass"`) awaiting dedicated investigation & regression proof.
6. **Historical ancestor policy (`P00`–`P05`):** Direct `historically_reported_completed` deps never satisfy verified completion automatically; transitive historical ancestors produce explicit warnings on `P08` without retroactively invalidating owner-approved `P06` / `P07` closures.
7. **Single scalar `retention_role` in `checkpoint.schema.json`:** Cannot represent both `"best"` and `"latest"` simultaneously inside one field without controller inference or a future schema revision (not amended here).
8. **Missing measured GPU-duration field in `experiment.schema.json`:** `results` records `wall_clock_minutes` but lacks dedicated `measured_gpu_minutes` / `cpu_preprocessing_minutes` fields (proposed future `v1.1.0` evolution; not modified here).
9. **Empty `.brain/models/` & `.brain/checkpoints/`:** Directories are approved by owner design direction (`2027-01-01`) but not created yet.

---

## 27. Requirements Traceability Matrix

| `P08` Requirement | Source | `SPEC-001` Section(s) |
| :--- | :--- | :--- |
| Specification & contract in `.brain/specifications/` | `P08.json` `TASK-001` | Sec. 01–28 (this document) |
| Validate all 8 JSON schemas | `P08.json` objective 1, `TASK-002` | Sec. 06.4, 10, 11 |
| Cross-file reference checks | `P08.json` objective 1, `TASK-002` | Sec. 11 |
| RFC 3339 calendar & order checks | `P08.json` `TASK-002` | Sec. 05, 12 |
| SHA-256 digest verification | `P08.json` objective 1, AC #2 | Sec. 06.4, 13 |
| DAG acyclicity, self-loops, M/O overlap | `P08.json` objective 2, `TASK-003` | Sec. 05, 14 |
| Live disk (`>=8 GiB`) & `Policy #1`–`#9` gates | `P08.json` objective 1, `TASK-003`, AC #2 | Sec. 18, 19 |
| Approval-artifact authenticity | `P08.json` objective 2 | Sec. 17 |
| Unresolved blockers in `PASS` reviews | `P08.json` AC #2 | Sec. 16, 24 |
| Zero false positives on 60 phases | `P08.json` AC #1 | Sec. 06.4, 24 |
| Deterministic valid/bypass/tamper/policy tests | `P08.json` `TASK-004`, AC #2 | Sec. 24 |
| 10-part `P08` owner lesson | `P08.json` `TASK-005` | Sec. 25 |
| Independent review (`REV-*`, zero blockers) | `P08.json` AC #3, `review_requirements` | Sec. 16, 25 |
| Missing `jsonschema` in `.venv` escalation | `P08.json` `failure_recovery` | Sec. 03, 06.5, 20, 26 |

---

## 28. Glossary

- **Canonical Git blob hash:** SHA-256 digest computed over raw bytes returned by `git show <commit>:<path>` (independent of Windows CRLF checkout conversion).
- **DAG (Directed Acyclic Graph):** Directed graph with zero cycles; phases are vertices and `u -> v` means `u` is a prerequisite of `v`.
- **Historical completion (`historically_reported_completed`):** Phase status recording a prior completion claim with `evidence_verified: false`; distinct from independently verified `completed`.
- **Kahn's algorithm:** Iterative in-degree-based topological sort running in `O(V + E)` time that also detects cycles whenever `len(order) < |V|`.
- **Read-only controller:** CLI mode that inspects, validates, and reports without modifying, creating, or deleting any repository file.
- **RFC 3339:** Strict Internet timestamp profile of ISO 8601 requiring a valid calendar date, time, and explicit timezone offset (`Z` or `±HH:MM`).
- **SHA-256:** Cryptographic 256-bit digest represented as 64 lowercase hexadecimal characters (`^[0-9a-f]{64}$`).
