# MARCUS-1 Master Development Roadmap (`P00`–`P59`)

**Document ID:** `ROADMAP-001`  
**Phase / Task:** `P06` (Research Governance Foundation) / `TASK-005A`  
**Status:** `ACTIVE PLANNING DOCUMENT` (`P00`–`P05` historically reported completed pending evidence verification; `P06` & `P07` completed `2027-01-01`; `P08` **active** — `TASK-001` & `TASK-002` completed at `49d293f`/`568f490`, `TASK-003`–`TASK-005` planned; `P09`–`P59` planned/future)<br>
**Branch Reference:** `research/brain-controller` (verify live via `git status -sb; git log --oneline -n 10`)<br>
**Alignment:** `.brain/CONSTITUTION.md` (`v1.0.0`, 9 ratified policies), `.brain/PROJECT.md`, `.brain/START-HERE.md`, `.brain/schemas/*.schema.json`  

> **Epistemic Discipline:** No future phase (`P07`–`P59`) is marked completed, and **no acceptance evidence is fabricated**. Historical milestones (`P00`–`P05`) are recorded as *historically reported completed — subject to evidence verification* until verified `evidence_ids` are logged. All model sizes and ~5–6h main training targets remain **provisional / benchmark-driven** (`PROJECT.md` Sec. 4).

---

## 1. Roadmap Overview & Tiering Rules

| Classification | Meaning | Blocks `P42` (First Trained `Base`)? | Blocks `P56` (First Public Release)? |
| :--- | :--- | :---: | :---: |
| **Core-Pretrain (`CORE`)** | Strictly required to safely implement, verify, and pretrain `MARCUS-1 Base` from random init. | **Yes** | **Yes** |
| **Core-Release (`REL`)** | Required to reproduce, package, audit, and publicly release `Base` (`Policy #8`). | No | **Yes** |
| **Optional (`OPT`)** | Valuable quality/DX/analysis enhancement; **never** blocks `P42` or `P56`. | **No** | **No** |
| **Future (`FUT`)** | Long-term post-release research (`Instruct`, `Code`, `Math`, `XL`, `1B`, Studio, Android, loop). | **No** | **No** |

### 1.1 Model Family Roadmap Preserved (`PROJECT.md` Sec. 4, `[PROPOSED]`)

- **Local Pretraining Lineage:** `Pico` (`250K–1M`, `P38`) → `Nano` (`1M–5M`, `P39`) → `Micro` (`5M–10M`, `P40`) → `Mini` (`10M–20M`, fallback/comparison candidate) → **`Base` (`20M–40M`, initial primary public release candidate, `P42`)** → `Plus` (`50M–75M`, `P59`) → `Research` (`100M–125M`, `P59`).
- **Long-Term Research Variants (`[FUTURE]`):** `Instruct`, `Code`, `Math` (piloted in `P47`), `XL` (`>125M`, `P59`), `1B` (`P59`).
- **Sizing Rule:** Final parameter count and architecture are selected strictly from measured benchmarks (`P35`, `P39`, `P40`) — **never assume larger parameter counts automatically yield better quality.**

### 1.2 Ratified Governance Policies Enforced Across Phases (`[APPROVED RULE]`)

- `Policy #1` (`≥8 GiB` free on `C:`): `P04`, `P10`, `P20`, `P23`, `P33`, `P34`, `P38`–`P42`.
- `Policy #2` (`≤15 min` GPU outside approved batch): `P35`, `P38`.
- `Policy #3` (`≤1 GiB` writes outside approved batch): `P23`, `P33`, `P38`.
- `Policy #4` (autonomous inside approved experiment budget): `P39`, `P40`, `P59`.
- `Policy #5` (retain best & latest checkpoints): `P33`, `P34`, `P37`, `P42`.
- `Policy #6` (permanently preserve failed experiment reports): `P08`, `P11`, `P36`–`P42`, `P59`.
- `Policy #7` (explicit owner approval for main pretraining): **`P41` → `P42` gate**.
- `Policy #8` (explicit owner approval for public model releases): **`P55` → `P56` gate**.
- `Policy #9` (explicit owner approval for financial expenditure): Any paid cloud/API step (e.g., `P59` `XL`/`1B` if ever pursued).

---

## 2. Dependency Architecture & DAG Diagram

```mermaid
flowchart LR
  subgraph B1["P00-P05 Foundation (Hist.)"]
    P00[P00 Init] --> P01[P01 Hardware] --> P02[P02 Venv] --> P03[P03 Torch+CUDA]
    P01 --> P04[P04 Disk]
    P02 --> P04
    P00 --> P05[P05 Brain Dirs]
  end

  subgraph B2["P06-P11 Governance & Infra"]
    P06["P06 Governance (COMPLETED)"] --> P07["P07 Layout+License (COMPLETED)"] --> P08["P08 brain.py (ACTIVE)"]
    P08 --> P09["P09 CI (OPT)"]
    P03 --> P10["P10 Profiling+Temp+Energy"]
    P04 --> P10
    P06 --> P10
    P08 --> P11[P11 Tracking+Lineage]
  end

  subgraph B3["P12-P17 Education (Parallel)"]
    P12[P12 Python] --> P13[P13 NumPy] --> P14[P14 LinAlg] --> P15[P15 Prob+Info] --> P16[P16 Calc+Backprop] --> P17[P17 PyTorch+CUDA]
  end

  subgraph B4["P18-P23 Data & Tokenizer"]
    P08 --> P18[P18 Data+License] --> P19[P19 Splits+Dedup] --> P20[P20 Clean+Quality] --> P21[P21 Tokenizer] --> P22[P22 Fertility+Hinglish] --> P23[P23 Token Shards]
  end

  subgraph B5["P24-P29 Transformer"]
    P17 --> P24[P24 Embed+Norm] --> P25[P25 RoPE/Pos] --> P26[P26 Causal Attn] --> P27[P27 MLP+Block] --> P28[P28 Full Model]
    P28 --> P29["P29 Arch Viz (OPT)"]
  end

  subgraph B6["P30-P35 Training Engine"]
    P23 --> P30[P30 Loss+Baselines]
    P28 --> P30 --> P31[P31 AdamW+LR] --> P32[P32 AMP+BatchOpt]
    P31 --> P33[P33 Checkpoints] --> P34[P34 Pause+Resume] --> P35[P35 Auto-Size Bench]
    P32 --> P34
  end

  subgraph B7["P36-P41 Verify & Pilots"]
    P31 --> P36[P36 Math+Grad Tests] --> P37[P37 Recovery Drill] --> P38[P38 Pico Smoke] --> P39[P39 Nano Ablations] --> P40[P40 Micro Prototype] --> P41["P41 GATE: Pre-Flight"]
    P35 --> P38
    P35 --> P41
  end

  subgraph B8["P42-P47 Main Train & Eval"]
    P41 --> P42["P42 GATE: Base Pretrain"] --> P43[P43 Quant Eval] --> P44[P44 Domain Probes]
    P43 --> P45[P45 Memorization]
    P44 --> P46[P46 Indep. Eval Audit]
    P45 --> P46 --> P47["P47 SFT Pilots (OPT)"]
  end

  subgraph B9["P48-P53 Studio & Edge (OPT)"]
    P28 --> P48["P48 Offline CLI (OPT)"]
    P33 --> P48
    P34 --> P49["P49 Live Viz (OPT)"]
    P48 --> P50["P50 Heatmaps+Probs (OPT)"]
    P48 --> P51["P51 Compare Lab (OPT)"]
    P43 --> P51
    P48 --> P52["P52 Quant/ONNX/GGUF (OPT)"]
    P46 --> P52 --> P53["P53 Android+Studio (FUT)"]
  end

  subgraph B10["P54-P59 Release & Future"]
    P46 --> P54[P54 Repro+Report] --> P55[P55 HF Package] --> P56["P56 GATE: Public Release"]
    P54 --> P57["P57 Docs+Notebooks (OPT)"]
    P54 --> P58["P58 Paper (OPT)"]
    P56 --> P59["P59 Loop+Plus/XL/1B (FUT)"]
  end

  P03 --> P06
  P04 --> P06
  P05 --> P06
  P02 --> P12
  P03 --> P17
  P12 --> P21
  P15 --> P21
  P13 --> P23
  P22 --> P24
  P14 --> P25
  P15 --> P26
  P16 --> P27
  P10 --> P32
  P10 --> P34
  P10 --> P35
  P08 --> P33
  P11 --> P39
  P19 --> P45
  P22 --> P43
  P07 --> P55
```

*(Diagram shows core dependency flow; exact mandatory vs optional dependency lists for all 60 phases are authoritative in Section 3.)*

### 2.1 Critical Paths & Key Gates

- **Critical Path to First Independently Trained `Base` Model (`P42`, `27 nodes / 26 edges`, Governance + Data + Tokenizer + Model + Engine):**  
  `P00 → P01 → P02 → P03 → P06 → P07 → P08 → P18 → P19 → P20 → P21 → P22 → P24 → P25 → P26 → P27 → P28 → P30 → P31 → P32 → P34 → P35 → P38 → P39 → P40 → P41 → P42`
  - *(Note: The owner education stream `P02 → P12 → P13 → P14 → P15 → P16 → P17` runs **in parallel** and joins at `P24`, keeping it off the longest-hop critical path!)*
- **Critical Path to First Public Release (`P56`, `33 nodes / 32 edges`):**  
  Extends `P42` via `P42 → P43 → P44 (‖ P45) → P46 → P54 → P55 → P56`.
- **Human Approval Checkpoints:**
  - `P07` (root license `UD-001` & repo layout `UD-011`)
  - `P18` (dataset license/download approval `UD-002`)
  - `P39` / `P40` (Bounded Experiment Plan approval if batch > `15 min` GPU or > `1 GiB` writes, `Policies #2–#4`)
  - **`P41 → P42`** (**explicit owner approval for main pretraining, `Policy #7`**)
  - **`P55 → P56`** (**explicit owner approval for public model release, `Policy #8`**)
  - `P59` (explicit owner approval for any paid compute, **`Policy #9`**)
- **Research Decision Checkpoints:** `P07` (`UD-001`, `UD-011`), `P18` (`UD-002`), `P21` (`UD-003`), `P22` (`UD-014`), `P35` (`UD-005`, `UD-006`), `P40` (`UD-004`, `UD-007`, `UD-008`), `P55` (`UD-009`).
- **Hardware-Dependent Phases:** `P01`, `P03`, `P04`, `P10`, `P17`, `P32`, `P34`, `P35`, `P37`, `P38`, `P39`, `P40`, `P42`, `P43`, `P48`, `P52`, `P53`.
- **High-Value Parallelizable Streams:**
  1. `P12`–`P16` (Python/NumPy/Math) alongside `P07`–`P11` (Infrastructure/Profiling/Tracking) and `P18`–`P20` (Data survey/cleaning).
  2. `P09` (GitHub CI) alongside `P10`–`P11` and `P12`–`P17`.
  3. `P29` (Arch viz) alongside `P30`–`P36`.
  4. `P44` (Domain probes) alongside `P45` (Memorization audit).
  5. `P48`–`P51` (CLI/Studio/viz) alongside `P54`–`P56` (Report/HF release).
  6. `P57` (Website/notebooks) and `P58` (Paper) alongside `P55`–`P56` or after `P56`.

---

## 3. Complete 60-Phase Specification (`P00`–`P59`)

> **Legend for Table Columns:**  
> - **Deps:** `M:` = mandatory predecessor phase IDs · `O:` = optional dependency IDs (non-blocking).  
> - **Tier:** `CORE` / `REL` / `OPT` / `FUT`.  
> - **Resources:** `CPU` = lightweight CPU/local · `GPU-S` = short GPU (`≤15 min`, `Policy #2`) · `GPU-B` = bounded batch (`Policy #4`) · `GPU-L` = main run (`Policy #7`).  
> - **Rev:** `Y` = independent review required · `O` = owner approval gate · `N` = self-check sufficient.

### 3.1 `P00`–`P05` — Project & Environment Foundation *(Historically Reported Completed — Pending Evidence Verification)*

| ID | Title | Tier | Status | Deps (`M:` / `O:`) | Purpose & Deliverables | Learning Objectives | Acceptance Criteria & Evidence | Rev / Res / Owner | Failure & Recovery |
| :--- | :--- | :---: | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `P00` | Project Charter & Repo Init | CORE | Hist.* | None | Initialize GitHub repo `adishxm/MARCUS-1`, default branch, initial `README.md` & `.gitignore` (`cc42408`). | Git basics: commits, branches, remotes. | Repo reachable, initial commit exists; evidence: `git log` check (`EV-*` TBD). | `N` / `CPU` / Owner sets vision | Broken repo → re-clone / verify remote URL. |
| `P01` | Hardware & Windows 11 Audit | CORE | Hist.* | `M: P00` | Record OS, CPU, RAM, RTX 4050 (`6141 MiB`), driver baseline. | Hardware bottlenecks for ML vs C systems. | Baseline hardware snapshot recorded; evidence: CIM/`nvidia-smi` output log. | `N` / `CPU` / Owner confirms machine | Missing driver info → rerun read-only query. |
| `P02` | Python 3.12 `.venv` Setup | CORE | Hist.* | `M: P01` | Create isolated `.venv` (`Python 3.12.16`), flag system Python `3.10.11` trap. | Virtual envs vs global PATH; C toolchain analogy. | `.\.venv\Scripts\python.exe --version` prints `3.12.16`; evidence: command log. | `N` / `CPU` / Owner tests activation | Wrong Python → invoke explicit `.venv` path. |
| `P03` | PyTorch & CUDA 13.2 Check | CORE | Hist.* | `M: P02` | Verify `torch 2.16.0+cu132`, CUDA `13.2`, `numpy`, `huggingface_hub`; record `requirements.txt` (`e287ffc`). | Runtime vs driver CUDA; pinned lockfiles. | `torch.cuda.is_available() == True`; `requirements.txt` committed; evidence: smoke test log. | `N` / `GPU-S` / Owner runs CUDA check | CUDA false → reinstall/check driver without wiping repo. |
| `P04` | Storage & Hygiene Baseline | CORE | Hist.* | `M: P01, P02` | Check `C:` free space (`26.47 GiB` baseline) and `.venv` footprint (`3.26 GiB`). | Disk planning for weights/optimizer states/data. | Live disk check logged; `≥8 GiB` reserve noted; evidence: `Get-PSDrive C` output. | `N` / `CPU` / Owner reviews disk budget | Low space → stop downloads; owner clears external files. |
| `P05` | `.brain/` Scaffold Creation | CORE | Hist.* | `M: P00` | Create 19 structured `.brain/` subdirectories separating specs, runs, failures, lessons, reviews. | Research repo organization vs ad-hoc folders. | All 19 dirs present on disk; evidence: directory listing log. | `N` / `CPU` / Owner reviews layout | Missing dir → recreate non-destructively. |

### 3.2 `P06`–`P11` — Research Infrastructure & Governance

| ID | Title | Tier | Status | Deps (`M:` / `O:`) | Purpose & Deliverables | Learning Objectives | Acceptance Criteria & Evidence | Rev / Res / Owner | Failure & Recovery |
| :--- | :--- | :---: | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `P06` | Governance, Hygiene, Schemas & Roadmap | CORE | **Completed** (`2027-01-01`) | `M: P00, P01, P02, P03, P04, P05` | Deliver `CONSTITUTION.md`, `PROJECT.md`, `START-HERE.md` (`5c88169`), `.gitignore` (`e9203a5`), `AGENTS.md` (`13d88d7`), 8 JSON schemas (`d1f9767`), `ROADMAP.md` (`09d3c79`), `phase.schema.json` v1.1.0 (`7f13c54`), 60 phase records (`352f3c5`), reconcile (`TASK-005D`, `86ba715`), `TASK-006` templates (`8bc1fae`), and `TASK-007` static governance validation + independent review (`1accf07`, `cbb0ad7`, `bdf381c`; `REV-001` / `EV-004` — distinct from runtime `brain.py` in `P08`). | Research methodology, governance, JSON Schema contracts. | All 9 policies ratified; `93/93` ignore tests; Draft 2020-12 check; DAG validated; `TASK-006` templates validated; `TASK-007` static audit & review `PASS` (`REV-001` / `EV-004`); owner approved closure `2027-01-01`. | `Y+O` / `CPU` / Owner ratified & closed `P06` | Review findings → revise via `-R#` patches without rewriting history. |
| `P07` | Repo Layout, License (`UD-001`) & Packaging Spec | CORE | **Completed** (`2027-01-01`) | `M: P06` | Document Apache-2.0 source-code license (`ADR-001`, `LICENSE`; weights deferred pending `P18`/`UD-002`), decide `src/`/`tests/`/`configs/` layout (`ADR-002`/`UD-011`), update `README.md`, draft `pyproject.toml` spec (`62868da`). | Python packaging, SPDX licensing, repo modularity. | Accepted ADRs (`ADR-001`, `ADR-002`); `LICENSE` & `README.md`; `pyproject.toml` spec; licensing boundaries & deferred weight licensing preserved (`TASK-004B`, `61151b1`); `REV-002` `PASS` / `EV-005`; owner approved closure `2027-01-01`. | `Y+O` / `CPU` / Owner approved ADRs, clarification & `P07` closure | License conflict with datasets → amend via new ADR before `P18`. |
| `P08` | Brain Controller & Validator (`brain.py`) | CORE | **Active** (`TASK-001`, `TASK-002` done) | `M: P06, P07` | Implement CLI/validator validating all 8 schemas, cross-file IDs, SHA-256 digests, `Policy #1`–`#9` gates, approval-ref authenticity, and cycle checks (`TASK-001` `SPEC-001` `v1.0.0` at `49d293f`; `TASK-002` foundation & static validator `v1.0.1` at `568f490`; `TASK-003`–`TASK-005` planned). | Writing clean CLI tools, schema validation, defensive invariants. | Passes unit tests for valid/invalid records, approval bypass, cycle detection, and budget sums; evidence: test log + `REV-*`. | `Y` / `CPU` / Owner reviews 10-part lesson | Schema mismatch → add migration note; never delete historical records. |
| `P09` | Automated Test Harness & GitHub CI (`F17`) | OPT | Planned | `M: P07, P08` | Configure test runner & CPU-only GitHub Actions CI checking syntax, schemas, ignore rules, and unit tests. | CI pipelines, deterministic headless testing, secret-safe workflows. | CI workflow green on branch PR; zero secrets or GPU deps; evidence: CI run output. | `N` / `CPU` / Owner inspects workflow | Flaky/slow CI → pin versions, isolate CPU fast suite. |
| `P10` | Hardware Profiling, Thermal & Energy Toolkit (`F02, F05, F27`) | CORE | Planned | `M: P03, P04, P06` | Build profiler logging GPU clocks, VRAM allocated/reserved, temperature (`nvidia-smi`), throttling flags, and estimated Wh/energy (`F27`). | CUDA execution timing, thermal throttling, power/energy math. | Accurate benchmark report on toy matmul; temp/VRAM logged safely; evidence: `EV-*` profile JSON. | `N` / `GPU-S` / Owner watches laptop thermals | NVML/temp unavailable → fall back to `nvidia-smi` CSV or mark `UNMEASURED`. |
| `P11` | Experiment Tracking & Lineage Scaffold (`F28`) | CORE | Planned | `M: P08` · `O: P10` | Standardize run-card creation, config hashing, seed logging, reproducibility bundle, and model lineage graph generator (`F28`). | Scientific reproducibility, experiment provenance, DAG lineage. | Dry-run creates valid `experiment.schema.json` + `evidence.schema.json` records; evidence: validator pass. | `Y` / `CPU` / Owner audits sample run card | Corrupt run log → keep intact, mark `invalid`/`failed` per `Policy #6`. |

### 3.3 `P12`–`P17` — Python, Mathematics & PyTorch Education

| ID | Title | Tier | Status | Deps (`M:` / `O:`) | Purpose & Deliverables | Learning Objectives | Acceptance Criteria & Evidence | Rev / Res / Owner | Failure & Recovery |
| :--- | :--- | :---: | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `P12` | Python Essentials for C Programmers | CORE | Planned | `M: P02` | Interactive guide + small exercises covering references, mutability, dicts, comprehensions, dataclasses, iterators, context managers, typing. | **Python** bridged directly from C pointers/structs/memory. | Exercises pass assertions; owner completes manual quiz; evidence: exercise output + lesson in `.brain/lessons/`. | `N` / `CPU` / Owner writes/runs code | Confusion on aliasing/mutability → trace object IDs step by step. |
| `P13` | NumPy Arrays, Strides & Broadcasting | CORE | Planned | `M: P12` | Vectorized array ops, dtype sizes, row-major memory layout, views vs copies, broadcasting exercises. | **NumPy**, contiguous memory, stride math vs C 2D arrays. | Vectorized matmul/mean/norm match naive loops (`atol=1e-6`); evidence: test output + lesson. | `N` / `CPU` / Owner predicts shapes | Hidden copy/shape bug → print `.shape`, `.strides`, `.base`. |
| `P14` | Linear Algebra for Neural Networks | CORE | Planned | `M: P13` | Implement dot products, projections, norms, cosine similarity, matrix multiplication, 2D rotation matrices. | **Linear algebra** (geometric + matrix views) for attention/RoPE. | Verified numerical examples match NumPy; owner solves 2×2/3×3 by hand; evidence: script + lesson. | `N` / `CPU` / Owner hand-computes examples | Transpose/dim error → annotate every axis `(M, K) @ (K, N)`. |
| `P15` | Probability, Information Theory & Loss | CORE | Planned | `M: P13, P14` | Implement numerically stable softmax, cross-entropy, entropy, KL divergence, perplexity, **bits per byte (BPB)**. | **Probability**, **evaluation** math (PPL vs BPB). | Stable softmax survives large logits (`+1000`); BPB conversion verified on toy text; evidence: test log. | `N` / `CPU` / Owner traces log-sum-exp | Overflow/NaN → subtract row max before `exp`. |
| `P16` | Calculus, Chain Rule & Manual Backprop | CORE | Planned | `M: P14, P15` | Build a tiny scalar/tensor autograd engine in pure Python/NumPy implementing a 2-layer MLP + finite-difference gradient check. | **Calculus**, **neural networks**, **backpropagation** (DAG reverse topo sort). | Analytic grads match numerical finite diff (`<1e-5`); toy XOR/curve loss drops; evidence: test log. | `N` / `CPU` / Owner derives 1 step by hand | Sign/shape grad bug → verify per-op Jacobian on 2×2 matrix. |
| `P17` | PyTorch, CUDA Tensors & Memory (`F29` intro) | CORE | Planned | `M: P03, P12, P16` | Build minimal `nn.Module` on GPU; measure fp32 vs bf16 vs fp16 tensor bytes, activation/optimizer VRAM, and introduce educational notebooks (`F29`). | **PyTorch**, **CUDA**, **GPU memory management**. | Pure-NumPy MLP matches PyTorch grads; VRAM formula matches `torch.cuda.max_memory_allocated`; evidence: log + notebook. | `N` / `GPU-S` / Owner runs VRAM test | OOM/dtype error → drop batch size; log exact PyTorch traceback. |

### 3.4 `P18`–`P23` — Dataset Engineering & Independent Tokenizer

| ID | Title | Tier | Status | Deps (`M:` / `O:`) | Purpose & Deliverables | Learning Objectives | Acceptance Criteria & Evidence | Rev / Res / Owner | Failure & Recovery |
| :--- | :--- | :---: | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `P18` | Dataset Survey, Licensing & Provenance (`UD-002`) | CORE | Planned | `M: P06, P08` · `O: P11` | Select permissively licensed English, Hinglish, story, chat, Python/C code, math, reasoning sources; write `dataset.schema.json` manifests **before download** or tokenizer fitting (no dataset approved yet). | **NLP** data ethics, SPDX licenses, dataset curation. | Every candidate has verified SPDX license, revision, footprint, PII risk, and redistribution rights (including derived weights/tokenized shards) before acquisition or tokenizer fitting; `UD-001` weight licensing remains deferred until `UD-002` review completes; `ADR` accepts `UD-002`; evidence: manifests + `REV-*`. | `Y+O` / `CPU` / Owner approves downloads | Ambiguous license → reject source; pick clean alternative. |
| `P19` | Document-Level Splitting & Dedup Guardrails | CORE | Planned | `M: P18` | Implement exact SHA-256 + near-duplicate (n-gram/MinHash) deduplication and **document/source-level** `train`/`val`/`test` splitting. | **Evaluation** isolation, leakage & contamination prevention. | Zero exact overlap across splits; synthetic duplicate test catches planted leaks; evidence: audit JSON. | `Y` / `CPU` / Owner checks split report | Cross-split leak → fix split key, re-run before tokenization. |
| `P20` | Cleaning, Normalization & Quality Scoring (`F14`) | CORE | Planned | `M: P19` | Clean encoding/markup/PII heuristics, preserve code whitespace/math symbols, implement deterministic quality scorer (`F14`), inspect Hinglish Romanization. | **NLP** text hygiene, Hinglish code-mixing challenges. | Before/after diff samples across all 7 domains; scorer metrics logged; disk stays `≥8 GiB` free; evidence: `EV-*`. | `Y` / `CPU` / Owner inspects sample docs | Over-aggressive filter wipes code/Hinglish → tune rules per domain. |
| `P21` | Independent Tokenizer (`F01`, `UD-003`) | CORE | Planned | `M: P12, P15, P20` | Design & train custom byte-level BPE (or Unigram) **strictly on `train` split** (zero external merges/vocab); record special tokens & SHA-256. | **Tokenization** (BPE merge trees/heaps in C DSA analogy). | Round-trip encode→decode verified; train-only provenance proven; SHA-256 logged; evidence: unit tests + manifest. | `Y+O` / `CPU` / Owner chooses vocab (`UD-003`) | `<unk>`/UTF-8 loss → enforce byte-level fallback; retrain from scratch. |
| `P22` | Fertility, Round-Trip & Hinglish Audit (`UD-014`) | CORE | Planned | `M: P21` | Benchmark tokens/char & fertility across English, Hinglish, Python, C, math, reasoning; compare candidate vocab sizes (`4k`/`8k`/`16k`). | Embedding-cost vs sequence-compression tradeoff; `RQ2`, `RQ4`. | Fertility table + Hinglish normalization decision (`UD-014`) logged; evidence: `BM-*` report. | `Y` / `CPU` / Owner reads sample splits | Excessive fragmentation on Hinglish/code → adjust regex/vocab in `P21`. |
| `P23` | Binary Token Shards & Memmap Loader | CORE | Planned | `M: P13, P20, P22` | Pack pre-split docs into disk-safe `uint16`/`uint32` memmap shards (`train`/`val`/`test`) with zero boundary leakage and exact manifest hashes. | Binary file I/O, `mmap` vs RAM loading, `Policy #1`/`#3`. | Deterministic batching verified; zero cross-split mixing; disk reserve `≥8 GiB`; evidence: shard SHA-256 + tests. | `N` / `CPU` / Owner inspects disk usage | Shard overflow/endian bug → check `vocab_size < 65535` for `uint16`. |

### 3.5 `P24`–`P29` — Transformer Architecture Implementation

| ID | Title | Tier | Status | Deps (`M:` / `O:`) | Purpose & Deliverables | Learning Objectives | Acceptance Criteria & Evidence | Rev / Res / Owner | Failure & Recovery |
| :--- | :--- | :---: | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `P24` | Embeddings, `RMSNorm`/`LayerNorm` & Linear | CORE | Planned | `M: P17, P22` | Implement token embedding lookup, `RMSNorm` & `LayerNorm`, configurable bias-free linear layers in plain PyTorch with specs first. | **Embeddings**, normalization math, stability. | Shape/dtype/grad checks pass; norm output mean/RMS verified; evidence: test log + lesson. | `N` / `CPU` / Owner predicts shapes | Zero/NaN variance → add `eps` inside `rsqrt`. |
| `P25` | Positional Encoding (RoPE vs Learned) | CORE | Planned | `M: P14, P24` | Implement RoPE (`cos`/`sin` cache) and learned absolute positional embedding baseline for `RQ5` comparison. | **Linear algebra** rotations, relative position inner product. | Rotation norm preserved (`‖R(θ)x‖ ≈ ‖x‖`); relative-shift property tested; evidence: test log. | `N` / `CPU` / Owner verifies 2D rotation | Wrong pair interleaving → test explicit 4D hand-computed vector. |
| `P26` | Causal Self-Attention, MHA/GQA & SDPA | CORE | Planned | `M: P14, P15, P25` | Implement **both** naive explicit causal attention (educational reference) and PyTorch SDPA path supporting MHA/GQA + optional KV cache. | **Attention** (`QK^T/√d_k`), causal masking, GQA memory savings. | SDPA matches naive path (`atol<1e-4` fp32); **future-token perturbation test** yields zero change in past logits; evidence: test log. | `Y` / `CPU` / Owner walks through attention | Causal mask leak → fail CI/suite immediately; log in `.brain/failures/`. |
| `P27` | FFN (SwiGLU vs GELU) & Residual Block | CORE | Planned | `M: P16, P24, P26` | Implement `SwiGLU` & `GELU` MLP alternatives and pre-norm residual Transformer block with clean residual scaling. | **Transformers**, gating intuition, gradient highways. | Parameter count formula matches actual; residual grads remain non-vanishing; evidence: test log. | `N` / `CPU` / Owner compares param counts | Blown hidden dim → align `d_ff` to multiple of 64/128. |
| `P28` | Full Decoder-Only Transformer & Random Init | CORE | Planned | `M: P27` | Assemble full configurable model (`Pico`–`Research`), optional weight tying, **explicit seeded random init** (zero pretrained weights), `model.schema.json` card export. | End-to-end Transformer tensor flow, initialization math. | Identical seed → identical weights; different seeds → distinct; forward/backward shapes pass on `Pico`; evidence: unit tests + `REV-*`. | `Y` / `GPU-S` / Owner reads 10-part lesson | Non-deterministic init → audit all RNG seeding & parameter init loop. |
| `P29` | Architecture Visualization (`F11`) | OPT | Planned | `M: P28` | Generate readable layer/shape/param/FLOP diagrams (SVG/Mermaid/text table) from model configs. | Visualizing Transformer compute & parameter distribution. | Matches actual parameter counts & shapes on `Pico`/`Base` configs; evidence: generated diagram. | `N` / `CPU` / Owner explores diagrams | Mismatched diagram → compute directly from `named_parameters()`. |

### 3.6 `P30`–`P35` — Training Engine

| ID | Title | Tier | Status | Deps (`M:` / `O:`) | Purpose & Deliverables | Learning Objectives | Acceptance Criteria & Evidence | Rev / Res / Owner | Failure & Recovery |
| :--- | :--- | :---: | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `P30` | Loss, Label Shift & Naive Baselines | CORE | Planned | `M: P15, P23, P28` | Implement shifted cross-entropy loss (`ignore_index` safe), exact PPL & **BPB** evaluators, plus uniform & bigram baselines. | **Evaluation** math, off-by-one prevention, baseline rigor. | Hand-verified 4-token shift loss; BPB invariant across tokenizer rescaling test; baselines logged; evidence: tests + `EV-*`. | `Y` / `CPU` / Owner checks 1-step shift | Label-shift bug (reads own target!) → test on deterministic sequence. |
| `P31` | Optimizer (`AdamW`), LR Schedule & Clipping | CORE | Planned | `M: P16, P30` | Implement parameter-group `AdamW` (no decay on norms/biases), linear warmup + cosine decay, grad accumulation, grad clipping. | **Optimization**, Adam moments, effective batch size math. | Grad-accum `K×b` matches single `Kb` step (`atol`); LR curve verified step-by-step; evidence: test log. | `N` / `CPU` / Owner plots LR schedule | Mean reduction mismatch in accum → divide loss by `grad_accum_steps`. |
| `P32` | Mixed Precision & Batch-Size Optimizer (`F04`) | CORE | Planned | `M: P10, P17, P31` | Implement `bf16` / `fp16+GradScaler` / `fp32` modes (`RQ7`) + automatic safe micro-batch probe keeping VRAM headroom (`F04`). | **GPU memory management**, fp16 vs bf16 range/precision. | Finds largest OOM-free micro-batch with safety buffer; stability check passes; evidence: benchmark log. | `N` / `GPU-S` / Owner compares precisions | `torch.compile` breaks on Windows → disable gracefully; log finding. |
| `P33` | Checkpoint Engine & Recovery (`F06`, `Policy #5`) | CORE | Planned | `M: P08, P31` | Atomic temp-write→rename saves bundling weights, optimizer, scheduler, RNG states, step/tokens, config hash, SHA-256; enforce **best + latest** retention (`Policy #5`). | Atomic persistence, crash safety, RNG restoration. | Save→reload yields exact metadata/hash match; never corrupts existing latest on simulated crash; evidence: unit tests. | `Y` / `CPU` / Owner inspects disk layout | Interrupted write → atomic rename leaves prior checkpoint intact. |
| `P34` | Pause, Resume & Safety Guards (`F05, F07`) | CORE | Planned | `M: P10, P32, P33` | Implement graceful `Ctrl+C`/flag pause & resume (`F07`), thermal throttling throttle/stop (`F05`), and live `C:` `≥8 GiB` free-space guard (`Policy #1`). | Signal handling, safe long-run systems engineering. | Graceful pause saves valid resumable checkpoint; low-disk simulation triggers clean abort; evidence: test log. | `N` / `GPU-S` / Owner triggers manual pause | Hard kill/power cut → resume from last atomic checkpoint; log loss gap. |
| `P35` | Hardware Benchmark & Auto-Size Selector (`F03`) | CORE | Planned | `M: P10, P28, P32, P34` | Measure tokens/sec, peak VRAM, step time across `Pico`/`Nano`/`Micro`/`Mini`/`Base`/`Plus`/`Research` candidates; rank feasible configs for ~5–6h target (`F03`, `UD-005`/`UD-006`). | Compute-optimal scaling (Chinchilla vs overtraining) on real hardware. | Complete measured table (zero guesses!) recommending candidate `Base` configs; evidence: `BM-*` + `ADR`. | `Y` / `GPU-S` / Owner reviews tradeoffs | OOM on larger tiers → record exact OOM boundary in `.brain/failures/`. |

### 3.7 `P36`–`P41` — Verification & Experimental Research

| ID | Title | Tier | Status | Deps (`M:` / `O:`) | Purpose & Deliverables | Learning Objectives | Acceptance Criteria & Evidence | Rev / Res / Owner | Failure & Recovery |
| :--- | :--- | :---: | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `P36` | Mathematical, Causality & Determinism Suite | CORE | Planned | `M: P28, P30, P31` | Exhaustive correctness checks: finite-diff gradients on tiny model, causal invariance, mask padding, weight-tying grads, deterministic seed replay. | Rigorous scientific testing of ML systems. | 100% pass on CPU + CUDA; zero NaN/Inf; zero future-token leak; evidence: `EV-*` + `REV-*`. | `Y` / `GPU-S` / Owner inspects failures | Any failed invariant blocks `P37`–`P42`; log root cause in `.brain/failures/`. |
| `P37` | Checkpoint Restoration & Recovery Drill | CORE | Planned | `M: P33, P34, P36` | Train N steps uninterrupted vs stop at N/2, reload from disk, resume to N; compare weights, optimizer state, RNG, and loss curve. | Proving resumability *before* risking a 5–6h run. | Resumed loss/weights match uninterrupted run within documented CUDA tolerance; evidence: `EV-*`. | `Y` / `GPU-S` / Owner approves readiness | Divergence on resume → inspect RNG/dataloader position/GradScaler state. |
| `P38` | `MARCUS-1 Pico` (`250K–1M`) Smoke Training | CORE | Planned | `M: P35, P36, P37` | First end-to-end random-init training (`≤15 min` GPU, `≤1 GiB` writes, `Policies #2/#3`): overfit tiny subset + beat uniform/bigram on small val slice. | End-to-end training loop debugging & loss diagnostics. | Loss reaches near-zero on memorizable micro-batch; beats naive baseline on val; clean `experiment` record; evidence: `EV-*`. | `Y` / `GPU-S` / Owner inspects loss curve | Loss plateaus/NaN → debug LR/init/shift before scaling up. |
| `P39` | `MARCUS-1 Nano` (`1M–5M`) Ablations (`F12`) | CORE | Planned | `M: P11, P38` · `O: P29` | Owner-approved Bounded Experiment Plan (`Policy #4`): controlled one-variable ablations (`RQ2` vocab, `RQ3` mix, `RQ4` Hinglish, `RQ5` RoPE/RMSNorm/SwiGLU/GQA vs GPT-2, `RQ7` precision; `F12`). | **Research methodology**, ablations, fair compute-matched comparison, BPB. | All hypotheses pre-registered; negative results preserved (`Policy #6`); clear ablation table; evidence: `EXP-*` + `REV-*`. | `Y+O` / `GPU-B` / Owner approves budget | Divergent/OOM run → stop per early-exit rules, record in `.brain/failures/`. |
| `P40` | `MARCUS-1 Micro` (`5M–10M`) Prototype | CORE | Planned | `M: P39` | Train `Micro` prototype using winning `Nano` recipe; calibrate multi-domain mix (`UD-007`), finalize architecture (`UD-004`), SFT scope (`UD-008`), run `RQ1`/`RQ6` probes. | Reading real small-model generations & failure modes honestly. | Beats `Nano` on balanced held-out BPB under documented budget; qualitative samples + failures logged; evidence: `EXP-*`. | `Y+O` / `GPU-B` / Owner reads outputs | Domain collapse → rebalance mix & re-test on `Nano`/`Micro`. |
| `P41` | Independent Pre-Flight Review & Gate (`F13`) | CORE | Planned | `M: P35, P37, P40` | Full pre-flight audit before `Base`: clean commit, dataset/contamination sign-off, recovery drill, disk check (`≥8 GiB` buffer), thermal plan, stop criteria, independent AI/human review (`F13`). | High-stakes ML release/run gating & risk management. | `review.schema.json` verdict `pass` (zero unresolved blockers); **explicit owner approval recorded for `Policy #7`**. | `Y+O` / `CPU` / **Owner signs off `P42`** | Any blocker → stay in `P41`; fix and re-review before starting `P42`. |

### 3.8 `P42`–`P47` — Main Model Training & Independent Evaluation

| ID | Title | Tier | Status | Deps (`M:` / `O:`) | Purpose & Deliverables | Learning Objectives | Acceptance Criteria & Evidence | Rev / Res / Owner | Failure & Recovery |
| :--- | :--- | :---: | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `P42` | `MARCUS-1 Base` Main Pretraining (`20M–40M` prov.) | CORE | Planned | `M: P41` | Execute approved random-init main pretraining (flexible ~5–6h target, finalized from `P35`/`P40`) with best+latest checkpoints (`Policy #5`), thermal/disk/energy logging. | Running & monitoring real pretraining runs responsibly. | Completed (or cleanly resumed) with `owner_approval_ref` (`Policy #7`), SHA-256 hashes, full loss/VRAM/temp/energy logs, `≥8 GiB` free; evidence: `EXP-*` + `CKPT-*`. | `Y+O` / `GPU-L` / Owner monitors milestones | Crash/OOM/thermal stop → resume from latest atomic checkpoint; log `Policy #6` report if failed. |
| `P43` | Quantitative Eval & OOD Probes | REL | Planned | `M: P22, P42` | Evaluate frozen `Base` on sealed `test` split: **BPB on identical raw text**, compatible-tokenizer PPL, naive baselines, `Micro` vs `Base`, OOD arithmetic/logic (`RQ6`). | **Evaluation** rigor, generalization vs memorization. | Zero test-set tuning leak; documented compute budget; full table vs baseline; evidence: `BM-*` + `EV-*`. | `Y` / `GPU-S` / Owner checks comparisons | Metric bug found → mark prior eval `invalid`, fix & re-run transparently. |
| `P44` | Qualitative Domain Probes & Failures | REL | Planned | `M: P43` | Fixed pre-registered prompt suite across all 7 domains (English, Hinglish, story, chat, Python/C, math, constrained reasoning) — report **failures alongside successes**. | Honest error analysis & small-LM failure taxonomy. | Uncherry-picked outputs + decoding params logged; clear failure categories; evidence: `EV-*`. | `Y` / `GPU-S` / Owner grades Hinglish/code | Cherry-picking bias → use fixed seeded prompts only. |
| `P45` | Memorization & Contamination Audit (`F15`) | REL | Planned | `M: P19, P43` | Run n-gram/prefix extraction & training-vs-test overlap checks (`F15`) on frozen `Base` outputs and eval sets. | Privacy/memorization risks & post-hoc contamination audits. | Overlap & verbatim-recall rates quantified and disclosed; evidence: `EV-*` audit report. | `Y` / `GPU-S` / Owner reviews overlap | High overlap found → disclose prominently; record in `.brain/failures/`. |
| `P46` | Independent Eval Audit & Verification (`F13`) | REL | Planned | `M: P43, P44, P45` | Independent reviewer audits eval scripts, contamination checks, random-init lineage, and metric claims (`F13`). | Adversarial scientific verification. | `review.schema.json` verdict `pass` with zero unresolved blockers; evidence: `REV-*`. | `Y` / `CPU` / Owner reviews findings | Blocker found → fix/disclose and re-run affected audit. |
| `P47` | Post-Training SFT Pilots (`Instruct`/`Code`/`Math`) | OPT | Planned | `M: P46` | Optional small SFT/formatting experiments strictly atop `MARCUS-1 Base` to explore conversational/code/math gains *(does **not** block `Base` release)*. | Pretraining vs SFT objective & chat templating. | Separate eval vs `Base` on sealed prompts; zero regression hidden; evidence: `EXP-*`. | `Y+O` / `GPU-B` / Owner approves SFT data | SFT degrades base fluency → revert to `Base` checkpoint, keep negative report. |

### 3.9 `P48`–`P53` — Inference, Visualization & MARCUS Studio *(Mostly Optional / Future)*

| ID | Title | Tier | Status | Deps (`M:` / `O:`) | Purpose & Deliverables | Learning Objectives | Acceptance Criteria & Evidence | Rev / Res / Owner | Failure & Recovery |
| :--- | :--- | :---: | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `P48` | Offline Local Inference CLI (`F20`) | OPT | Planned | `M: P28, P33` | Standalone offline text generation CLI with KV cache, temperature/top-k/top-p sampling, seed control (`F20`). | **Deployment**, KV-cache ring-buffer analogy, sampling math. | Loads verified checkpoint offline with zero network calls; KV cache matches uncached logits; evidence: tests + demo log. | `N` / `GPU-S` / Owner chats with own model | KV-cache drift → compare token-by-token against full recompute. |
| `P49` | Live Training Visualization (`F08`) | OPT | Planned | `M: P34` | Lightweight local plot/dashboard reading run logs (loss, LR, grad norm, VRAM, temp, tok/s; `F08`). | Real-time observability without bloating training loop. | Displays live/replayed logs cleanly with negligible overhead; evidence: screenshot/output. | `N` / `CPU` / Owner uses during pilots | Dashboard crashes → never allowed to crash training process. |
| `P50` | Attention Heatmaps & Token Probs (`F09, F10`) | OPT | Planned | `M: P48` · `O: P42` | Tooling exporting per-layer attention heatmaps (`F09`) and top-k next-token probability breakdowns (`F10`). | Mechanistic interpretability intuition for Transformers. | Correct normalized rows summing to `1.0`; masked future weights strictly `0`; evidence: test + sample plots. | `N` / `GPU-S` / Owner inspects Hinglish/code attn | OOM on long context → limit inspection context window. |
| `P51` | Model Comparison Laboratory (`F24`) | OPT | Planned | `M: P43, P48` | Side-by-side runner comparing `Pico`/`Nano`/`Micro`/`Base` outputs, BPB, throughput, and failure rates under fixed seeds (`F24`). | Controlled comparative model analysis. | Identical prompt/decoding/compute metadata logged; evidence: comparison JSON/MD. | `N` / `GPU-S` / Owner explores scaling | Inconsistent decoding → lock shared config file. |
| `P52` | Quantization, ONNX & Cond. GGUF (`F19, F22, F23`) | OPT | Planned | `M: P46, P48` | Evaluate INT8/INT4 quantization (`F19`), ONNX export (`F22`), and conditional GGUF export (`F23`) if architecture ops are supported; measure BPB degradation & speed. | Quantization noise, graph export, operator compatibility. | Exported model loads & passes parity tolerance vs fp32/bf16; quality delta honestly reported; evidence: `EV-*`. | `Y` / `CPU` / Owner tests inference speed | Unsupported custom op → document honestly & defer GGUF. |
| `P53` | Android / Edge & MARCUS Studio UI (`F21`) | FUT | Planned | `M: P52` · `O: P50` | Experimental Android/edge inference benchmark (`F21`) and optional local Studio UI bundling chat, heatmaps, and comparisons. | Edge constraints (RAM, latency, battery), UI separation. | Runnable prototype or documented feasibility failure report; evidence: benchmark log. | `N` / `CPU` / Owner optionally tests device | Mobile OOM/thermal → scale down to `Pico`/`Nano`/`Micro` export. |

### 3.10 `P54`–`P59` — Reproduction, Publication & Future Roadmap

| ID | Title | Tier | Status | Deps (`M:` / `O:`) | Purpose & Deliverables | Learning Objectives | Acceptance Criteria & Evidence | Rev / Res / Owner | Failure & Recovery |
| :--- | :--- | :---: | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `P54` | Clean-Room Repro & Technical Report (`F16, F28`) | REL | Planned | `M: P46` · `O: P48` | Fresh-environment reproduction check (config/hash/eval replay) + automated technical report (`F16`) and finalized model lineage (`F28`). | **Scientific writing**, transparent limitations, reproducibility auditing. | Clean-clone commands verified; report cites real `EV-*`/`EXP-*` only (no invented stats); evidence: `EV-*` + report. | `Y` / `CPU` / Owner reviews prose & claims | Missing step in repro → patch docs & re-test from clean path. |
| `P55` | HF Packaging, Model Card & Hashes (`F18`, `UD-009`) | REL | Planned | `M: P07, P54` | Choose serialization (`UD-009`, e.g., `safetensors`), package weights + independent tokenizer + config + SHA-256 + synchronized Model Card (`F18`). | Model cards, safe serialization, artifact integrity. | Local clean-load test succeeds; card discloses random-init lineage, data, compute, failures, license; evidence: `EV-*` + `REV-*`. | `Y` / `CPU` / Owner checks Model Card | Corrupted/mismatched tokenizer hash → block release; repackage. |
| `P56` | Public Release Gate (`adishxm-ai` / GitHub) | REL | Planned | `M: P55` | **Explicit owner approval (`Policy #8`)**, upload verified `Base` + tokenizer to Hugging Face `adishxm-ai`, tag GitHub release, verify clean public re-download load test. | End-to-end open-source scientific release discipline. | Zero secrets/private data; owner sign-off recorded; re-downloaded weights pass checksum + smoke inference; evidence: `.brain/release/`. | `Y+O` / `CPU` / **Owner approves & signs off** | Bad upload/leak → immediately yank/rotate token & log incident. |
| `P57` | Docs Website & Educational Notebooks (`F29, F30`) | OPT | Planned | `M: P17, P54` | Polish complete C/DSA-to-LLM educational notebook series (`F29`) and static documentation site (`F30`) summarizing verified findings. | Technical communication & teaching others. | All notebooks execute cleanly top-to-bottom; site builds with zero broken links; evidence: build log. | `N` / `CPU` / Owner reviews clarity | Broken link/cell → fix via CI check before hosting. |
| `P58` | Academic Research Paper (`F26`) | OPT | Planned | `M: P46, P54` · `O: P47, P51` | Draft reproducible preprint/paper (`F26`) documenting independent small-LM pretraining, Hinglish/multi-domain tokenization, ablations, negative results, and energy/compute. | **Scientific writing**, literature comparison, honest claim scoping. | Every table/figure traces to verified `EV-*`/`EXP-*`; citations checked; independent critique logged; evidence: PDF/MD + `REV-*`. | `Y+O` / `CPU` / Owner co-authors/approves | Unsubstantiated claim → remove or downgrade to hypothesis. |
| `P59` | Autonomous Loop & Future Family (`F25`, `Plus`/`XL`/`1B`) | FUT | Planned | `M: P56` · `O: P58` | Bounded autonomous research loop (`F25`, strictly within `Policy #4`!) and roadmap planning for `Plus` (`50M–75M`), `Research` (`100M–125M`), `XL`, and `1B` (requiring `Policy #7`/`#9` approval if paid compute). | Autonomous experimentation with hard safety bounds & scaling strategy. | Each batch uses approved Bounded Experiment Plan; zero policy breaches; future tiers gated on measured evidence. | `Y+O` / `GPU-B` / **Owner sets budgets (`#4,#7,#9`)** | Budget/metric violation → auto-halt immediately, preserve failure log (`Policy #6`). |

---

## 4. Feature-to-Phase Traceability (All 30 Requested Features)

| # | Feature | Phase(s) | Tier | Blocks First `Base` (`P42`)? | Blocks First Release (`P56`)? |
| ---: | :--- | :--- | :---: | :---: | :---: |
| 01 | Custom tokenizer | `P21` (+ `P22` audit) | CORE | Yes | Yes |
| 02 | Hardware profiling | `P10` | CORE | Yes | Yes |
| 03 | Automatic model-size selection | `P35` | CORE | Yes | Yes |
| 04 | Batch-size optimization | `P32` | CORE | Yes | Yes |
| 05 | GPU temperature monitoring | `P10` (+ `P34` guard) | CORE | Yes | Yes |
| 06 | Checkpoint recovery | `P33` (+ `P37` drill) | CORE | Yes | Yes |
| 07 | Pause and resume | `P34` | CORE | Yes | Yes |
| 08 | Live training visualization | `P49` | OPT | **No** | **No** |
| 09 | Attention heatmaps | `P50` | OPT | **No** | **No** |
| 10 | Token probabilities | `P50` | OPT | **No** | **No** |
| 11 | Architecture visualization | `P29` | OPT | **No** | **No** |
| 12 | Hyperparameter experiments | `P39` | CORE | Yes | Yes |
| 13 | Independent AI review | `P41`, `P46` (`P08` validator) | CORE/REL | Yes | Yes |
| 14 | Dataset quality scoring | `P20` | CORE | Yes | Yes |
| 15 | Memorization detection | `P45` | REL | No | Yes |
| 16 | Technical report generation | `P54` | REL | No | Yes |
| 17 | GitHub CI | `P09` | OPT | **No** | **No** |
| 18 | Hugging Face packaging | `P55` | REL | No | Yes |
| 19 | Quantization | `P52` | OPT | **No** | **No** |
| 20 | Offline inference | `P48` | OPT | **No** | **No** |
| 21 | Android inference experiments | `P53` | FUT | **No** | **No** |
| 22 | ONNX export | `P52` | OPT | **No** | **No** |
| 23 | Conditional GGUF export | `P52` | OPT | **No** | **No** |
| 24 | Model comparison laboratory | `P51` | OPT | **No** | **No** |
| 25 | Autonomous research loop | `P59` | FUT | **No** | **No** |
| 26 | Academic research paper | `P58` | OPT | **No** | **No** |
| 27 | Training energy estimation | `P10` (logged in `P42`) | CORE | Yes | Yes |
| 28 | Model lineage | `P11` (scaffold), `P54` (final) | CORE/REL | Yes | Yes |
| 29 | Educational notebooks | `P17` (intro), `P57` (full) | CORE/OPT | **No** (intro in `P17`) | **No** |
| 30 | Documentation website | `P57` | OPT | **No** | **No** |

---

## 5. Research Question & Learning Progression Maps

### 5.1 Research Questions (`PROJECT.md` Sec. 9) → Phases

| RQ | Question Summary | Primary Phases | Key Evaluation Rule |
| :--- | :--- | :--- | :--- |
| **`RQ1`** | Optimal `(params, tokens, context)` for ~5–6h RTX 4050 budget | `P35`, `P40`, `P42` | Measured throughput & held-out BPB under documented compute |
| **`RQ2`** | Vocab size vs Hinglish/code/math fertility & embedding VRAM | `P21`, `P22`, `P39` | **BPB** on identical held-out raw text (never raw PPL!) |
| **`RQ3`** | Multi-domain data mixing ratio vs dilution | `P20`, `P39`, `P40` | Per-domain + macro held-out loss/BPB |
| **`RQ4`** | Hinglish normalization/exposure robustness | `P20`, `P22`, `P39`, `P44` | Raw-text BPB + human rubric on held-out Hinglish |
| **`RQ5`** | `RoPE+RMSNorm+SwiGLU+GQA` vs GPT-2 baseline | `P25`, `P26`, `P27`, `P39` | Controlled baseline, same tokenizer/budget |
| **`RQ6`** | Arithmetic & constrained reasoning OOD generalization | `P40`, `P43`, `P44`, `P47` | Unseen operand/entity exact-match probes |
| **`RQ7`** | `bf16` vs `fp16+GradScaler` vs `fp32` on RTX 4050 Windows | `P10`, `P32`, `P35`, `P39` | Tokens/sec, peak VRAM, NaN/stability rate |

### 5.2 Owner Learning Progression Map (C / DSA → Independent AI Researcher)

| Area | Phases | C / DSA Bridge |
| :--- | :--- | :--- |
| Python & NumPy | `P12`, `P13` | Pointers/structs/heap arrays → Python objects & strided contiguous `ndarray` |
| Linear Algebra, Probability & Calculus | `P14`, `P15`, `P16` | Nested loops/sums/DAGs → matmul, log-sum-exp, reverse-topo autograd |
| Neural Networks, Backprop, PyTorch & CUDA | `P16`, `P17`, `P24`, `P32` | Manual heap management → VRAM layout, tensor lifetimes, kernel launch |
| NLP, Tokenization & Embeddings | `P18`–`P22`, `P24` | Hash tables, tries, heaps → BPE merges, dedup, integer-indexed lookup table |
| Attention & Transformers | `P25`–`P28`, `P50` | Matrix retrieval & causal upper-triangular mask → MHA/GQA & residual blocks |
| Optimization & GPU Memory | `P31`, `P32`, `P34`, `P35` | Fixed-point/float limits & ring buffers → AMP, AdamW states, KV cache |
| Research Methodology & Evaluation | `P06`, `P08`, `P11`, `P36`–`P46` | Unit/invariant testing & profiling → hypotheses, ablations, BPB, contamination |
| Deployment & Scientific Writing | `P48`, `P52`–`P58` | Portable binary builds & documentation → quantization, Model Cards, papers |

*(All major phases close with the 10-part lesson in `.brain/lessons/` per `CONSTITUTION.md` Sec. 15.2.)*

---

## 6. Observed Discrepancies Between Current Schemas & Roadmap *(Report Only — No Schema Edits Made)*

1. **`phase.schema.json` — historical unverified status:** Enum `["planned", "active", "blocked", "in_review", "completed", "deferred"]` cannot represent *"historically reported completed — pending evidence verification"* for `P00`–`P05` without either leaving them `in_review`/`planned` or relaxing completion evidence rules (which we should **not** relax).
2. **`phase.schema.json` — missing optional/planning fields:** Current schema uses `additionalProperties: false` and has no separate `optional_dependencies`, `release_tier` (`CORE`/`REL`/`OPT`/`FUT`), `expected_resources`, `owner_involvement`, `failure_recovery`, `feature_ids`, or `rq_ids` fields.
3. **`experiment.schema.json` — single `research_question` string:** Multi-RQ ablations (e.g., `P39` touching `RQ2`–`RQ5`, `RQ7`) may benefit from an array or comma-delimited convention later.
4. **`dataset.schema.json` — no `quality_score` field:** Feature `14` (dataset quality scoring in `P20`) currently has no structured score field.
5. **`checkpoint.schema.json` — no thermal/energy metadata:** Features `05` (temperature) and `27` (energy estimation) have no structured fields on checkpoints (can live in `experiment.results` or `evidence` instead).
