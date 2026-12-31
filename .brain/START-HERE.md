# MARCUS-1 — Start Here (Agent & Contributor Onboarding)

**Document ID:** `GOV-003`  
**Version:** `1.0.0`  
**Status:** `ACTIVE — RATIFIED BY PROJECT OWNER`  
**Ratification Date:** `2027-01-01`  
**Phase / Task:** `P06` (Research Governance Foundation) / `TASK-001` (rev. `001-R1`, ratified `001-R2`, editorial attribution correction `001-R3`)  
**Repository:** `https://github.com/adishxm/MARCUS-1`  
**Branch:** `research/brain-foundation`  
**Date Established:** 2027-01-01  

> **Ratification & Scope Notice:** Ratification on `2027-01-01` (`v1.0.0`) applies **strictly to the nine explicitly approved governance policies** (`Policy #1`–`Policy #9` in `CONSTITUTION.md`) and **independently established owner requirements** (`[APPROVED REQUIREMENT]`). Additional agent-authored governance procedures/checklists, unresolved research decisions (`UD-001`–`UD-014`), candidate architectures, dataset choices, and experimental hypotheses remain **`[PROPOSED]`** or **`[UNRESOLVED]`**. Ratification does **not** authorize training, publication, expenditure, destructive cleanup, package installation, dataset downloads, or unrelated implementation tasks.  

Welcome to **MARCUS-1**. Read this guide completely before touching any file, running commands, or proposing experiments.

> **Anti-Hallucination Notice:** Do **not** assume any planned script, test suite, controller CLI, validator, dataset, or model file exists unless you verify it directly on disk. As of `2027-01-01`, **none** of the neural network, tokenizer, dataset, testing, or controller automation exists yet.

---

## 1. Mandatory Reading Order for Future Agents

Before executing any task, read in this exact order:

1. **`.brain/START-HERE.md`** (this file) — current status, repo map, traps, and workflow rules.
2. **`.brain/CONSTITUTION.md`** — binding governance, random-init mandate, safety boundaries, credential rules, human approval gates, and learning requirements.
3. **`.brain/PROJECT.md`** — vision, objectives/non-objectives, hardware specs, model family tiers, candidate architecture, limitations, research questions, and unresolved decisions (`UD-001`–`UD-014`).
4. **Root files:** `README.md`, `requirements.txt`, and `.gitignore`.
5. **Relevant `.brain/` records** (once populated in future phases — **currently all 19 subdirectories are empty**):
   - `.brain/phases/` — active phase status and exit criteria.
   - `.brain/decisions/` — accepted ADRs that override proposed defaults.
   - `.brain/contracts/` & `.brain/schemas/` — active interface/file format rules.
   - `.brain/specifications/` — task/module specs before coding.
   - `.brain/failures/` — known bugs/pitfalls so you do not repeat them.
6. **Live state check** (run read-only commands before acting):
   - `git status -sb` and `git log --oneline -n 10`
   - Disk space on `C:` (was `26.47 GiB` free on `2027-01-01`; PowerShell `1GB = 1 GiB`)
   - GPU availability if task touches CUDA (`nvidia-smi`)

---

## 2. Repository Navigation

### 2.1 Actual Current Repository Layout `[VERIFIED FACT — 2027-01-01]`

```text
MARCUS-1/
├── .brain/                     # Research governance & memory root
│   ├── CONSTITUTION.md         # [ACTIVE v1.0.0 — 9 policies ratified; rev. 001-R3]
│   ├── PROJECT.md              # [ACTIVE v1.0.0 — 9 policies ratified; rev. 001-R3]
│   ├── START-HERE.md           # [ACTIVE v1.0.0 — 9 policies ratified; rev. 001-R3]
│   ├── agents/                 # (empty — 1 of 19 dirs)
│   ├── benchmarks/             # (empty — 2 of 19 dirs)
│   ├── contracts/              # (empty — 3 of 19 dirs)
│   ├── datasets/               # (empty — 4 of 19 dirs)
│   ├── decisions/              # (empty — 5 of 19 dirs)
│   ├── evidence/               # (empty — 6 of 19 dirs)
│   ├── experiments/            # (empty — 7 of 19 dirs)
│   ├── failures/               # (empty — 8 of 19 dirs)
│   ├── hypotheses/             # (empty — 9 of 19 dirs)
│   ├── knowledge/              # (empty — 10 of 19 dirs)
│   ├── lessons/                # (empty — 11 of 19 dirs)
│   ├── papers/                 # (empty — 12 of 19 dirs)
│   ├── phases/                 # (empty — 13 of 19 dirs)
│   ├── release/                # (empty — 14 of 19 dirs)
│   ├── research/               # (empty — 15 of 19 dirs)
│   ├── reviews/                # (empty — 16 of 19 dirs)
│   ├── schemas/                # (empty — 17 of 19 dirs)
│   ├── specifications/         # (empty — 18 of 19 dirs)
│   └── validators/             # (empty — 19 of 19 dirs)
├── .git/                       # Git history (HEAD at e287ffc prior to TASK-001)
├── .venv/                      # Gitignored Python 3.12.16 + PyTorch 2.16.0+cu132 (3.26 GiB)
├── .gitignore                  # Standard Python template (MISSING ML binary/data rules!)
├── README.md                   # Minimal placeholder ("# MARCUS-1", 10 bytes)
└── requirements.txt            # 38 pinned packages (CUDA 13.2 / PyTorch 2.16.0+cu132)
```

### 2.2 What Does **NOT** Exist Yet `[VERIFIED FACT]`

Do not assume or reference any of the following as existing:
- `src/`, `marcus/`, `models/`, `tokenizer/`, `training/`, `eval/`, `scripts/`, `tests/`, `configs/`, `data/`, `checkpoints/`, `runs/`
- `LICENSE`, `pyproject.toml`, `Makefile`, CI workflows (`.github/`)
- Any planned controller CLI or automated validator script (none exist yet).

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

All 19 directories exist on disk today and are **currently empty** (`0` files prior to future tasks). They are designed to separate *truth*, *specs*, *claims*, *failures*, and *education*:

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

## 9. Current Development Status Snapshot

**As of:** `2027-01-01` · **Phase:** `P06 — Research Governance Foundation` · **Task:** `001-R3 — Approval Attribution Correction`

### 9.1 Verified Completed / Existing
- GitHub repository initialized (`https://github.com/adishxm/MARCUS-1`).
- Base commits exist:
  - `cc42408` — Initial commit (`.gitignore`, minimal `README.md`).
  - `e287ffc` — `chore: record MARCUS-1 Python 3.12 and CUDA 13.2 dependencies` (`requirements.txt`).
- Local branch `research/brain-foundation` created at `e287ffc` (not yet pushed; no upstream tracking branch).
- `.venv` configured with `Python 3.12.16`, `torch 2.16.0+cu132`, CUDA `13.2` verified available on `NVIDIA GeForce RTX 4050 Laptop GPU` (`6141 MiB` VRAM), `numpy 2.6.0`, `huggingface_hub 2.9.0`.
- 19 `.brain/` subdirectories created (all currently empty).
- Founding governance documents **`ACTIVE — RATIFIED BY PROJECT OWNER` (`v1.0.0`, `2027-01-01`, editorial attribution corrected in `TASK-001-R3`)** — currently uncommitted locally (ratification covers the 9 approved policies + established owner requirements only):
  - `.brain/CONSTITUTION.md` (`v1.0.0`)
  - `.brain/PROJECT.md` (`v1.0.0`)
  - `.brain/START-HERE.md` (`v1.0.0`)

### 9.2 Not Yet Started / Does Not Exist
- Committing/pushing the ratified governance documents on `research/brain-foundation` (requires explicit owner approval).
- Repository hygiene updates: ML-specific `.gitignore` rules, `LICENSE` file (`UD-001`), real `README.md`.
- `.brain/` record schemas/templates (`UD-010`) and phase roadmap file in `.brain/phases/`.
- Hardware benchmark scripts & RTX 4050 baseline measurements (tokens/sec, VRAM, `bf16` vs `fp16` vs `fp32`, Windows `torch.compile` check).
- Dataset search, provenance/licensing records, downloads, splitting, and contamination tooling.
- Independent tokenizer design, implementation, training, and fertility evaluation.
- PyTorch Transformer implementation, test suite, and training/evaluation pipelines.
- Any model weights, checkpoints, experiments, benchmarks, releases, or Hugging Face uploads.

### 9.3 Immediate Next Priority Recommendations
1. Next governance task (`P06`): harden `.gitignore` for ML binaries/datasets/secrets, decide `UD-001` (license), define `.brain/` schemas (`UD-010`), and create the phase roadmap in `.brain/phases/` (plus formal ADR in `.brain/decisions/` mirroring ratification if desired).
2. **Do not** install packages, download datasets, train models, perform destructive cleanup, spend money, or publish anything without explicit task/gate authorization.
