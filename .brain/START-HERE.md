# MARCUS-1 — Start Here (Agent & Contributor Onboarding)

**Document ID:** `GOV-003`  
**Version:** `1.0.0`  
**Status:** `ACTIVE — RATIFIED BY PROJECT OWNER`  
**Ratification Date:** `2027-01-01`  
**Phase / Task:** `P08` (`Brain Controller & Record Validator (brain.py)` — **`active`**) / `TASK-001` (`SPEC-001` `v1.0.0`, `49d293f`) completed; dev deps (`9059287`); `TASK-002` **completed** (`568f490`; static validator `v1.0.1`, controller foundation `0.1.0`); `TASK-003`–`TASK-005` `planned`<br>
**Repository:** `https://github.com/adishxm/MARCUS-1`  
**Branch:** `research/brain-controller` (tracks `origin/research/brain-controller` — verify live)<br>
**Date Established:** 2027-01-01  

> **Ratification & Scope Notice:** Ratification on `2027-01-01` (`v1.0.0`, committed in `5c88169`) applies **strictly to the nine explicitly approved governance policies** (`Policy #1`–`Policy #9` in `CONSTITUTION.md`) and **independently established owner requirements** (`[APPROVED REQUIREMENT]`). Additional agent-authored governance procedures/checklists, unresolved research decisions (`UD-001`–`UD-014`), candidate architectures, dataset choices, and experimental hypotheses remain **`[PROPOSED]`** or **`[UNRESOLVED]`**. Ratification does **not** authorize training, publication, expenditure, destructive cleanup, package installation, dataset downloads, or unrelated implementation tasks.  

Welcome to **MARCUS-1**. `AGENTS.md` is the **initial agent entry point** and routes you here; read this guide once per session (do not loop back to `AGENTS.md`).

> **Anti-Hallucination Notice:** Do **not** assume any planned script, test suite, controller CLI, validator, dataset, or model file exists unless you verify it directly on disk.

---

## 1. Non-Circular Reading Order & State Taxonomy

### 1.1 Reading Order (One-Way DAG)

1. **`AGENTS.md`** *(initial entry point — already read if routed here; do not re-read in a loop)*.
2. **`.brain/START-HERE.md`** (this file) — onboarding, state taxonomy, directory map, workflow, and recovery rules.
3. **Live state check** *(always run dynamically before acting or resuming interrupted work)*:
   ```powershell
   git status -sb; git branch -vv; git log --oneline -n 10; Get-PSDrive C
   ```
   *(Run `nvidia-smi` if the task touches CUDA.)*
4. **Task-scoped docs only** (per `AGENTS.md` Sec. 2): `.brain/CONSTITUTION.md`, `.brain/PROJECT.md`, `README.md`, `requirements.txt`, `.gitignore`, and only the relevant `.brain/` subdirectories **if populated** (inspect dynamically — do not assume empty or populated).

### 1.2 Five Categories of Project Information

To keep context small and prevent stale facts from masquerading as live truth, keep these five categories strictly separate:

| Category | Meaning | Examples | Durability |
| :--- | :--- | :--- | :--- |
| **Persistent project knowledge** | Stable charter, ratified policies, core objectives, methodology, and environment traps. | `CONSTITUTION.md`, `PROJECT.md`, `AGENTS.md`, `START-HERE.md` | Changes only via explicit task/amendment. |
| **Historical evidence** | Dated point-in-time records, verified milestone commits, and past measurements. | Commits `cc42408`–`bdf381c`; `2027-01-01` hardware/disk measurements; `EV-001`–`EV-003` (`recorded`), `EV-004` (`verified`), `REV-001` (`pass`) | Immutable snapshot; never presented as live telemetry. |
| **Live repository state** | Volatile runtime/repo facts that change across sessions. | Current `HEAD`, `git status`, free disk (`C:`), free VRAM, populated vs empty `.brain/*/` dirs | **Never** treat docs as authoritative — inspect live. |
| **Pending tasks** | Drafted or planned work not yet committed/closed. | `P08 / TASK-003`–`TASK-005` (full `brain.py` CLI & remaining runtime gates, 10-part lesson, final `P08` review); `P09`–`P59` remain `planned` | Cleared once committed/verified. |
| **Proposed future capabilities** | Unbuilt code, tools, datasets, architectures, schemas, and open decisions. | `src/`, tests, controller CLI, tokenizer, models, `UD-001`–`UD-014` | `[PROPOSED]` / `[FUTURE]` until verified on disk. |

---

## 2. Repository Navigation

### 2.1 Repository Structure Overview *(Structural Map — Verify Live Contents)*

```text
MARCUS-1/
├── .brain/                     # Research governance & memory root
│   ├── CONSTITUTION.md         # [ACTIVE v1.0.0 — 9 policies ratified; commit 5c88169]
│   ├── PROJECT.md              # [ACTIVE v1.0.0 — charter & UD-001..014; synced TASK-002E]
│   ├── ROADMAP.md              # [60-phase DAG roadmap; commit 09d3c79, synced TASK-002E]
│   ├── START-HERE.md           # [ACTIVE v1.0.0 — onboarding & workflow; synced TASK-002E]
│   ├── controller/             # [Foundation v0.1.0: __init__.py, paths.py, schema_loading.py, cross_refs.py]
│   ├── specifications/         # [Frozen SPEC-001 v1.0.0: brain-controller-spec.md]
│   ├── validators/             # [Static governance validator v1.0.1 + 156 regression tests]
│   └── <other subdirectories>/ # Listed in Sec. 3 — inspect live (schemas/, templates/, phases/, decisions/, evidence/, reviews/ populated)
├── .git/                       # Git history (inspect live HEAD with git log)
├── .venv/                      # Gitignored project Python env (historical: 3.26 GiB; includes jsonschema 4.26.0)
├── .gitignore                  # Python + ML research hygiene rules (commit e9203a5)
├── AGENTS.md                   # Initial agent entry point (commit 13d88d7)
├── LICENSE                     # Official Apache License 2.0 (commit 4cebb06)
├── pyproject.toml              # Minimal PEP 517/518/621/639 metadata spec (commit 62868da; no src/ yet)
├── README.md                   # Project homepage with adaptive SVG wordmarks
├── requirements-dev.txt        # Approved dev dependency (jsonschema[format]==4.26.0, commit 9059287)
└── requirements.txt            # 38 pinned runtime packages (CUDA 13.2 / PyTorch 2.16.0+cu132)
```

### 2.2 Proposed Future Capabilities *(Not Present at `2027-01-01` Baseline — Verify Live)*

Do **not** assume any of the following exist unless verified directly on disk:
- `src/`, `marcus/`, `models/`, `tokenizer/`, `training/`, `eval/`, `scripts/`, `tests/`, `configs/`, `data/`, `checkpoints/`, `runs/`
- `Makefile`, CI workflows (`.github/`) *(note: `LICENSE` added in `4cebb06` and `pyproject.toml` metadata spec added in `62868da`, while `src/marcus/` and installability remain deferred)*
- Full `brain.py` CLI (runtime policy gates, DAG readiness, SHA-256 verification, approval-artifact checks — static validator `v1.0.1` and `.brain/controller/` foundation `0.1.0` *do* exist).

### 2.3 Critical Environment Trap (Windows PowerShell 5.1)

- Running plain `python` hits **system Python `3.10.11`**, **NOT** the project environment.
- Always invoke the project interpreter explicitly:
  ```powershell
  .\.venv\Scripts\python.exe --version
  ```
  Expected output (verified `2027-01-01`): `Python 3.12.16` with `torch 2.16.0+cu132`, CUDA `13.2`, `numpy 2.6.0`, `huggingface_hub 2.9.0`.
- Remember Windows PowerShell 5.1 syntax: chain sequential commands with `;` (not `&&` / `||`), and use PowerShell cmdlets instead of POSIX-only flags.

---

## 3. Explanation of All 19 Existing `.brain/` Directories

All 19 directories exist as part of the repository scaffold (`0` files at initial `2027-01-01` baseline — **inspect live** rather than assuming they remain empty). They separate *truth*, *specs*, *claims*, *failures*, and *education*:

| # | Directory | Purpose & What Belongs Here | Typical Writer | Lifecycle / Mutability |
| :--- | :--- | :--- | :--- | :--- |
| 1 | `.brain/agents/` | Role definitions, authority boundaries, system prompts, and operating charters for specialized research/review/coding agents. | Owner / Governance tasks | Versioned; updated via review. |
| 2 | `.brain/benchmarks/` | Hardware throughput/VRAM benchmark specs & results, plus model evaluation benchmark definitions, fixed prompt suites, and contamination rules. | Benchmark & eval tasks | Specs frozen before eval; results append-only. |
| 3 | `.brain/contracts/` | Explicit module/interface contracts (e.g., tokenizer I/O, tensor shapes, checkpoint format, trainer-to-evaluator interface) that implementations must satisfy. | Spec / Architecture tasks | Frozen per version; breaking changes require ADR. |
| 4 | `.brain/datasets/` | Dataset provenance cards, SPDX license verifications, split manifests, SHA-256 checksums, and contamination audit records (metadata only — **no raw datasets**). | Data governance tasks | Append-only per dataset revision. |
| 5 | `.brain/decisions/` | Architecture & Research Decision Records (ADRs): context, options considered, decision, rationale, tradeoffs, consequences, and owner approval. | Owner / Approved proposals | Immutable once accepted; supersede with new ADR. |
| 6 | `.brain/evidence/` | Raw/summarized verification proof supporting claims: command outputs, test reports, hardware checks, checksums, plots/tables metadata, and audit outputs. | Executing / verifying agents | Immutable append-only audit trail. |
| 7 | `.brain/experiments/` | **Permanently preserved** experiment records: config, commit SHA, seed, hypothesis link, dataset/environment manifest, runtime, VRAM, metrics, conclusions, reproduction instructions, artifact hashes, and status (`completed` / `aborted` / `failed`). | Experiment execution | **Permanent** per run ID; never overwrite old runs. |
| 8 | `.brain/failures/` | **Permanently preserved** post-mortems for failed runs, OOMs, NaN losses, pipeline bugs, invalidated metrics, and disproved assumptions — with root cause, fix, and reproduction context. | Any agent discovering a failure | **Permanent — never delete.** |
| 9 | `.brain/hypotheses/` | **Permanently preserved** pre-registered, falsifiable scientific hypotheses written *before* running ablations or experiments (prediction, metric, baseline control, pass/fail criteria). | Research planning tasks | **Permanent**; append outcome link later. |
| 10 | `.brain/knowledge/` | Curated technical reference notes verified for MARCUS-1 (e.g., Ada Lovelace bf16 notes, Windows PyTorch quirks, Hinglish linguistics, tokenizer edge cases). | Research / engineering tasks | Living curated reference. |
| 11 | `.brain/lessons/` | Mandatory **10-part** phase-by-phase educational lessons for the owner (see `CONSTITUTION.md` Section 15.2): basic/technical explanations, analogy, math, C/DSA link, Python walkthrough, manual exercise, verification experiment, failure analysis, and concept links. | Phase-close tasks | Append-only per phase/topic. |
| 12 | `.brain/papers/` | Structured notes and reading summaries of cited research papers (e.g., Attention, RoPE, SwiGLU, RMSNorm, GQA, Chinchilla, BPE) with relevance to MARCUS-1. | Literature research tasks | Append-only per paper. |
| 13 | `.brain/phases/` | Phase plans, task lists, entry/exit gates, progress logs, and status dashboards (e.g., `P06` governance, future data/tokenizer/model/training phases). | Planning & handoff tasks | Updated at phase transitions. |
| 14 | `.brain/release/` | Release checklists, Hugging Face upload manifests, synchronized model cards, checksum lists, and owner publication sign-offs. | Release & verification tasks | Frozen per released tag/model version. |
| 15 | `.brain/research/` | Exploratory research memos, problem framings, literature syntheses, dataset surveys, and open-ended investigations prior to formal hypotheses or ADRs. | Research agents | Drafts allowed; cite sources clearly. |
| 16 | `.brain/reviews/` | Independent review reports (owner or separate reviewer agent): exact commit SHA reviewed, evidence checked, severity-ranked findings, and verdict. | Independent reviewers | Immutable per review pass. |
| 17 | `.brain/schemas/` | Formal schemas (JSON Schema / YAML / Markdown templates) defining required fields for records in `.brain/` and config files. *(See `UD-010` — not yet created.)* | Governance tasks | Versioned explicitly. |
| 18 | `.brain/specifications/` | Detailed pre-implementation specifications (behavior, edge cases, invariants, tensor shapes, resource bounds, acceptance criteria) written before code. | Spec-driven dev tasks | Approved before implementation; updated with rationale. |
| 19 | `.brain/validators/` | Documentation, specs, and eventually automated checks/scripts for validating `.brain/` records, manifests, configs, and governance rules. *(None exist yet.)* | Tooling / governance tasks | Versioned and tested like source code. |

---

## 4. Development Workflow

MARCUS-1 combines **specification-driven development**, **test-driven development (TDD)**, and **human-supervised execution**:

1. **Confirm Scope & Authority:** Verify the exact phase, task ID, allowed files, and whether the action requires explicit approval (package install, dataset download, destructive cleanup, financial expenditure, main pretraining, public model release/publication, or exceeding the ratified **`15-minute` GPU / `1 GiB` write** autonomous limits outside an approved Bounded Experiment Plan — see `CONSTITUTION.md` Section 14.2).
2. **Inspect First:** Read relevant `.brain/` files, existing source code, and live repo/hardware state. Check disk space on `C:` (ratified **`8 GiB` free storage reserve**) before writing large artifacts.
3. **Specify Before Coding:** For new code modules, write/update the spec and contract in `.brain/specifications/` and `.brain/contracts/` (shape invariants, dtypes, edge cases, C/DSA mental model if helpful).
4. **Tests First (TDD):** Write small, deterministic unit tests before or alongside implementation covering shapes, edge cases, causal masking (no future-token leak!), random init determinism, gradient flow, and failure modes.
5. **Minimal, Clean Implementation:** Write readable, typed Python compatible with `Python 3.12.16` and `PyTorch 2.16.0+cu132`. Favor clarity over clever abstractions so the owner can learn directly from the code.
6. **Verify Before Declaring Done:** Run tests using `.\.venv\Scripts\python.exe`, inspect diffs (`git status`, `git diff`), and record real outputs in `.brain/evidence/`. Never claim a test passed without running it.
7. **Update Knowledge & Education:** At major phase boundaries, write the mandatory **10-part owner lesson** in `.brain/lessons/` (`CONSTITUTION.md` Section 15.2) and request independent review in `.brain/reviews/`.
8. **Respect Git Boundaries:** Never commit, push, rebase, or alter `.brain/CONSTITUTION.md` unless explicitly authorized by the task/owner.

---

## 5. Research Workflow

Every scientific claim follows **hypothesis-driven, reproducible experimentation**:

```text
Research Memo (.brain/research/, .brain/papers/)
   └─> Pre-Registered Hypothesis (.brain/hypotheses/)   [criteria set BEFORE running]
          └─> Spec / Config + Dataset Provenance Check (.brain/datasets/, .brain/contracts/)
                 └─> Contamination & Split Isolation Audit
                        └─> Fast Pilot / Smoke Run (Pico/Nano, OOM & loss-decrease check)
                               └─> [Owner Approval Gate OR Approved Bounded Experiment Plan]
                                      └─> Experiment Run (.brain/experiments/)
                                             ├─> Success / Negative Result ─> Permanent Records + Evidence (.brain/evidence/)
                                             └─> Crash / Bug / Invalidated ─> Permanent Failure Record (.brain/failures/)
                                                    └─> Independent Review (.brain/reviews/)
                                                           └─> ADR (.brain/decisions/) + 10-Part Lesson (.brain/lessons/)
```

Key rules:
- **Compare against a reproducible baseline** and change one variable at a time during ablations whenever feasible.
- **Scientific evaluation rules (`CONSTITUTION.md` Section 4.4):** use token-level perplexity *only* with compatible tokenization and evaluation conditions; use **bits per byte (BPB)** on identical held-out raw text when comparing different tokenizers; keep final test data strictly isolated from hyperparameter tuning; never equate model size alone with quality; evaluate throughput and quality under documented compute budgets.
- **Bounded autonomy (`[APPROVED RULE — Policy #4]`):** Inside an owner-approved Bounded Experiment Plan (`CONSTITUTION.md` Section 14.2), execute in-budget runs without repeatedly asking approval; `[PROPOSED]` operational logging tracks cumulative GPU time, disk usage, attempt count, permitted config changes, metrics, and early-stop rules.
- **Permanent records vs disposable artifacts:** Always preserve hypotheses, configs, manifests, metrics, failures, conclusions, reproduction steps, and hashes; never delete existing artifacts without authorization.
- **Pre-register stop/abort conditions** (NaN loss, divergence, VRAM spike, thermal throttling, max wall-clock).
- **Never discard negative results.**

---

## 6. Evidence Requirements

A claim is **unverified** unless backed by concrete evidence matching its impact:

| Claim Type | Minimum Required Evidence |
| :--- | :--- |
| File / environment observation | Exact command run, timestamp, and verbatim relevant output (or path + summary). |
| Code correctness | Test command using `.\.venv\Scripts\python.exe`, pass/fail counts, commit SHA, and edge cases covered. |
| Hardware benchmark | GPU/driver/RAM/power state, PyTorch/CUDA versions, precision, shapes/batch size, warmup steps, measured tokens/sec, peak VRAM (`max_memory_allocated` & `reserved`). |
| Dataset readiness | Source URL, revision, SPDX license proof, raw/processed size, split method, dedup & contamination check output, SHA-256 manifest. |
| Training run | Clean commit SHA, full config, seed, dataset/tokenizer SHA-256, wall-clock duration, loss curve summary/logs, checkpoint checksum, final disk space remaining. |
| Evaluation score | Frozen model SHA-256, isolated test manifest (no HP tuning leak), contamination audit, reproducible baseline reference, documented compute budget, compatible-tokenizer PPL *or* raw-text **BPB** across different tokenizers, exact decoding settings, sample failures alongside successes. |

---

## 7. Agent Handoff Procedure

Every agent finishing a task (or pausing at a blocker) must leave a concise, factual handoff in its final response (and in `.brain/phases/` when phase tracking files are introduced) containing:

1. **Task & Status:** Phase, Task ID, and honest completion status (`COMPLETE`, `PARTIAL`, `BLOCKED`).
2. **Inspection Findings:** Key facts verified on disk/git/environment (especially surprises or traps).
3. **Files Created / Modified / Deleted:** Exact paths (and confirm zero unintended edits).
4. **Summary of Changes:** Concise explanation of each artifact.
5. **Verification Performed:** Exact checks/commands executed and their real results — plus what was **NOT** checked.
6. **Assumptions & Unresolved Decisions:** Clearly separated from verified facts; reference `UD-xxx` IDs if applicable.
7. **Git & Resource State:** Branch, `git status`, uncommitted files, free disk space on `C:` (if heavy work occurred), and whether any background process is running.
8. **Recommended Next Task:** One concrete, scoped, dependency-ready next step (with any required owner approval noted).

---

## 8. Rules for Continuing Interrupted Work

If a session crashes, times out, hits a power loss, or stops mid-task, the resuming agent must **never** blindly re-run or delete files:

1. **Stop & Assess State First:** Run `git status -sb`, `git diff`, and `git log --oneline -n 5`. Check for untracked, half-written, or temp files.
2. **Check Live Processes & Resources:** Confirm no orphaned Python/CUDA training process is still running, check GPU memory (`nvidia-smi`), and recheck free disk space on `C:`.
3. **Inspect Latest Records & Logs:** Read the most recent logs, `.brain/experiments/`, `.brain/failures/`, and `.brain/phases/` entries (once populated) to determine the exact last *verified* step.
4. **Verify Artifact Integrity:** Before resuming from any checkpoint or tokenized shard, verify file readability, non-zero size, expected metadata (step, optimizer state, seed, config hash), and checksum if available. Treat truncated/corrupt files as damaged — log in `.brain/failures/` before replacing.
5. **Ask Before Destructive Cleanup or Re-launch:** Do not delete existing artifacts without explicit authorization, and do not restart a run exceeding the ratified autonomous limits (**`15 minutes` GPU / `1 GiB` write**) unless covered by remaining budget in an approved Bounded Experiment Plan or explicit owner approval.
6. **Document the Interruption:** Append the cause (e.g., power cut, OOM, crash, session limit), step lost, and recovery path to the experiment/failure record so research timing remains honest.

---

## 9. Governance Milestone Log & Task Status *(Check Live Git for Current `HEAD`)*

> **Volatile State Notice:** Do **not** rely on this section for live `HEAD`, uncommitted changes, free disk space, or directory emptiness. Always run `git status -sb; git branch -vv; git log --oneline -n 10; Get-PSDrive C`.

### 9.1 Historical Evidence — Verified Milestone Commits
- `cc42408` (`2027-01-01`) — Initial commit (`.gitignore`, minimal `README.md`).
- `e287ffc` (`2027-01-01`) — `chore: record MARCUS-1 Python 3.12 and CUDA 13.2 dependencies` (`requirements.txt`; `main` / `origin/main` baseline).
- `5c88169` (`2027-01-01`) — **`P06 / TASK-001`–`001-R3` Governance Foundation (`COMPLETED`):** `CONSTITUTION.md`, `PROJECT.md`, `START-HERE.md` (`v1.0.0`, 9 policies ratified, attribution corrected).
- `e9203a5` (`2027-01-01`) — **`P06 / TASK-002`–`002-R1` Repository Hygiene (`COMPLETED`):** Extended root `.gitignore` (`93/93` `git check-ignore` checks passed after `002-R1` fix).
- `13d88d7` (`2027-01-01`) — **`P06 / TASK-003`–`003-R1` Agent Operating Instructions (`COMPLETED`):** Created `AGENTS.md` and synchronized context.
- `d1f9767` (`2027-01-01`) — **`P06 / TASK-004`–`004-R1` Research Schemas (`COMPLETED`):** Created 8 Draft 2020-12 schemas and hardened experiment authorization.
- `09d3c79` (`2027-01-01`) — **`P06 / TASK-005A` Master Roadmap (`COMPLETED`):** Established 60-phase dependency-driven `.brain/ROADMAP.md`.
- `7f13c54` (`2027-01-01`) — **`P06 / TASK-005B`–`005B-R1` Phase Schema v1.1.0 (`COMPLETED`):** Added roadmap fields, unmeasured resource support, historical completion, and RFC 3339 timestamp validation.
- `352f3c5` (`2027-01-01`) — **`P06 / TASK-005C` Machine-Readable Phase Records (`COMPLETED`):** Created 60 validated JSON records (`.brain/phases/P00.json`–`P59.json`).
- `86ba715` (`2027-01-01`) — **`P06 / TASK-005D` Governance Roadmap Reconciliation (`COMPLETED`):** Reconciled `P06.json`, `ROADMAP.md`, `START-HERE.md`, and `PROJECT.md`.
- `8bc1fae` (`2027-01-01`) — **`P06 / TASK-006` Research Record Templates (`COMPLETED`):** Added 8 schema-aligned templates and contributor guide in `.brain/templates/`.
- `1accf07` (`2027-01-01`) — **`P06 / TASK-007`–`007-R1` Static Governance Validator (`IMPLEMENTED`):** Added read-only validator (`.brain/validators/validate_governance.py`), 83 regression tests, evidence association, and verified-evidence enforcement.
- `cbb0ad7` (`2027-01-01`) — **`P06 / TASK-007-R2` Review Revision Integrity (`IMPLEMENTED`):** Enforced real Git commit verification for `reviewed_revision.git_commit` (`MISSING_REVIEW_GIT_COMMIT`) and expanded regression suite to 93 tests.
- `bdf381c` (`2027-01-01`) — **`P06 / TASK-007-R3`–`R5` Evidence, Canonical Hashes & Git Fixture Isolation (`REVIEWED PASS`):** Reconciled `EV-001`–`EV-003` (`recorded`), `P06-ARTIFACT-MANIFEST.md`, `P06-AUDIT.md`, canonical Git blob hashes, and deterministic Git fixture isolation (`107` tests). Independently verified by **ChatGPT Codex** (`REV-001`, `EV-004`).
- `40652e5` (`2027-01-01`) — **`P06` Formal Closure (`COMPLETED`):** Closed `P06` with owner approval (`Aditya Kumar Sharma`), `REV-001` (`pass`), and verified `EV-004`.
- `05ed548` (`2027-01-01`) — **Merge PR #1 (`main` & `research/repository-foundation` baseline):** Merged `P06` Governance Foundation.
- `f8652cc` (`2027-01-01`) — **`P07 / TASK-001` Licensing ADR (`COMPLETED`):** Accepted `ADR-001` (`Apache-2.0` for original code, training engine, and `.brain/` framework; model weights deferred pending `UD-002`).
- `fb007e8` (`2027-01-01`) — **`P07 / TASK-002` Architecture ADR (`COMPLETED`):** Accepted `ADR-002` (resolving `UD-011` with hybrid modular research architecture under `src/marcus/`).
- `4cebb06` (`2027-01-01`) — **`P07 / TASK-003A` Official Root License (`COMPLETED`):** Added verbatim official `Apache-2.0` `LICENSE` and synchronized `P07` governance records.
- `8f5b879` (`2027-01-01`) — **`P07 / TASK-003B` README & Visual Identity (`COMPLETED`):** Replaced placeholder `README.md`, integrated adaptive SVG wordmarks (`docs/assets/marcus-1-{dark,light}.svg`).
- `9514699` (`2027-01-01`) — **`P07 / TASK-003` Diagram Correction (`COMPLETED`):** Refined Proposed Architecture Mermaid diagram to vertical `flowchart TD` layout.
- `62868da` (`2027-01-01`) — **`P07 / TASK-004A` Packaging Specification (`COMPLETED`):** Added minimal PEP 517/518/621/639 `pyproject.toml` (`marcus-1` / `src/marcus`, `dependencies = []`, `namespaces = false`); `src/marcus/` and installability remain deferred.
- `61151b1` (`2027-01-01`) — **`P07 / TASK-004B` Licensing Gate Clarification (`COMPLETED`):** Reconciled `P07` / `P18` licensing gate and documentation (owner-authorized for clarification only); independently reviewed by ChatGPT Codex in `REV-002` (`pass`) / `EV-005` (`verified`).
- `65d6740` (`2027-01-01`) — **`P07 / TASK-004C` Independent Review Recording (`COMPLETED`):** Recorded `EV-005.json`, `REV-002.json`, and `P07-AUDIT.md` (ChatGPT Codex review of `61151b1`).
- `49d293f` (`2027-01-01`) — **`P08 / TASK-001` Specification Freeze (`COMPLETED`):** Froze `SPEC-001` `v1.0.0` (`.brain/specifications/brain-controller-spec.md`).
- `9059287` (`2027-01-01`) — **`P08` Dev Dependencies (`COMPLETED`):** Added `jsonschema[format]==4.26.0` in `requirements-dev.txt` for `.venv` Python `3.12.16`.
- `247332d` (`2027-01-01`) — **`P08 / TASK-002A` Foundation TDD RED Baseline (`COMPLETED`):** Added 41 controller path, schema, and timestamp RED tests.
- `3b6bbca` (`2027-01-01`) — **`P08 / TASK-002B` Controller Foundation (`COMPLETED`):** Implemented `.brain/controller/{__init__.py, paths.py, schema_loading.py}` (`0.1.0`) with safe path resolution, offline schema validation, and exact RFC 3339 chronological ordering.
- `1c84fe9` (`2027-01-01`) — **`P08 / TASK-002C` Cross-Reference TDD RED (`COMPLETED`):** Added 69 cross-record referential integrity tests.
- `f8a49d4` (`2027-01-01`) — **`P08 / TASK-002C` Cross-Reference Engine (`COMPLETED`):** Implemented `.brain/controller/cross_refs.py`, authoritative schema verification, and fail-closed operational eligibility.
- `378330e` (`2027-01-02`) — **`P08 / TASK-002D` Maintenance RED Tests (`COMPLETED`):** Added 44 regression tests covering duplicate record ambiguity, review integrity, malformed identifiers, non-finite JSON constants, and floating-point overflow.
- `568f490` (`2027-01-02`) — **`P08 / TASK-002D` Static Validator `v1.0.1` (`COMPLETED`):** Released static governance validator `v1.0.1` and shared strict finite numeric parsing in `controller/schema_loading.py`.
- **Branch tracking (verified at `P08 / TASK-002E`):** Active branch `research/brain-controller` tracks `origin/research/brain-controller`.

### 9.2 Active Phase `P08` & Closed Phases (`P06`, `P07`)
- **`P06` — Research Governance, Hygiene, Schemas & Roadmap:** **Formally closed (`completed`)** on `2027-01-01` with explicit owner approval (**Aditya Kumar Sharma**), `REV-001` (`pass`, ChatGPT Codex at `bdf381c`), and verified `EV-004`. Historical snapshots `EV-001`–`EV-003` remain preserved unmodified (`recorded`, `cbb0ad7`).
- **`P07` — Repository Layout, Licensing & Packaging:** **Formally closed (`completed`)** on `2027-01-01T15:41:46+05:30` with explicit owner approval (**Aditya Kumar Sharma**, `"Approve P07 closure"`), `REV-002` (`pass`, ChatGPT Codex at `61151b1`), and verified `EV-005` (`P07-AUDIT.md`). Package build/install remain unverified; `UD-001` remains partially resolved (model weights deferred pending `P18 / UD-002`); no dataset approved.
- **`P08` — Brain Controller & Record Validator (`active`):** **`TASK-001`** (`SPEC-001` `v1.0.0`) completed (`49d293f`); dev deps installed in `.venv` (`9059287`); **`TASK-002`** **completed** (`568f490`, owner-approved `2027-01-02`). Available today: `.brain/controller/` foundation (`0.1.0`: `paths.py`, `schema_loading.py`, `cross_refs.py`) and static governance validator **`v1.0.1`**. Test inventory: `329` total (`156` static governance + `173` controller: `27` paths, `31` schema loading, `115` cross-refs); latest recorded integration result prior to `TASK-002E`: `327` passed, `2` Windows `WinError 1314` symlink skips, `0` failures, `0` errors. **`TASK-003`–`TASK-005`** remain `planned`; full `brain.py` CLI is **not** executable yet.
- `P00`–`P05` remain **`historically_reported_completed`** (`evidence_verified: false`); `P09`–`P59` remain **`planned`**.

### 9.3 Verified Commands Available Today & Remaining `P08` Work `[FUTURE]`

```powershell
# Static governance validator v1.0.1 (uses project .venv with jsonschema 4.26.0)
.\.venv\Scripts\python.exe -B .brain/validators/validate_governance.py --verbose
.\.venv\Scripts\python.exe -B .brain/validators/validate_governance.py --json

# Regression suites (156 static governance + 173 controller tests)
.\.venv\Scripts\python.exe -B -m unittest discover -s .brain/validators -p "test_*.py" -v
.\.venv\Scripts\python.exe -B -m unittest discover -s .brain/controller/tests -p "test_*.py" -v
```

Remaining unimplemented capabilities (`[FUTURE]` — do **not** claim `brain.py` CLI is executable yet):
- `brain.py` CLI entry point, DAG readiness & phase eligibility, live disk reserve checks, resource/budget accounting, runtime policy gates, artifact SHA-256 verification, approval-artifact verification, structured output integration, end-to-end acceptance tests, 10-part `P08` owner lesson, and final independent `P08` phase review.
- `src/marcus/` package implementation and editable-install verification (deferred until later phases).
- Hardware benchmark scripts & measured RTX 4050 baselines (tokens/sec, VRAM, `bf16` vs `fp16` vs `fp32`, Windows `torch.compile`).
- Dataset provenance/licensing (`UD-002` under `P18`), downloads, splitting, and contamination tooling (no dataset approved).
- Independent tokenizer design/training/fertility evaluation (`UD-003`, `UD-014`).
- PyTorch Transformer implementation, test suite, training/evaluation pipelines, weights, checkpoints, benchmarks, and Hugging Face releases.

### 9.4 Immediate Next Step
1. **`P08 / TASK-003` read-only requirements and scope reconciliation audit** requires separate explicit owner authorization before execution.
2. **Do not** begin `TASK-003`, close `P08`, install packages, download datasets, train models, perform destructive cleanup, spend money, or publish anything without explicit task/gate authorization.
