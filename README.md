<div align="center">

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/marcus-1-dark.svg">
  <source media="(prefers-color-scheme: light)" srcset="docs/assets/marcus-1-light.svg">
  <img alt="MARCUS-1" src="docs/assets/marcus-1-dark.svg" width="100%">
</picture>

<p><strong>Building a language model from first principles.</strong></p>

<p>
  <a href="#current-research-status"><img alt="Research status: P08 active" src="https://img.shields.io/badge/status-P08%20active-FF5C35?style=flat-square&labelColor=0A0A0A"></a>
  <a href="requirements.txt"><img alt="Python 3.12.16" src="https://img.shields.io/badge/python-3.12.16-333333?style=flat-square&labelColor=0A0A0A"></a>
  <a href="requirements.txt"><img alt="PyTorch 2.16.0+cu132" src="https://img.shields.io/badge/pytorch-2.16.0%2Bcu132-333333?style=flat-square&labelColor=0A0A0A"></a>
  <a href="LICENSE"><img alt="Code license: Apache-2.0" src="https://img.shields.io/badge/code%20license-Apache--2.0-333333?style=flat-square&labelColor=0A0A0A"></a>
</p>

<p>
  <a href="#project-overview">Overview</a> &middot;
  <a href="#current-research-status">Status</a> &middot;
  <a href="#proposed-architecture">Architecture</a> &middot;
  <a href="#research-roadmap">Roadmap</a> &middot;
  <a href="#repository-structure">Structure</a> &middot;
  <a href="#research-governance">Governance</a> &middot;
  <a href="#licensing">Licensing</a>
</p>

</div>

---

## Project Overview

**MARCUS-1** is an independent, from-scratch language model research project created by Aditya Kumar Sharma. Its goal is to design, implement, verify, and pretrain a family of small decoder-only Transformer language models strictly from **random initialization** — with an independently trained tokenizer, explicit PyTorch modules, reproducible experiments, and complete public documentation.

The project explores seven capability domains under consumer laptop hardware constraints: English, Romanized Hinglish, storytelling, conversation, programming (Python and C), elementary mathematics, and constrained reasoning. Full charter and open decisions live in [`.brain/PROJECT.md`](.brain/PROJECT.md).

> **Research Stage Notice:** Model implementation, tokenizer training, dataset acquisition, and training have **not** started. **No trained weights, checkpoints, `brain.py` CLI, inference CLIs, or benchmark results exist.** Minimal packaging metadata exists in [`pyproject.toml`](pyproject.toml), but the `src/marcus/` implementation and package installability remain **unverified and deferred**.

---

## Current Research Status

| Area | State | Verification / Reference |
| :--- | :--- | :--- |
| Research governance (`P06`) | **Implemented & closed** | 9 owner-ratified policies, 8 Draft 2020-12 schemas, 8 templates, 60 phase records, static validator (historical `P06` closure: `7/7` pass, `107/107` tests; current: `v1.0.1`, `156` tests); independent review [`REV-001`](.brain/reviews/REV-001.json) & verified [`EV-004`](.brain/evidence/EV-004.json) |
| Repository foundation (`P07`) | **Implemented & closed** | `TASK-001`–`TASK-004` completed ([`ADR-001`](.brain/decisions/ADR-001.json), [`ADR-002`](.brain/decisions/ADR-002.json), root [`LICENSE`](LICENSE), README + SVGs, [`pyproject.toml`](pyproject.toml); build/install unverified); independent review [`REV-002`](.brain/reviews/REV-002.json) & verified [`EV-005`](.brain/evidence/EV-005.json); owner-approved closure (`2027-01-01`) |
| Environment foundation (`P00`–`P05`) | **Historically reported** | Recorded in phase metadata with `evidence_verified: false`; distinct from independently verified completion |
| Runtime controller (`P08` `brain.py`) | **Active (foundation done)** | `TASK-001` ([`SPEC-001`](.brain/specifications/brain-controller-spec.md) `v1.0.0`, `49d293f`) & `TASK-002` (`568f490`, `.brain/controller/` `0.1.0` + static validator `v1.0.1`) completed; `329` tests (`327` passed, `2` Windows `WinError 1314` skips at latest recorded audit). `TASK-003`–`TASK-005` & full `brain.py` CLI remain planned |
| Datasets & independent tokenizer (`P18`–`P23`) | **Planned** | Not downloaded or trained; dataset licenses & redistribution rights must be verified before acquisition or tokenizer fitting under `P18` (`UD-002`; no dataset approved) |
| Transformer & training engine (`P24`–`P35`) | **Planned** | Not implemented; no `src/marcus/` directory exists yet |
| Model weights, evals & Hugging Face releases | **Not available** | No training runs executed; no public weights published |

---

## Research Philosophy

1. **First principles, zero pretrained weights.** Every core MARCUS-1 model must train strictly from random initialization with an independently trained tokenizer ([`.brain/CONSTITUTION.md`](.brain/CONSTITUTION.md), Sec. 3).
2. **Evidence before claims.** Unmeasured quantities stay explicitly `UNMEASURED`. Negative results and failed runs are permanently preserved rather than hidden (`Policy #6`).
3. **Education as a primary objective.** Code and documentation are kept readable and structured for progressive learning from a C programming and DSA background into Python, PyTorch, and AI research engineering.
4. **Hardware-grounded decisions.** Model sizes, context lengths, precision, and token budgets will be selected from measured benchmarks rather than guesswork.

---

## Research Questions

The following falsifiable questions are **proposed** (none investigated experimentally yet; full wording in [`.brain/PROJECT.md`](.brain/PROJECT.md), Sec. 9):

- **`RQ1`** — What `(parameter_count, tokens_seen, context_length)` point minimizes held-out loss inside a flexible ~5–6 hour RTX 4050 training budget?
- **`RQ2`** — How does vocabulary size trade off English/Hinglish/code/math fertility against embedding parameter overhead?
- **`RQ3`** — What multi-domain data mixture balances held-out loss across all seven target domains without collapsing any domain?
- **`RQ4`** — Does Hinglish normalization or exposure improve raw-text **bits per byte (BPB)** and fluency without hurting English or code?
- **`RQ5`** — Under identical documented compute budgets, how does `RoPE + RMSNorm + SwiGLU + GQA` compare against a reproducible GPT-2 baseline?
- **`RQ6`** — What formatting, digit tokenization, or curriculum yields measurable out-of-distribution accuracy on simple arithmetic and bounded logic?
- **`RQ7`** — How do `bf16`, `fp16 + GradScaler`, and `fp32` compare in throughput and gradient stability on Windows 11 with an RTX 4050 Laptop GPU?

---

## Proposed Model Family

All tiers below are **provisional research targets** (`[PROPOSED]`). Final parameter counts and architectures will be selected through measured hardware benchmarks, and **all training durations are currently `UNMEASURED`**.

| Tier | Proposed Params | Intended Role | Measured Duration | Status |
| :--- | :--- | :--- | :--- | :--- |
| **Pico** | `250K–1M` | Sanity checks, gradient/shape tests, tiny overfit smoke runs | `UNMEASURED` | Planned (`P38`) |
| **Nano** | `1M–5M` | Fast controlled ablations (`RQ2`–`RQ5`, `RQ7`) | `UNMEASURED` | Planned (`P39`) |
| **Micro** | `5M–10M` | Early multi-domain prototype and scaling probe | `UNMEASURED` | Planned (`P40`) |
| **Mini** | `10M–20M` | Intermediate comparison / constrained fallback candidate | `UNMEASURED` | Planned |
| **Base** | `20M–40M` | Initial primary public release candidate (~5–6h target, flexible) | `UNMEASURED` | Planned (`P42`) |
| **Plus** | `50M–75M` | Follow-up capacity/mixture scaling after `Base` | `UNMEASURED` | Planned (`P59`) |
| **Research** | `100M–125M` | Upper local-family research tier (not guaranteed laptop-optimal) | `UNMEASURED` | Planned (`P59`) |

Long-term research objectives preserved beyond the initial lineage: `Instruct`, `Code`, `Math`, `XL` (`>125M`), and `1B` (out of scope for initial local pretraining). Per [`ADR-002`](.brain/decisions/ADR-002.json), all variants share one parameterized implementation configured via YAML.

---

## Proposed Architecture

The leading candidate (`[PROPOSED]`, **not implemented**) is a clean decoder-only causal Transformer written directly in PyTorch (with an explicit naive attention reference path alongside PyTorch SDPA for correctness checks and learning):

```mermaid
flowchart TD
    subgraph IN["Input and Embedding"]
        IDS["Token IDs"] --> EMB["Token Embedding"]
    end

    subgraph BLK["Transformer Decoder Block × N"]
        X["Block Input (x)"] --> N1["RMSNorm"]
        N1 --> ATTN["Causal MHA / GQA + RoPE"]
        X --> R1["+ Residual"]
        ATTN --> R1
        R1 --> N2["RMSNorm"]
        N2 --> MLP["SwiGLU FFN"]
        R1 --> R2["+ Residual"]
        MLP --> R2
    end

    subgraph OUT["Output Projection"]
        NF["Final RMSNorm"] --> HEAD["LM Head (optional weight tying)"]
        HEAD --> LOGITS["Next-Token Logits"]
    end

    EMB --> X
    R2 --> NF

    classDef accent stroke:#FF5C35,stroke-width:2px
    class ATTN,MLP,LOGITS accent
```

*Text summary:* Input token IDs pass through token embeddings, `N` pre-norm residual blocks (each applying `RMSNorm`, causal MHA/GQA with rotary positional embeddings, residual addition, `RMSNorm`, and `SwiGLU` feed-forward network), a final `RMSNorm`, and a linear language-model head producing next-token logits. Alternative baseline components (`LayerNorm`, learned positional embeddings, `GELU`) remain configurable for controlled `RQ5` comparisons.

---

## Hardware and Resource Constraints

Recorded baseline specifications (verify live free VRAM and disk before heavy operations; historical idle snapshots from `2027-01-01` are **not** live telemetry):

| Resource | Specification / Historical Baseline | Notes |
| :--- | :--- | :--- |
| **OS** | Windows 11 Home, Build `26300` | Windows PowerShell 5.1 shell (`;` chaining) |
| **CPU** | Intel Core 5 210H (8C / 12T) | Laptop thermal envelope |
| **GPU** | NVIDIA GeForce RTX 4050 Laptop GPU | `6141 MiB` total VRAM, driver `610.47` (`5771 MiB` idle free at `2027-01-01` baseline) |
| **RAM** | `15.71 GiB` physical memory | Limits in-memory preprocessing & batch buffers |
| **Storage (`C:`)** | Historical baseline: `26.47 GiB` free (`2027-01-01`); `.venv` `3.26 GiB` | Volatile — ratified **`>= 8 GiB` free reserve** (`Policy #1`) |
| **Main Training Target** | ~5–6 hours wall-clock (flexible) | Unmeasured; subject to pilot benchmarks & owner approval (`Policy #7`) |

---

## Research Roadmap

MARCUS-1 follows a 60-phase dependency-driven acyclic graph (`P00`–`P59`). Full phase tables, Mermaid DAG, and feature/RQ traceability live in [`.brain/ROADMAP.md`](.brain/ROADMAP.md):

| Phase Block | Focus | Status |
| :--- | :--- | :--- |
| `P00`–`P05` | Project, hardware, `.venv`, PyTorch/CUDA, storage & `.brain/` scaffold | Historically reported (`evidence_verified: false`) |
| `P06` | Research governance, hygiene, schemas, templates & static validator | **Completed** (`2027-01-01`, `REV-001` / `EV-004`) |
| `P07` | Repository layout (`ADR-002`), licensing (`ADR-001`, `LICENSE`), README & packaging spec | **Completed** (`2027-01-01`, `REV-002` / `EV-005`) |
| `P08` | Brain controller (`brain.py`), frozen `SPEC-001` & `.brain/controller/` foundation (`0.1.0`) | **Active** (`TASK-001`, `TASK-002` completed; `TASK-003`–`TASK-005` planned) |
| `P09`–`P11` | Optional CI, hardware profiler, tracking/lineage | Planned |
| `P12`–`P17` | Python, NumPy, linear algebra, probability, calculus, PyTorch & CUDA lessons | Planned |
| `P18`–`P23` | Dataset provenance, splitting/dedup, cleaning, custom tokenizer & shards | Planned |
| `P24`–`P29` | Transformer modules, full model & optional architecture visualization | Planned |
| `P30`–`P35` | Loss/baselines, AdamW, AMP, atomic checkpoints, pause/resume & auto-size bench | Planned |
| `P36`–`P41` | Math/grad tests, recovery drill, `Pico`/`Nano`/`Micro` pilots & pre-flight gate | Planned |
| `P42`–`P59` | `Base` pretraining (`Policy #7`), eval, optional CLI/Studio/export, release (`Policy #8`), future family | Planned |

---

## Repository Structure

### Current Repository Contents (Verified)

```text
MARCUS-1/
├── .brain/                  # Governance, policies, schemas, templates, phases, ADRs, evidence, reviews, validators
│   └── controller/          # Foundation v0.1.0: __init__.py, paths.py, schema_loading.py, cross_refs.py (no brain.py CLI yet)
├── docs/assets/             # Brand SVG wordmarks (marcus-1-dark.svg, marcus-1-light.svg)
├── AGENTS.md                # Concise operating instructions for AI coding agents
├── LICENSE                  # Official Apache License 2.0 (original code & .brain/ framework)
├── pyproject.toml           # Minimal PEP 517/518/621/639 packaging spec (marcus-1; no src/ yet)
├── README.md                # Project homepage
├── requirements.txt         # 38 pinned runtime packages (Python 3.12.16 / PyTorch 2.16.0+cu132)
├── requirements-dev.txt     # Approved dev dependency (jsonschema[format]==4.26.0)
└── .gitignore               # Python + ML research hygiene rules (weights, data, caches, secrets)
```

### Approved Future Layout ([`ADR-002`](.brain/decisions/ADR-002.json) — Not Created Yet)

Directories will be created progressively only when their corresponding roadmap phase begins:

```text
src/marcus/   # Installable library (core, model, tokenizer, data, training, profiling, eval, inference, export, cli)
configs/      # YAML presets (models, training, datasets, tokenizer, evaluation, experiments)
scripts/      # Thin runnable stage scripts
tests/        # Mirrored stdlib unittest suites (unit, math, integration, fixtures)
data/         # Tracked manifests/ & scripts/; gitignored raw/, processed/, tokenized/
artifacts/    # Gitignored checkpoints/, runs/, profiles/, exports/
```

Governance (`.brain/`) remains strictly separate from the installable `marcus` package. No `src/`, `configs/`, `scripts/`, or `tests/` directories exist yet.

---

## Development Environment

Recorded project environment in [`requirements.txt`](requirements.txt) (38 pinned packages, including `torch==2.16.0+cu132`, `numpy==2.6.0`, `huggingface-hub==2.9.0`, `pyyaml==6.0.5`, `setuptools==84.2.1`):

- **Project Python (`.venv`):** `Python 3.12.16` — always invoke explicitly on Windows PowerShell 5.1: `.\.venv\Scripts\python.exe`
- **Dev dependencies (`.venv`):** [`requirements-dev.txt`](requirements-dev.txt) adds `jsonschema[format]==4.26.0` (with `referencing 0.37.0` and the RFC 3339 `'date-time'` format checker enabled) for static governance validation and controller tests.
- **System Python note:** Plain `python` on this machine's `PATH` resolves to `Python 3.10.11`; avoid using it for MARCUS-1 commands.
- **Not installed in `.venv`:** `pytest`, `ruff`, `tokenizers`, `sentencepiece`, `datasets`, `safetensors`.
- **Packaging metadata vs installability:** [`pyproject.toml`](pyproject.toml) defines minimal packaging metadata (`marcus-1`, `src/marcus`, `dependencies = []`), separate from the environment reproducibility pins in [`requirements.txt`](requirements.txt); actual package build and installation remain **unverified and deferred** until `src/marcus/` exists.

### Verified Commands Available Today

```powershell
# Inspect live repository state and free storage
git status -sb; git log --oneline -n 10; Get-PSDrive C

# Verify project virtual environment
.\.venv\Scripts\python.exe --version

# Static governance validator v1.0.1 (read-only)
.\.venv\Scripts\python.exe -B .brain/validators/validate_governance.py --verbose
.\.venv\Scripts\python.exe -B .brain/validators/validate_governance.py --json

# Regression suites (156 static governance + 173 controller tests = 329 total)
.\.venv\Scripts\python.exe -B -m unittest discover -s .brain/validators -p "test_*.py" -v
.\.venv\Scripts\python.exe -B -m unittest discover -s .brain/controller/tests -p "test_*.py" -v
```

*Latest recorded pre-reconciliation integration result (`TASK-002D-3`):* `327` passed, `2` Windows real-filesystem symlink tests skipped (`WinError 1314`), `0` failures, `0` errors. *No `brain.py` CLI, training, evaluation, or inference commands exist yet.*

---

## Research Governance

MARCUS-1 operates under [`.brain/CONSTITUTION.md`](.brain/CONSTITUTION.md) (`v1.0.0`) and agent onboarding instructions in [`AGENTS.md`](AGENTS.md) and [`.brain/START-HERE.md`](.brain/START-HERE.md). The owner ratified **nine policies** (`[APPROVED RULE]`, `2027-01-01`):

1. Maintain at least **`8 GiB`** free storage reserve on `C:` (`Policy #1`).
2. Max autonomous GPU experiment: **`15 minutes`** outside an approved batch (`Policy #2`).
3. Max autonomous disk writes: **`1 GiB`** outside an approved batch (`Policy #3`).
4. Execute autonomously **within** an owner-approved bounded experiment budget (`Policy #4`).
5. Retain **best and latest** training checkpoints (`Policy #5`).
6. **Permanently preserve** failed experiment reports (`Policy #6`).
7. Explicit owner approval required for **main pretraining** (`Policy #7`).
8. Explicit owner approval required for **public model releases** (`Policy #8`).
9. Explicit owner approval required for **financial expenditure** (`Policy #9`).

Key decisions recorded in `.brain/decisions/`: [`ADR-001.json`](.brain/decisions/ADR-001.json) (licensing, `UD-001` partial) and [`ADR-002.json`](.brain/decisions/ADR-002.json) (architecture, `UD-011` resolved).

---

## Reproducibility and Evaluation

Planned evaluation and reproducibility standards (documented in [`.brain/CONSTITUTION.md`](.brain/CONSTITUTION.md), Sec. 4–8; automated enforcement pending `P08`–`P46`):

- Token-level perplexity (PPL) comparisons are valid **only** under compatible tokenization and evaluation conditions.
- Cross-tokenizer experiments must report normalized **bits per byte (BPB)** on identical held-out raw text.
- Document-level splits occur before packing/chunking; tokenizers train strictly on `train` splits; final `test` data remains isolated from tuning.
- Model size alone is never equated with quality; evaluations disclose compute budgets, baselines, contamination checks, and failure examples alongside successes.

---

## Limitations

- **Pre-implementation stage:** No neural network code, tokenizer, dataset pipeline, training engine, `brain.py` CLI, inference CLI, or GitHub CI workflow exists today.
- **Compute & VRAM ceiling:** A single `6141 MiB` laptop GPU limits model size, context length, batch size, and total tokens seen relative to frontier models.
- **Disk & thermal constraints:** Tight `C:` disk space restricts large raw datasets and multiple full optimizer checkpoints; sustained laptop GPU loads risk thermal throttling.
- **Multi-domain & Hinglish tradeoffs:** Splitting a small token budget across seven domains risks dilution; clean, permissively licensed Romanized Hinglish corpora are scarce.
- **Small-model fragility:** Small dense autoregressive models frequently hallucinate and struggle with exact multi-digit arithmetic and open-ended reasoning.
- **Windows symlink test skips:** Two real-filesystem symlink escape tests in `.brain/controller/tests/test_paths.py` skip under standard Windows privileges (`WinError 1314`).

---

## Licensing

Per [`ADR-001.json`](.brain/decisions/ADR-001.json) and root [`LICENSE`](LICENSE), licensing is scoped by asset type:

| Asset | License / Status |
| :--- | :--- |
| Original source code, training engine & `.brain/` framework | **Apache License 2.0** ([`LICENSE`](LICENSE), `SPDX: Apache-2.0`) |
| Model weights, checkpoints & trained tokenizers | **Deferred** under `UD-001` pending `P18 / UD-002` dataset rights review (dataset-specific licensing & redistribution rights must be verified before acquisition or tokenizer fitting; no dataset approved) |
| Third-party datasets & software dependencies | Governed by their respective source licenses |
| Research papers & external publications | Separate future licensing decision |
| MARCUS / MARCUS-1 branding & trademarks | Separate from code licensing (`Apache-2.0`, Section 6) |

---

## Author and Project Links

- **Creator & Project Owner:** Aditya Kumar Sharma
- **GitHub Repository:** [https://github.com/adishxm/MARCUS-1](https://github.com/adishxm/MARCUS-1)
- **Hugging Face Profile:** [https://huggingface.co/adishxm-ai](https://huggingface.co/adishxm-ai) *(profile link; no MARCUS-1 model repositories are published yet)*
- **Key Documents:** [`AGENTS.md`](AGENTS.md) · [`.brain/START-HERE.md`](.brain/START-HERE.md) · [`.brain/CONSTITUTION.md`](.brain/CONSTITUTION.md) · [`.brain/PROJECT.md`](.brain/PROJECT.md) · [`.brain/ROADMAP.md`](.brain/ROADMAP.md) · [`.brain/validators/README.md`](.brain/validators/README.md)
