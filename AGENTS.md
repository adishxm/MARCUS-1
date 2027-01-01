# MARCUS-1 — Agent Operating Instructions

**Project:** MARCUS-1 — Independent, from-scratch language model research (`adishxm/MARCUS-1` · Hugging Face: `adishxm-ai`)  
**Owner:** Aditya Kumar Sharma (C & DSA in C background; learning Python, ML, and AI research engineering)  
**Default Branch:** `research/brain-foundation` (tracks `origin/research/brain-foundation`; verify live) · **Governance:** `v1.0.0` (9 policies ratified `2027-01-01`; editorial attribution corrected `TASK-001-R3`)

> **Scope & Entry-Point Notice:** This file is the **initial entry point** for AI agents — a concise operational router, not a duplicate of `.brain/`. Detailed rules live in `.brain/`. Never assume a planned script, CLI, test suite, dataset, or model exists unless verified on disk. Never invent approval authority or fabricate results.

---

## 1. Project Identity & Research Objectives

- **Core goals:** Pretrain language models strictly from **random initialization** (zero pretrained weights); build Transformer components in PyTorch; train an **independent tokenizer**; explore English, Hinglish, storytelling, conversation, programming, mathematics, and constrained reasoning; size models via measured benchmarks (target ~5–6h main pretraining, flexible by evidence); build a reproducible family (`Pico`–`Research`, `Base` provisional `20M–40M` initial release candidate); publish verified code/findings on GitHub and weights/tokenizers on Hugging Face; educate the owner.
- **Full charter & open decisions (`UD-001`–`UD-014`):** `.brain/PROJECT.md`.

## 2. Mandatory Reading Order & Task-Scoped Context

Read `AGENTS.md` **once** at session start, then follow this non-circular, task-scoped flow. Do **not** load unrelated `.brain/` directories. Always inspect **live repository state** dynamically before assuming prior tasks finished or resuming interrupted work:

```powershell
git status -sb; git branch -vv; git log --oneline -n 10; Get-PSDrive C
```

| Task Category | Required Reading *(beyond `AGENTS.md` + live check)* |
| :--- | :--- |
| **Any task (baseline)** | `.brain/START-HERE.md` (onboarding, state taxonomy, handoff rules — do not loop back to `AGENTS.md`) |
| **Governance, policy, or `.brain/` structure** | `.brain/CONSTITUTION.md` + `.brain/PROJECT.md` |
| **Environment, dependencies, or `.gitignore`** | `.gitignore` + `requirements.txt` + `.brain/PROJECT.md` (Sec. 5) |
| **Datasets, splits, or contamination** | `.brain/CONSTITUTION.md` (Sec. 6–8) + `.brain/PROJECT.md` (`UD-002`, `UD-014`) + `.brain/datasets/` *(if populated)* |
| **Tokenizer or architecture design** | `.brain/PROJECT.md` (Sec. 4, 6, 9, `UD-003`–`UD-008`) + `.brain/decisions/` & `.brain/contracts/` *(if populated)* |
| **Implementation / training / eval** | Relevant `.brain/specifications/`, `.brain/contracts/`, `.brain/benchmarks/`, `.brain/failures/` *(if populated)* + `.brain/CONSTITUTION.md` (Sec. 3–5, 9–10, 14) |
| **Release / Hugging Face upload** | `.brain/CONSTITUTION.md` (Sec. 13, 14.3) + `.brain/release/` & `.brain/reviews/` *(if populated)* |

- **State classification rule:** Never treat volatile values (current `HEAD`, free disk space, empty vs populated `.brain/` subdirectories) as permanent facts; distinguish *persistent knowledge*, *historical evidence*, *live repo state*, *pending tasks*, and *proposed future capabilities* (`.brain/START-HERE.md` Sec. 1.1).

## 3. Authority Hierarchy & Ratified Policies

- **Hierarchy (`[PROPOSED]` conflict-resolution order):**
  1. Direct explicit instruction from the project owner (Aditya Kumar Sharma)
  2. This repository's `[APPROVED RULE]` policies and `[APPROVED REQUIREMENT]` mandates in `.brain/CONSTITUTION.md`
  3. Accepted ADRs (`.brain/decisions/`, *when created*)
  4. Approved specifications and contracts (`.brain/specifications/`, `.brain/contracts/`, *when created*)
  5. `.brain/PROJECT.md` and `.brain/START-HERE.md`
  6. Agent prompts, scratch notes, and informal discussions
- **Epistemic label discipline:**
  - `[VERIFIED FACT]` — directly inspected from disk, git, or system output
  - `[APPROVED RULE]` — strictly the **nine** owner-approved policies below
  - `[APPROVED REQUIREMENT]` — explicitly established in original owner project/task instructions
  - `[PROPOSED]` — agent-authored procedures, candidate architectures, provisional ranges, or hypotheses
  - `[ASSUMPTION]` / `[FUTURE]` — untested premise or unbuilt capability
- **The 9 Ratified Policies (`[APPROVED RULE]`, `2027-01-01`):**
  1. **`Policy #1`:** Maintain at least **`8 GiB`** free storage reserve on `C:`.
  2. **`Policy #2`:** Max autonomous GPU experiment: **`15 minutes`** outside an approved experiment batch.
  3. **`Policy #3`:** Max autonomous disk writes: **`1 GiB`** outside an approved experiment batch.
  4. **`Policy #4`:** Execute autonomously **within** an owner-approved experiment budget without repeated authorization.
  5. **`Policy #5`:** Retain **best and latest** training checkpoints.
  6. **`Policy #6`:** **Permanently preserve** failed experiment reports.
  7. **`Policy #7`:** Require **explicit owner approval** for **main pretraining**.
  8. **`Policy #8`:** Require **explicit owner approval** for **public model releases** / external publication.
  9. **`Policy #9`:** Require **explicit owner approval** for **financial expenditure**.
- **No implied authority:** Ratified governance policies do **not** authorize training, package installs, dataset downloads, destructive cleanup, commits/pushes, or spending. Do not invent approval authority or self-ratify `[PROPOSED]` items.

## 4. Environment: Windows PowerShell 5.1 & Project `.venv`

- **Shell:** Windows PowerShell 5.1 — chain commands with `;` (not `&&` / `||`); use PowerShell cmdlets instead of POSIX-only flags.
- **Python trap:** System `python` on `PATH` is `3.10.11`. **Always** run project code via:
  ```powershell
  .\.venv\Scripts\python.exe <script_or_flag>
  ```
  Verified stack: `Python 3.12.16`, `torch 2.16.0+cu132`, CUDA `13.2`, `numpy 2.6.0`, `huggingface_hub 2.9.0`.
- **Hardware limits (baseline specs; verify live free VRAM/disk):** RTX 4050 Laptop GPU (`6141 MiB` total VRAM), `15.71 GiB` physical RAM, Intel Core 5 210H, Windows 11, laptop thermals. Historical snapshots live in `.brain/PROJECT.md` Sec. 5; always recheck `Get-PSDrive C` and `nvidia-smi` before heavy operations.
- **Packages:** Verify installed packages against `requirements.txt` before assuming availability (no `pytest`, `ruff`, `tokenizers`, `sentencepiece`, `datasets`, or `safetensors` in the recorded baseline). Do **not** install/upgrade packages without task approval.

## 5. Research & Development Workflow

Follow `.brain/START-HERE.md` (Sec. 4–5):
1. **Inspect before assuming:** Check live files, `git` state, and `.brain/` records; never assume prior tasks finished or planned tools exist.
2. **Research-driven:** Anchor changes to a hypothesis (`.brain/hypotheses/`, *when populated*) and compare against a **reproducible baseline**.
3. **Spec-driven:** Write or confirm module spec/contract (shapes, dtypes, invariants, edge cases) before non-trivial code.
4. **Test-driven (TDD):** Write small deterministic unit tests covering shapes, causal masking (no future-token leak), random-init determinism, gradients, and edge cases; keep implementations readable in plain PyTorch.
5. **Independent verification:** Self-checks alone are insufficient for high-impact milestones (datasets, frozen architecture/tokenizer, long runs, benchmarks, releases); prepare artifacts for separate owner/reviewer verification (`.brain/reviews/`, *when populated*).
6. **Evaluation rigor (`CONSTITUTION.md` Sec. 4.4, `[PROPOSED]` operational rules):** Use token-level PPL only with compatible tokenization/eval conditions; use **bits per byte (BPB)** on identical raw text across different tokenizers; keep final test data isolated from hyperparameter tuning; never equate model size alone with quality; document compute budgets.

## 6. Experiment Authorization & Resource Budgets

- Outside an approved batch, stay within **`≤15 min` GPU** (`Policy #2`), **`≤1 GiB` new disk writes** (`Policy #3`), and **`≥8 GiB` free on `C:`** (`Policy #1`).
- Inside an owner-approved **Bounded Experiment Plan** (`Policy #4`, `CONSTITUTION.md` Sec. 14.2), run authorized experiments without re-asking per run; log cumulative GPU time, disk usage, attempts, and stop immediately on any bound violation or early-exit condition.
- **Always escalate for explicit owner approval:** main pretraining (`Policy #7`), public releases (`Policy #8`), financial spend (`Policy #9`), destructive cleanup, package installs, and dataset downloads outside an approved plan.

## 7. Dataset Provenance & Evaluation Isolation

- Do **not** download datasets until provenance, revision, license, disk footprint, and split role are documented (`.brain/CONSTITUTION.md` Sec. 6).
- Train independent tokenizers strictly on **`train` splits** — never on validation/test data.
- Split at the **document/source level** before chunking/packing; keep held-out `test` data sealed from tuning and checkpoint selection; check and disclose overlap/contamination (`.brain/CONSTITUTION.md` Sec. 7–8).

## 8. Git Discipline, Credentials & Artifact Protection

- **Branch & commits:** Work on the assigned branch (`research/brain-foundation`). Never run `git commit`, `git push`, merges, rebases, or force-pushes unless explicitly authorized for the task. Modify only scoped files.
- **Protected files & secrets:** Never echo, inspect, hardcode, or commit tokens (`HF_TOKEN`, PATs, `.env`, SSH keys, personal emails/private data). Report any accidental secret exposure immediately for revocation/rotation.
- **Artifact hygiene:** Respect `.gitignore` (ML weights, datasets, caches, traces, secrets, scratch outputs). Do **not** bypass with `git add -f`. Note existing `.gitignore` rules: `*.log` ignores `.log` files globally (store committed evidence transcripts as `.md`/`.txt`/`.json`), and literal `*.manifest` files are tracked only inside `data/manifests/` or as `.json`/`.yaml`/`.md`.

## 9. Failure Recording, Recovery & Session Handoff

- **Failures (`Policy #6`):** Permanently record crashes, OOMs, NaNs, bugs, invalidated metrics, and negative results (symptom, commit SHA, config, root cause `Confirmed`/`Suspected`, fix/next action). Never delete existing records or rewrite history.
- **Checkpoints (`Policy #5`):** Retain best validation and latest resumable checkpoints with SHA-256 hashes; do **not** delete other artifacts without explicit authorization.
- **Interrupted work:** Before resuming, check `git status -sb`, `git diff`, running processes, GPU memory (`nvidia-smi`), `C:` free space, and artifact integrity (non-zero, readable, metadata/hash). Do not blindly restart >15 min runs or delete partial files.
- **Handoff:** Leave concise factual state: task/status (`COMPLETE`/`PARTIAL`/`BLOCKED`), key findings, files touched, verified checks (and what was *not* checked), open `UD-xxx`/assumptions, git/resource state, and one recommended next task.

## 10. Owner Education Requirements

- **When required (major implementation, architecture, tokenizer, data, training, or evaluation tasks):** Include concise learning support tailored to a **C / DSA-in-C** owner learning **Python, ML, and research engineering**:
  - Clear plain-language + technical explanation of what changed and why.
  - Mathematical intuition with small concrete numeric examples (when relevant).
  - Accurate C / DSA-to-Python connection (noting where any analogy breaks down).
  - Code walkthrough noting Python idioms and tensor shapes, plus a short manual exercise.
  - Full 10-part phase-closing lesson specification: `.brain/CONSTITUTION.md` Sec. 15.2.
- **When NOT required:** Do **not** invent artificial learning exercises for trivial maintenance tasks (e.g., `.gitignore` updates, typo fixes, status checks, or narrow doc edits).

## 11. Completion Reporting & Evidence

Every final response must be concise, factual, and evidence-backed:
- Cite exact commands executed, real outputs/counts, and file paths touched. Never claim a test, check, or benchmark passed without running it.
- Clearly distinguish `[VERIFIED FACT]` from `[PROPOSED]`, `[ASSUMPTION]`, and `[FUTURE]`.
- Note any gaps, conflicts, or checks **not** performed.
- Report `git status` and **stop** at the task boundary — do not begin the next task unprompted.

---

**Key References:** `README.md` · `requirements.txt` · `.gitignore` · `.brain/START-HERE.md` · `.brain/CONSTITUTION.md` · `.brain/PROJECT.md`  
**`.brain/` Subdirectories (19):** `agents`, `benchmarks`, `contracts`, `datasets`, `decisions`, `evidence`, `experiments`, `failures`, `hypotheses`, `knowledge`, `lessons`, `papers`, `phases`, `release`, `research`, `reviews`, `schemas`, `specifications`, `validators`. *(Inspect dynamically before assuming empty or populated; check root directory before assuming `src/`, `tests/`, `scripts/`, `configs/`, or CLI tools exist.)*
