# MARCUS-1 Phase `P06` Pre-Closure Audit Report

**Phase:** `P06` — Research Governance, Hygiene, Schemas & Roadmap (`CORE`)  
**Prepared Under:** `TASK-007-R3` / `R4` (committed at `bdf381c`) · Independent review recorded under `TASK-007-R6`  
**Audited Revision:** `bdf381c` (`bdf381cf660a2cd8d4c98d96b6792b7e9e263265`) on `research/brain-foundation` *(historical baseline: `cbb0ad7`)*  
**Audit Date:** `2027-01-01`  
**Phase Status:** **`completed` — INDEPENDENT TECHNICAL REVIEW `PASS` (`REV-001`); OWNER-APPROVED `P06` CLOSURE (`2027-01-01`)**  
**Prepared By:** Implementation / Evidence-Preparation Agent (Antigravity) · **Independent Technical Reviewer:** ChatGPT Codex (`separate_agent`) · **Closure Approved By:** Aditya Kumar Sharma (project owner, `2027-01-01`)

> **Closure & Authority Notice:** External independent technical reviewer **ChatGPT Codex** issued verdict **`pass`** in [REV-001.json](REV-001.json) supported by verified primary completion evidence [EV-004.json](../evidence/EV-004.json) at commit `bdf381cf660a2cd8d4c98d96b6792b7e9e263265`. Project owner **Aditya Kumar Sharma** explicitly approved **`P06` closure** on **`2027-01-01`** (`completed_at: "2027-01-01T13:23:14+05:30"`). Antigravity did **not** independently review its own implementation. Closing `P06` does **not** authorize `P07`, `P08`, training (`Policy #7`), public releases (`Policy #8`), financial expenditure (`Policy #9`), package installs, or dataset downloads. Historical records `EV-001`–`EV-003` remain preserved unmodified as `verification_status: "recorded"` for `cbb0ad7`.

---

## 1. Commit History Inspected (`cc42408`–`cbb0ad7`)

All 13 commits from initial repository creation through `cbb0ad7` were verified via `git cat-file -t` (see [.brain/evidence/P06-ARTIFACT-MANIFEST.md](../evidence/P06-ARTIFACT-MANIFEST.md) for full 40-char SHAs and 20 artifact SHA-256 digests):

- `cc42408` — Initial commit (baseline)
- `e287ffc` — `requirements.txt` (`main` baseline, Python 3.12 / CUDA 13.2)
- `5c88169` — `TASK-001`–`001-R3`: Founding governance `v1.0.0` (9 ratified policies, attribution corrected)
- `e9203a5` — `TASK-002`–`002-R1`: Root `.gitignore` ML hygiene rules (`93/93` checks after precedence fix)
- `13d88d7` — `TASK-003`–`003-R1`: Root `AGENTS.md` + non-circular context sync
- `d1f9767` — `TASK-004`–`004-R1`: 8 Draft 2020-12 JSON schemas + experiment authorization hardening
- `09d3c79` — `TASK-005A`: 60-phase dependency-driven `.brain/ROADMAP.md`
- `7f13c54` — `TASK-005B`–`005B-R1`: `phase.schema.json` `v1.1.0` + structural RFC 3339 timestamp hardening
- `352f3c5` — `TASK-005C`: 60 machine-readable phase records (`.brain/phases/P00.json`–`P59.json`)
- `86ba715` — `TASK-005D`: Governance roadmap reconciliation (`TASK-006`, `TASK-007` restored; `brain.py` scoped to `P08`)
- `8bc1fae` — `TASK-006`: 8 reusable research record templates + contributor guide (`.brain/templates/`)
- `1accf07` — `TASK-007`–`007-R1`: Static governance validator (`validate_governance.py`), 83 regression tests, evidence association & verified-evidence enforcement
- `cbb0ad7` — `TASK-007-R2`: Git review revision integrity (`verify_git_commit`, `MISSING_REVIEW_GIT_COMMIT`, 93 regression tests)

---

## 2. Historical Corrections Documented

All seven major review-driven corrections discovered and resolved during `P06`:

1. **Approval attribution correction (`TASK-001-R3`, `5c88169`):** Narrowed `[APPROVED RULE]` strictly to the nine owner-ratified policies (`Policy #1`–`Policy #9`); separated `[APPROVED REQUIREMENT]` owner-chartered objectives from `[PROPOSED]` agent-authored governance procedures so no unapproved rules implied owner consent.
2. **Repository ignore-rule precedence (`TASK-002-R1`, `e9203a5`):** Removed overly broad negations (`!/data/manifests/**`, `!/data/scripts/**`) that overrode protection rules for `.env` and `*.pt` inside nested directories (`93/93` `git check-ignore` checks passed).
3. **Experiment authorization constraints (`TASK-004-R1`, `d1f9767`):** Hardened `experiment.schema.json` so main pretraining entering `running`/`completed` requires a non-null, non-blank `owner_approval_ref` (cannot be bypassed by an ordinary bounded plan), and non-main runs `>15 min` GPU or `>1 GiB` writes require either owner approval or a bounded plan reference.
4. **Phase timestamp validation (`TASK-005B-R1`, `7f13c54`):** Added structural RFC 3339 regex alongside `format: "date-time"` in `phase.schema.json` after confirming global `jsonschema 4.26.0` lacks the `'date-time'` format plugin; `validate_governance.py` adds full calendar and chronological checks across all record types.
5. **Evidence association validation (`TASK-007-R1`, `1accf07`):** Added `_is_evidence_associated_with_phase()` so completed phases and their reviews cannot claim unrelated evidence (e.g., `P59` evidence claimed by `P07`). Accepts direct `phase_id` (including shared multi-phase refs), valid linked `EXP-*` with matching `phase_id`, or unique unambiguous `TASK-*`.
6. **Verified evidence enforcement (`TASK-007-R1`, `1accf07`):** Replaced denylist logic with strict `verification_status == "verified"` allowlist for completion proof and passing reviews, rejecting `draft`, `recorded`, `disputed`, and `invalidated` while preserving `recorded`/`draft` records on incomplete phases.
7. **Git review revision integrity (`TASK-007-R2`, `cbb0ad7`):** Added `verify_git_commit()` enforcing that `reviewed_revision.git_commit` on operational reviews uniquely resolves to a real Git `commit` object (`MISSING_REVIEW_GIT_COMMIT`), rejecting all-zero placeholder hashes, nonexistent SHAs, ambiguous short hashes, and non-commit objects (`blob`/`tree`/`tag`).

---

## 3. Implementation-Agent Testing vs Independent Verification

| Activity | Executor | Record Status | Satisfies Independent Review Gate? |
| :--- | :--- | :--- | :---: |
| Live static validator (`--verbose`, `--json`) | Implementation agent (`cbb0ad7`) | `EV-001` (`recorded`, exit `0`, `7/7`) | **No** — must be re-verified independently |
| Complete 93-test isolated regression suite (pre-`R3` snapshot) | Implementation agent (`cbb0ad7`) | `EV-002` (`recorded`, exit `0`, `144.169s`) | **No** — must be re-verified independently |
| Independent post-`R3` audit (prior to `R4` fixture repair) | Independent reviewer | `7/7` validator PASS; **`80/93` tests PASS (`13` failures, `157.601s`)** | **Historical defect record preserved** — fixed in `TASK-007-R4` |
| Commit lineage, canonical Git blob SHA-256 manifest, `P00`–`P05` check | Implementation agent (`cbb0ad7` blobs; repaired in `R4`) | `EV-003` (`recorded`, exit `0`, `20/20` paths) | **No** — must be re-verified independently |
| Formal independent review (`REV-001.json`) | **ChatGPT Codex** (external independent reviewer) at `bdf381c` | **`EV-004` (`verified`, `107/107` OK in `237.840s`, `7/7` validator PASS in `2.1282s`) + `REV-001` (`pass`)** | **Yes** — satisfies independent technical review gate |
| Owner close-out approval | Project owner (Aditya Kumar Sharma) | **Approved `2027-01-01` — `Approve P06 closure`** | **Yes** — closes `P06` only |

---

## 4. `P00`–`P05` Historical Completion Status

Verified directly from `.brain/phases/P00.json`–`P05.json`:

- All six phases remain **`status = "historically_reported_completed"`** with **`historical_completion.evidence_verified = false`** and **`evidence_ids = []`**.
- None of them is represented as independently verified completion.

---

## 5. Observed Non-Blocking Limitations & Gaps

1. **Missing `jsonschema` in project `.venv`:** `.venv` (`Python 3.12.16`) does not have `jsonschema` installed; validator ran on global `Python 3.10.11` (`jsonschema 4.26.0`). Direct Python 3.12 runtime execution of the validator has **not** been tested yet.
2. **Schema `date-time` regex coverage:** Only `phase.schema.json` pairs `format: "date-time"` with a structural RFC 3339 regex; `experiment`, `evidence`, `review`, `decision`, and `checkpoint` schemas rely on `format: "date-time"` alone (compensated inside `validate_governance.py`).
3. **Pre-existing doc staleness:** `ROADMAP.md` Sec. 6 still describes pre-`TASK-005B` `phase.schema.json` gaps (not modified in `TASK-007-R3` — out of scope). `START-HERE.md` Sec. 2.1 / Sec. 3 still refer to the original 19 scaffold directories (total is now 20 with `.brain/templates/`).
4. **Static vs runtime scope:** `validate_governance.py` verifies files, schemas, DAG invariants, references, and Git commit objects statically. Live `C: >= 8 GiB` checks, GPU/disk budget enforcement, cryptographic approval authenticity, and run orchestration remain strictly **`P08` `brain.py`** responsibilities.
5. **No schema incompatibility found:** `EV-001.json`–`EV-003.json` validate cleanly against `evidence.schema.json` `v1.0.0`, and `P06.json` (`status: "in_review"`, `evidence_ids: ["EV-001", "EV-002", "EV-003"]`) validates cleanly against `phase.schema.json` `v1.1.0`.

---

## 6. Remaining Unresolved Decisions & `P06` Closure Conditions

- **Unresolved Decisions Preserved:** `UD-001`–`UD-014` remain open as tracked in `.brain/PROJECT.md` Sec. 12.2 (`UD-010` pending `P06` review + `P08` runtime controller; `UD-013` fine-grained disposable cleanup automation still `[PROPOSED]`).
- **`P06` Closure Conditions in `P06.json` (all 5 met):**
  1. `TASK-005D` reconciliation committed and verified — **`met: true`** (`86ba715`).
  2. `TASK-006` reusable research record templates created and validated — **`met: true`** (`8bc1fae`).
  3. `TASK-007` static governance validation and independent review passed (distinct from `P08` runtime `brain.py`) — **`met: true`** (`REV-001` / `EV-004`, ChatGPT Codex at `bdf381c`).
  4. Independent `P06` review passed — **`met: true`** (`REV-001`, `verdict: "pass"`).
  5. Owner closes `P06` — **`met: true`** (Aditya Kumar Sharma, `2027-01-01`, `Approve P06 closure`).

---

## 7. Recommended Independent Review Procedure

1. **Inspect clean diff & commit state:** `git status -sb; git log --oneline -n 15; git diff` (confirm no unintended edits to validator logic, schemas, or `P00`–`P05`/`P07`–`P59`).
2. **Re-run static governance validator independently:**
   ```powershell
   python .brain/validators/validate_governance.py --verbose
   python .brain/validators/validate_governance.py --json
   ```
3. **Re-run isolated regression suite independently (`99` tests after `TASK-007-R4`):**
   ```powershell
   python -m unittest discover -s .brain/validators -p "test_*.py" -v
   ```
4. **Spot-check canonical Git blob SHA-256 hashes (NOT CRLF working-tree bytes):**
   ```powershell
   python -c "import hashlib, subprocess; b=subprocess.check_output(['git','show','cbb0ad7:<path>']); print(len(b), hashlib.sha256(b).hexdigest())"
   ```
   Compare against `.brain/evidence/P06-ARTIFACT-MANIFEST.md` and `EV-001.json`–`EV-003.json`. *(Do not confuse uncommitted `TASK-007-R3`/`R4` working-tree files with committed `cbb0ad7` blobs.)*
5. **Only after independent checks pass:** Promote `EV-001`–`EV-003` to `verification_status: "verified"` (with real `verified_by` and `verified_at`), create an independent `.brain/reviews/REV-001.json` citing the real reviewed commit SHA and `supporting_evidence_ids: ["EV-001", "EV-002", "EV-003"]`, and request explicit owner approval to close `P06`.
