# MARCUS-1 Project Definition

**Document ID:** `GOV-002`  
**Version:** `1.0.0`  
**Status:** `ACTIVE — RATIFIED BY PROJECT OWNER`  
**Ratification Date:** `2027-01-01`  
**Phase / Task:** `P08` (`Brain Controller & Record Validator (brain.py)` — **`active`**) / `TASK-001` (`SPEC-001` `v1.0.0`, `49d293f`) completed; dev deps (`9059287`); `TASK-002` **completed** (`568f490`; static validator `v1.0.1`, controller foundation `0.1.0`); `TASK-003`–`TASK-005` `planned`<br>
**Owner:** Aditya Kumar Sharma  
**Repository:** `https://github.com/adishxm/MARCUS-1`  
**Hugging Face Namespace:** `adishxm-ai`  
**Default Branch:** `research/brain-foundation` (tracks `origin/research/brain-foundation` — verify live)  
**Date Established:** 2027-01-01  

> **Ratification & Scope Notice:** Ratification on `2027-01-01` applies **strictly to the nine explicitly approved governance policies** (`Policy #1`–`Policy #9` in `CONSTITUTION.md`) and **independently established owner requirements** (`[APPROVED REQUIREMENT]`). Additional agent-authored governance procedures, unresolved research decisions (`UD-001`–`UD-014`, except the ratified policy items noted in `UD-013`), candidate architectures, dataset choices, provisional model parameter ranges, and experimental hypotheses remain **`[PROPOSED]`** or **`[UNRESOLVED]`**. Ratification does **not** authorize training, publication, expenditure, destructive cleanup, or implementation tasks.

> **Epistemic Labels Used in This Document:**  
> `[VERIFIED FACT]` directly inspected · `[APPROVED RULE]` one of the 9 owner-approved policies (`Policy #1`–`#9`) · `[APPROVED REQUIREMENT]` stated in original owner instructions · `[PROPOSED]` agent-authored recommendation, provisional research target, candidate, or hypothesis · `[ASSUMPTION]` untested working premise · `[FUTURE]` planned, not yet built or measured.

---

## 1. Project Identity

| Field | Value | Status |
| :--- | :--- | :--- |
| **Project Name** | MARCUS-1 | `[VERIFIED FACT]` |
| **Project Type** | Independent, from-scratch language model research & engineering | `[VERIFIED FACT]` |
| **Creator / Owner** | Aditya Kumar Sharma | `[VERIFIED FACT]` |
| **Source Code Host** | `https://github.com/adishxm/MARCUS-1` | `[VERIFIED FACT]` |
| **Model / Tokenizer Host** | Hugging Face — `adishxm-ai` | `[VERIFIED FACT]` (stated target; no uploads exist yet) |
| **Governance Root** | `.brain/` (19 structured research directories + 3 founding docs) | `[VERIFIED FACT]` |
| **License** | **PARTIALLY RESOLVED (`ADR-001`):** Original code, training engine & `.brain/` framework = `Apache-2.0` (verbatim official root `LICENSE` added in `P07 / TASK-003A`); model weights = **DEFERRED** pending dataset rights review (`UD-002`). | `[APPROVED REQUIREMENT]` (`ADR-001`, `2027-01-01`) |
| **Current Phase** | `P08` — Brain Controller & Record Validator (`active`; `P06`/`P07` completed; `TASK-001`/`TASK-002` completed; inspect `.brain/START-HERE.md` Sec. 9 + live `git`) | `[VERIFIED FACT]` (persistent scope) |

---

## 2. Research Vision

MARCUS-1 aims to prove — with transparent engineering, strict scientific discipline, and zero shortcuts — that a single independent researcher working on modest consumer laptop hardware can:

1. Design, test, and understand every component of a modern Transformer language model in PyTorch from first principles.
2. Train an independent tokenizer tailored to a challenging, multi-domain, code-mixed distribution (English, Hinglish, storytelling, conversation, programming, mathematics, and constrained reasoning).
3. Pretrain reproducible language models strictly from **random initialization** under a measured, realistic compute budget (~5–6 hours for main pretraining).
4. Establish a clean, comparable **model family** (`Pico` through `Research`) where each tier serves a clear scientific or engineering purpose.
5. Publish honest, reproducible code, failures, benchmarks, tokenizers, and verified weights — turning the entire repository into both a scientific record and an educational artifact for the owner.

MARCUS-1 is **not** trying to compete with frontier trillion-token models. It is trying to maximize *scientific clarity, rigor, capability-per-FLOP, and owner mastery* within honestly measured real-world constraints.

---

## 3. Objectives and Non-Objectives

### 3.1 Core Objectives

1. **Random-Init Pretraining:** Independently pretrain a language model from random initialization without any pretrained weights.
2. **From-Scratch Transformer Implementation:** Implement core Transformer components (normalization, positional encoding, causal self-attention, MLP, embeddings, residual architecture, loss, generation) explicitly in PyTorch.
3. **Independent Tokenizer:** Train an independent subword tokenizer on documented, licensed training-split data only.
4. **Multi-Domain Exploration:** Explore language modeling across **English, Hinglish, storytelling, conversation, programming, mathematics, and constrained reasoning**.
5. **Benchmark-Driven Sizing:** Select the main model size, context length, batch size, and precision using *measured* local hardware benchmarks rather than guesswork.
6. **Target Main Pretraining Budget:** Target approximately **5–6 hours** of wall-clock time for the primary pretraining run, flexible if empirical pilot data justifies adjusting upward or downward (subject to owner approval).
7. **Reproducible Model Family:** Define and maintain a coherent family lineage: `Pico`, `Nano`, `Micro`, `Mini`, `Base`, `Plus`, and `Research`.
8. **Open Research Publication (GitHub):** Publish source code, tests, configurations, `.brain/` research records, failures, and reproducibility guides on GitHub.
9. **Verified Weight & Tokenizer Publication (Hugging Face):** Publish independently verified model weights, tokenizers, checksums, and honest model cards to `adishxm-ai`.
10. **Owner Education:** Teach the owner Python, PyTorch, and LLM engineering progressively throughout development, anchored in the owner's existing C programming and DSA background.

### 3.2 Explicit Non-Objectives

MARCUS-1 intentionally does **not** attempt to:

- Train a frontier-scale model or outperform large open-weight/commercial LLMs (e.g., multi-billion-parameter models).
- Fine-tune, LoRA-adapt, merge, or distill from existing pretrained foundation models for core MARCUS-1 releases.
- Build a production SaaS product, web frontend, mobile app, or public inference API during core research phases.
- Claim AGI, general-purpose factual reliability, or production-safe autonomous code execution.
- Solve open-ended research math or unrestricted multi-step reasoning within a ~5–6 hour laptop GPU budget.
- Optimize for leaderboard vanity metrics at the expense of provenance, contamination checks, or honest failure reporting.
- Silently burn multi-hour GPU time, cloud spend, or disk space without owner approval.

---

## 4. Model Family Roadmap

`[PROPOSED — PROVISIONAL RESEARCH TARGETS]` The table below records the **proposed** MARCUS-1 model family parameter ranges and roles. **Final architecture and parameter counts must be selected through measured hardware benchmarks**, not guesswork. **No training durations are measured yet**; every duration is explicitly `UNMEASURED` until benchmarked on the target hardware.

| Tier | Proposed Parameter Range `[PROPOSED]` | Intended Role | Measured Training Duration | Current Status |
| :--- | :--- | :--- | :--- | :--- |
| **MARCUS-1 Pico** | `250K–1M` | Architecture sanity checks, gradient/shape unit tests, overfitting tiny synthetic sets, tokenizer debugging, fast smoke runs. | `UNMEASURED` | `[FUTURE]` Not implemented |
| **MARCUS-1 Nano** | `1M–5M` | Fast ablation vehicle for LR, init, norm, RoPE, MLP, tokenizer, and data-mix hypotheses; end-to-end pipeline validation. | `UNMEASURED` | `[FUTURE]` Not implemented |
| **MARCUS-1 Micro** | `5M–10M` | Early multi-domain language model prototype; initial Hinglish/story/code/math behavior probes and scaling trend point. | `UNMEASURED` | `[FUTURE]` Not implemented |
| **MARCUS-1 Mini** | `10M–20M` | Intermediate scaling model and fallback/comparison candidate for constrained compute budgets. | `UNMEASURED` | `[FUTURE]` Not implemented |
| **MARCUS-1 Base** | `20M–40M` | **Initial primary public release candidate** — target flagship balance of quality, speed, and memory under measured benchmarks (project pretraining target: ~5–6 hours, flexible based on experimental evidence). | `UNMEASURED` | `[FUTURE]` Not implemented |
| **MARCUS-1 Plus** | `50M–75M` | Scaled follow-up tier exploring higher capacity, extended token budgets, or refined mixtures after `Base` is verified. | `UNMEASURED` | `[FUTURE]` Not implemented |
| **MARCUS-1 Research** | `100M–125M` | Upper local-family research tier for scaling laws, architecture comparisons, and exploratory ablations — not guaranteed to train to optimality on a single consumer laptop GPU. | `UNMEASURED` | `[FUTURE]` Not implemented |

### 4.1 Long-Term Research Objective Variants `[FUTURE]`

Beyond the initial `Pico`–`Research` pretraining lineage, the following specialized and larger variants are preserved as **long-term research objectives** (out of scope for the initial `Base` pretraining run unless justified by later hardware, data, and owner-approved plans):

- **MARCUS-1 Instruct:** Post-trained / instruction-tuned conversational variant built strictly from an independently pretrained MARCUS-1 base checkpoint.
- **MARCUS-1 Code:** Programming-focused specialization (primarily Python, C, and foundational algorithms).
- **MARCUS-1 Math:** Mathematics and symbolic/arithmetic reasoning specialization with explicit out-of-distribution evaluation.
- **MARCUS-1 XL:** Larger-scale family extension beyond `125M` parameters (requiring dedicated compute/storage reassessment).
- **MARCUS-1 1B:** Long-term ~1-billion-parameter research milestone (requires substantial compute beyond the current single `6141 MiB` laptop GPU).

> **Important Note on Naming vs Hardware Reality:** These parameter ranges are **provisional research targets**, not commitments or achieved results. Parameter count alone is **not** a measure of quality; final sizing for `Base` and every other tier must be selected strictly through measured throughput (tokens/sec), peak VRAM, storage budget, and controlled baseline quality comparisons.

---

## 5. Hardware and Software Environment Specification

### 5.1 Hardware *(Static Specs vs Historical Point-in-Time Measurements)*

| Component | Specification / Historical Baseline Measurement | Measurement Type & Status |
| :--- | :--- | :--- |
| **OS** | Microsoft Windows 11 Home Single Language, Version `10.0.26300`, Build `26300` | Static spec — `[VERIFIED FACT]` (CIM, `2027-01-01`) |
| **CPU** | Intel(R) Core(TM) 5 210H — 8 cores, 12 logical processors | Static spec — `[VERIFIED FACT]` (CIM, `2027-01-01`) |
| **GPU** | NVIDIA GeForce RTX 4050 Laptop GPU — `6141 MiB` total VRAM, driver `610.47` *(historical idle free VRAM: `5771 MiB` on `2027-01-01` — verify live via `nvidia-smi`)* | Static total + historical free — `[VERIFIED FACT]` |
| **RAM** | `15.71 GiB` total physical memory (reported as 16 GB DDR5 by owner; DDR5 type not independently queried from SMBIOS) | Static capacity `[VERIFIED FACT]` / DDR5 `[ASSUMPTION]` |
| **Storage (`C:`)** | **Historical baseline (`2027-01-01`):** `26.47 GiB` free (`448.95 GiB` used; PowerShell `1GB = 1 GiB`). **Volatile — always recheck live via `Get-PSDrive C`.** | Historical evidence — **not** live telemetry |
| **`.venv` Disk Footprint** | **Historical baseline (`2027-01-01`):** `3.26 GiB` (included in `C:` used space). | Historical evidence — recheck after any env change |

### 5.2 Software Environment

| Component | Version / Path | Verification Status |
| :--- | :--- | :--- |
| **Project Python (`.venv`)** | `Python 3.12.16` (`.venv\Scripts\python.exe`, MSC v.1944 64-bit) | `[VERIFIED FACT]` |
| **System Python (trap!)** | `Python 3.10.11` (on default `PATH` — **do NOT use for MARCUS-1**) | `[VERIFIED FACT]` |
| **PyTorch** | `2.16.0+cu132` (`torch.cuda.is_available() == True`) | `[VERIFIED FACT]` |
| **CUDA Runtime (PyTorch)** | `13.2` | `[VERIFIED FACT]` |
| **NumPy** | `2.6.0` | `[VERIFIED FACT]` |
| **Hugging Face Hub** | `2.9.0` | `[VERIFIED FACT]` |
| **Pinned Dependencies** | 38 runtime packages recorded in `requirements.txt` (includes `pyyaml`, `tqdm`, `sympy`, `networkx`, `jinja2`, `fsspec`, `hf-xet`) | `[VERIFIED FACT]` |
| **Development Dependencies (`.venv`)** | `requirements-dev.txt` (`9059287`): `jsonschema[format]==4.26.0`, `referencing 0.37.0`, RFC 3339 `'date-time'` format checker enabled | `[VERIFIED FACT]` |
| **Notable Missing Packages** | **Not currently installed:** `tokenizers` / `sentencepiece`, `pytest`, `ruff`, `datasets`, `safetensors`, `tensorboard` / `wandb`, `tiktoken` | `[VERIFIED FACT]` (checked against `requirements.txt` — do not install without task approval) |

> **Hardware Compute Implication:** Exact achievable throughput (tokens/sec), mixed-precision behavior (`bf16` vs `fp16` on Ada Lovelace / RTX 4050 Laptop), `torch.compile` compatibility on Windows 11, and optimal micro-batch size are all **UNMEASURED** right now and must be benchmarked empirically before freezing architecture or training configs.

---

## 6. Candidate Architecture

`[PROPOSED — NOT SELECTED, NOT IMPLEMENTED]`

The leading starting hypothesis is a clean, modern **decoder-only causal Transformer** (Llama-style baseline), implemented explicitly in PyTorch without wrapping `transformers.AutoModelForCausalLM`. Every architectural choice below remains a **hypothesis to justify and benchmark**, not a locked decision:

| Component | Leading Candidate | Alternative(s) to Consider | Why It Matters on RTX 4050 (6 GB) |
| :--- | :--- | :--- | :--- |
| **Model Paradigm** | Decoder-only causal autoregressive LM | Encoder-decoder (rejected for simplicity) | Simplest unified objective (next-token prediction) across chat, stories, code, math, and reasoning. |
| **Normalization** | Pre-norm `RMSNorm` | Pre-norm `LayerNorm` | Slightly fewer ops & parameters, strong training stability; good learning exercise to implement directly. |
| **Positional Encoding** | **RoPE** (Rotary Positional Embeddings) | Learned absolute positional embeddings; ALiBi | Strong length behavior, no extra embedding table, clean relative-position math. |
| **Attention** | Causal Multi-Head Self-Attention (MHA) or **Grouped-Query Attention (GQA)** via PyTorch `scaled_dot_product_attention` (SDPA) | Hand-written explicit attention (for educational reference & unit-test parity) | SDPA enables Flash/memory-efficient kernels; GQA cuts KV cache memory during inference. Keep a naive reference path to verify correctness and teach the owner! |
| **FFN / MLP** | **SwiGLU** | GELU / ReLU² MLP | Strong quality-per-parameter in small-to-medium LMs; requires adjusting hidden dimension (typically ~8/3 × `d_model`, rounded to hardware-friendly multiples). |
| **Embeddings** | **Weight tying** (input token embedding ↔ LM head) for smaller tiers | Untied input/output projections | Saves substantial parameter memory when vocab size is large relative to `d_model`. |
| **Biases & Dropout** | Bias-free linear layers (or configurable); low/zero dropout for single-epoch pretraining | Biases enabled; dropout 0.05–0.1 for multi-epoch small corpora | Configurable so multi-epoch overfitting can be controlled experimentally. |
| **Precision** | `bf16` autocast + fp32 master weights / optimizer states (verify speed & stability on RTX 4050 + Windows) | `fp16` with `GradScaler`, `fp32` baseline | Critical for fitting training within `6141 MiB` VRAM and hitting target tokens/sec. |
| **Optimizer** | `AdamW` (decoupled weight decay, cosine LR decay + linear warmup, gradient clipping) | Muon / Lion / Adafactor (research tier only) | Well-understood baseline; easy to compare cleanly and teach. |
| **Tokenizer** | Independent **byte-level BPE** (or Unigram), trained strictly on MARCUS-1 training splits | Character-level (diagnostic only); custom regex pre-tokenization for code/math/Hinglish | Vocabulary size creates a sharp tradeoff between **Hinglish/code fertility** (tokens per word/line) and **embedding table memory**! |

*(Note: No neural network code exists in the repository today.)*

---

## 7. Target Capabilities

MARCUS-1 aims to explore **seven capability domains**. Expectations must match a small, independently pretrained model budget:

1. **English:** Coherent grammar, simple factual/common-sense text continuation, basic summarization/paraphrasing (post-SFT if pursued).
2. **Hinglish (Romanized Hindi-English code-mixing):** Natural short-form code-mixed text generation, common conversational phrases, vocabulary handling without excessive byte/character fragmentation.
3. **Storytelling:** Simple short narratives with locally consistent characters, tone, and structure (e.g., children's/micro-fiction style).
4. **Conversation:** Basic multi-turn conversational format awareness and polite, on-topic short responses (likely requiring an explicit SFT/chat-formatting phase beyond raw base pretraining).
5. **Programming:** Small, syntactically clean snippets (primarily Python and C, directly relevant to the owner) and simple algorithmic patterns — *not* complex multi-file software engineering.
6. **Mathematics:** Elementary arithmetic and simple structured word/symbolic patterns — with the honest expectation that small dense LMs struggle badly with exact multi-digit arithmetic without specialized formatting/data.
7. **Constrained Reasoning:** Short, template-bounded logical/deductive steps (e.g., small rule-following, step-by-step comparison, simple ordering/filtering) — *not* open-ended Olympiad/frontier reasoning.

> **Important Distinction:** *Base pretraining* learns next-token probability distributions over text. Reliable instruction following, conversational turn-taking, and constrained reasoning formatting typically require a distinct **post-training / SFT** stage (or carefully formatted pretraining mixtures), which must be evaluated separately from raw base-model perplexity.

---

## 8. Realistic Limitations

Every contributor and external reader must keep these hard realities front and center:

1. **Compute Ceiling:** A ~5–6 hour pretraining run on a single RTX 4050 Laptop GPU covers dramatically fewer FLOPs and tokens than production open-weight models trained for thousands of GPU-hours. Expect narrow world knowledge, frequent factual hallucinations, and brittle generalization outside training distribution.
2. **VRAM Ceiling (`6141 MiB`):** Constrains maximum parameter count, context length, and micro-batch size. Gradient accumulation and memory-efficient attention/checkpointing will likely be required.
3. **Disk Ceiling (historical `~26.5 GiB` free on `2027-01-01`; verify live):** Severely restricts raw dataset downloads, duplicated tokenized copies, and multiple full optimizer checkpoints (`fp32` optimizer state is ~2–3× parameter bytes on top of weights).
4. **Windows 11 + Laptop Thermals:** Sustained GPU loads on a laptop can cause clock throttling, driver timeouts, or background OS memory contention. Some Linux-first tooling (e.g., Triton / `torch.compile` inductor backends) may fail or degrade on Windows and must be tested rather than assumed.
5. **Multi-Domain Dilution:** Splitting a limited token budget across 7 domains (English, Hinglish, stories, chat, code, math, reasoning) forces a genuine tradeoff between *breadth* and *depth per domain*.
6. **Hinglish Data Scarcity & Quality:** Clean, permissively licensed, high-quality Hinglish corpora are far scarcer than English corpora. Romanization inconsistency (e.g., `nahi`/`nahin`/`nhi`, `kya`/`ky`) increases vocabulary pressure and evaluation difficulty.
7. **Small-Model Reasoning & Math Fragility:** Dense autoregressive models at small scales frequently memorize surface patterns rather than learning general symbolic algorithms. Evaluations must probe generalization to unseen operands/entities, not memorized templates.
8. **Solo Owner Bandwidth & Learning Curve:** Every abstraction added increases cognitive load. Over-engineered frameworks slow down learning and debugging compared to clean, well-tested, readable PyTorch.

---

## 9. Research Questions

`[PROPOSED]` Concrete, falsifiable questions MARCUS-1 should investigate using controlled experiments (logged in `.brain/hypotheses/` and `.brain/experiments/`):

- **RQ1 — Optimal Model Size vs Wall-Clock Budget:** Given a fixed ~5–6 hour RTX 4050 training budget and Windows 11 throughput, what `(parameter_count, tokens_seen, context_length)` point yields the lowest held-out validation loss — a larger Chinchilla-like model or a smaller overtrained model?
- **RQ2 — Tokenizer Design for Code-Mixed + Technical Text:** How does vocabulary size (e.g., 4k vs 8k vs 16k vs 32k) affect tokens-per-character/fertility across English, Romanized Hinglish, Python/C code, and math — and how does embedding parameter overhead trade off against sequence compression at small model scales?
- **RQ3 — Multi-Domain Data Mixing vs Dilution:** On a fixed small token budget, what mixing ratio across English, Hinglish, storytelling, code, math, and constrained reasoning maximizes balanced held-out loss without collapsing any single domain?
- **RQ4 — Hinglish Robustness:** Does Romanization normalization or dedicated Hinglish pretraining exposure improve normalized held-out loss (**bits per byte**, BPB — or compatible-tokenizer PPL when tokenizer is held constant) and human-rated fluency on held-out Hinglish text without degrading English or code?
- **RQ5 — Architecture Tradeoffs at Small Scale:** Under identical documented compute budgets, how do `RoPE + RMSNorm + SwiGLU + GQA` compare against a reproducible GPT-2-style baseline (`Learned Pos + LayerNorm + GELU + MHA`) in validation quality, throughput, and VRAM?
- **RQ6 — Arithmetic & Constrained Reasoning Generalization:** What formatting, digit tokenization, or synthetic curriculum enables measurable out-of-distribution (unseen operand/entity) accuracy on simple arithmetic and bounded logic rules?
- **RQ7 — Precision & Stability on Consumer Ada GPUs:** Does `bf16` mixed precision outperform `fp16 + GradScaler` and `fp32` in both wall-clock throughput and gradient stability across multi-hour runs on the RTX 4050 Laptop GPU?

---

## 10. Success Criteria

MARCUS-1 succeeds in **tiers**, none of which are currently achieved (`[FUTURE]`):

| Tier | Criterion | Verification Method | Current Status |
| :--- | :--- | :--- | :--- |
| **T0 — Governance** | Founding governance docs, 9 ratified policies, `AGENTS.md`, 8 JSON schemas, `ROADMAP.md`, 60 phase records, reusable templates (`TASK-006`), and static governance validation (`TASK-007`). | Commits `5c88169`–`bdf381c` verified; independent review `REV-001` (`pass`, ChatGPT Codex) + verified `EV-004` recorded; owner approved `P06` closure on `2027-01-01` (historical `EV-001`–`EV-003` preserved); runtime `brain.py` stays in `P08`. | **`Completed`** (`P06` closed `2027-01-01`) |
| **T1 — Environment & Data Readiness** | ML `.gitignore` hygiene (`TASK-002` / `e9203a5` **completed**), clean Python/PyTorch/CUDA benchmark report, licensed dataset manifests, contamination checks passed. | Reproducible logs + `.brain/evidence/` + owner review. | **Partial** (`.gitignore` done in `e9203a5`; remaining `[FUTURE]`) |
| **T2 — Independent Tokenizer** | Custom tokenizer trained strictly on train splits, round-trip lossless/near-lossless checks, fertility measured across all target domains. | Automated unit tests + fertility report. | `[FUTURE]` Not started |
| **T3 — Correct Model Implementation** | Clean PyTorch Transformer passing shape, causality, gradient, determinism, random-init, and CPU/GPU parity tests + owner code walkthrough lesson. | Test suite + independent review + `.brain/lessons/`. | `[FUTURE]` Not started |
| **T4 — Controlled Scaling Pilot** | Verified loss reduction & reproducibility on `Pico`/`Nano`; measured tokens/sec & VRAM across candidates; owner-approved training plan. | `.brain/experiments/` + `.brain/decisions/`. | `[FUTURE]` Not started |
| **T5 — Flagship Pretraining** | Complete, uninterrupted (or cleanly resumed) random-init pretraining run meeting stability, checkpoint integrity, and held-out validation curves better than naive baselines (e.g., uniform / bigram / unigram). | Full reproducibility bundle + held-out eval report + independent audit. | `[FUTURE]` Not started |
| **T6 — Honest Multi-Domain Evaluation** | Quantitative (compatible-tokenizer PPL, **BPB on identical raw text** across different tokenizers, exact-match probes where applicable) and fixed-prompt qualitative evaluation across all target domains against a reproducible baseline, with isolated test set, documented compute budgets, successes + failures, and contamination audit. | `.brain/benchmarks/` + `.brain/evidence/` + `.brain/reviews/`. | `[FUTURE]` Not started |
| **T7 — Verified Publication** | Clean public GitHub repo (code, configs, `.brain/` records, no secrets/binaries) and Hugging Face (`adishxm-ai`) verified weights, tokenizer, SHA-256 checksums, and honest Model Card. | Clean re-download load test + owner sign-off. | `[FUTURE]` Not started |
| **T8 — Owner Mastery** | Owner progressively develops independent AI engineering and research capabilities and can explain the tokenizer, attention mechanism, training loop, evaluation risks, and failure modes of MARCUS-1 in their own words. | 10-part phase learning artifacts in `.brain/lessons/` (see Constitution Section 15.2). | `[FUTURE]` Not started |

*(Specific numeric thresholds for loss, BPB, throughput, or probe accuracy will be set in pre-registered benchmark specs before evaluation — never retrofitted after seeing results.)*

---

## 11. Distribution Strategy

| Artifact Type | Primary Destination | Notes |
| :--- | :--- | :--- |
| Source code, configs, tests, scripts | GitHub: `https://github.com/adishxm/MARCUS-1` | Clean git history; no secrets, raw datasets, or large checkpoints. |
| Governance, specs, decisions, experiments, failures, lessons, reviews | GitHub: `.brain/` directory | Public scientific audit trail. Review before pushing to ensure zero private data. |
| Final verified model weights (`safetensors` or `.pt` — TBD) | Hugging Face: `adishxm-ai` | Separate repos or clear versioned naming per tier (e.g., `MARCUS-1-Nano`, `MARCUS-1-Base` — exact naming TBD). |
| Independent tokenizers & tokenizer config | Hugging Face: `adishxm-ai` | Bundled alongside matching model revision + SHA-256 hash. |
| Dataset manifests & preprocessing scripts | GitHub (`.brain/datasets/` + code); raw data *only* if license permits redistribution | Do **not** mirror third-party datasets with restrictive redistribution clauses. |
| Model cards & evaluation summaries | Both Hugging Face (model card) and GitHub (`.brain/release/`) | Must stay synchronized and disclose limitations and random-init lineage. |

---

## 12. Known Constraints and Unresolved Decisions

### 12.1 Known Constraints

- Single consumer GPU: RTX 4050 Laptop GPU (`6141 MiB` VRAM).
- Storage tight (**historical `2027-01-01` baseline:** `26.47 GiB` free on `C:`, `.venv` `3.26 GiB`; **recheck live via `Get-PSDrive C` before heavy operations**).
- Dual Python trap: System `PATH` resolves to Python `3.10.11`; project `.venv` is Python `3.12.16` with CUDA `13.2`.
- ML `.gitignore` hygiene rules were added and verified in commit `e9203a5` (`TASK-002` / `002-R1`); pre-existing global `*.log` rule remains active (store committed evidence transcripts as `.md`/`.txt`/`.json`).
- Verbatim official `Apache-2.0` root `LICENSE` (`4cebb06`), expanded `README.md` with brand SVGs (`8f5b879`, diagram refined `9514699`), and minimal `pyproject.toml` packaging specification (`62868da`) exist; `src/marcus/` implementation and package installability remain unverified/deferred. `P07` is formally **`completed`** (`2027-01-01T15:41:46+05:30`, `REV-002` `pass` / `EV-005`, owner approval `"Approve P07 closure"`).
- `jsonschema[format]==4.26.0` is installed in project `.venv` (`Python 3.12.16`, `referencing 0.37.0`, `'date-time'` format checker enabled) via `requirements-dev.txt` (`9059287`); other optional packages (`pytest`, `tokenizers`/`sentencepiece`, `safetensors`, `datasets`, `ruff`) remain absent from baseline.
- `SPEC-001` `v1.0.0` (`.brain/specifications/brain-controller-spec.md`) is frozen (`49d293f`). `P08 / TASK-002` is **completed** (`568f490`): `.brain/controller/` foundation (`0.1.0`: `paths.py`, `schema_loading.py`, `cross_refs.py`) provides safe path resolution, strict finite JSON parsing, offline eight-schema loading with authoritative comparison, RFC 3339 chronological ordering, and cross-record referential integrity; static governance validator is **`v1.0.1`**. Full `brain.py` CLI and remaining runtime enforcement (`TASK-003`–`TASK-005`) are **not** implemented yet.

### 12.2 Unresolved Research & Governance Decisions Register

The following decisions are **explicitly open** and must be resolved in future tasks (recorded in `.brain/decisions/` once finalized):

| ID | Decision Needed | Options / Tradeoffs | Why Blocked / Needed Before |
| :--- | :--- | :--- | :--- |
| **UD-001** | Code & Model Weight License(s) *(Partially Resolved via `ADR-001`)* | **Source-code licensing: `RESOLVED` (`Apache-2.0`)** for original source code, training engine, and original `.brain/` framework (`ADR-001`, owner-approved `2027-01-01`; verbatim official root `LICENSE` added in `P07 / TASK-003A`). **Model-weight licensing: `DEFERRED`** pending `P18 / UD-002` dataset rights review; third-party datasets retain their source licenses; publications and MARCUS branding remain separate. | Weights decided before public model release (`Policy #8`); dataset rights verified under `P18` before acquisition/tokenizer fitting. |
| **UD-002** | Dataset Sources & Exact Licenses | Candidate open English, Hinglish, story, chat, code (Python/C), math, and reasoning corpora — exact revisions, source licenses, and redistribution rights (including derived weights/tokenized shards). No dataset approved yet. | Before downloading any data or fitting tokenizer (`P18`). |
| **UD-003** | Exact Tokenizer Algorithm & Vocabulary Size | Byte-level BPE vs Unigram; custom implementation vs `tokenizers` library; vocab size (e.g., 4k–32k) vs embedding VRAM & Hinglish/code fertility. | Before data packing & model sizing. |
| **UD-004** | Final Architecture Variant for `Base` (initial primary public release candidate, provisional `20M–40M`) / other tiers | `RoPE + RMSNorm + SwiGLU + GQA` vs reproducible GPT-2 baseline; tied vs untied embeddings; context length (e.g., 256 / 512 / 1024). | After hardware benchmark & `Nano` ablation. |
| **UD-005** | Target Parameter Count & Token Budget for Main Pretraining (~5–6h target, flexible) | Larger Chinchilla-balanced vs smaller overtrained model; requires measured RTX 4050 tokens/sec under documented compute budgets (do not assume unmeasured durations). | After P0x hardware benchmark. |
| **UD-006** | Training Precision & Windows Compatibility | `bf16` vs `fp16+GradScaler` vs `fp32`; SDPA backend selection; whether `torch.compile` works reliably on Windows 11 + PyTorch `2.16.0+cu132`. | After hardware benchmark. |
| **UD-007** | Multi-Domain Mixture Ratios & Curriculum | Fixed mixture vs staged curriculum (e.g., general English/Hinglish → code/math/reasoning annealing). | Before main pretraining run. |
| **UD-008** | Base Pretraining vs Post-Training (SFT) Scope | Whether conversation/instruction formatting belongs in base pretraining or a separate SFT stage for `MARCUS-1`. | Before designing evals & formatting datasets. |
| **UD-009** | Weight Serialization Format for Release | `safetensors` (safer, requires adding dependency) vs PyTorch `.pt` `state_dict`. | Before release pipeline design. |
| **UD-010** | `.brain/` Record Templates & Naming Conventions *(Schemas, Templates, Static Validator `v1.0.1` & Controller Foundation `0.1.0` Completed)* | **Completed (`P06` closed `2027-01-01`; `P08 / TASK-002` completed `568f490`):** 8 Draft 2020-12 schemas (`d1f9767`, `7f13c54`), 8 reusable templates + guide (`8bc1fae`), static governance validator `v1.0.1` (`1accf07`–`568f490`), and `.brain/controller/` foundation `0.1.0` (`paths.py`, `schema_loading.py`, `cross_refs.py`). **Still open:** `P08` runtime controller (`brain.py` CLI, DAG readiness, live disk/budget gates, SHA-256 verification, approval-artifact checks). | `P08` runtime controller (`TASK-003`–`TASK-005`). |
| **UD-011** | Repository Directory Layout for Code & Tests *(Resolved via `ADR-002`)* | **RESOLVED (`ADR-002`, owner-approved `2027-01-01`):** Hybrid modular research architecture — `src/marcus/` (`import marcus`), YAML `configs/{models,training,datasets,tokenizer,evaluation,experiments}/`, thin `scripts/`, mirrored stdlib `unittest` `tests/`, `data/`, `artifacts/`, `setuptools` backend, progressive directory creation, `.brain/` separate. Source dirs/files not created yet. | Packaging spec (`P07 / TASK-004`); progressive creation starting in later phases. |
| **UD-012** | Cloud Compute Fallback Policy | Strictly local laptop GPU only, or optional owner-approved cloud GPU later for `Plus`, `Research`, `XL`, or `1B` long-term objectives? | Before scaling beyond RTX 4050 limits. |
| **UD-013** | Fine-Grained Disposable Artifact Cleanup Rules *(Core Policy Items Ratified)* | **RATIFIED (`2027-01-01`):** `8 GiB` free-space reserve on `C:`, `15-minute` GPU / `1 GiB` write autonomous limits outside approved batches, best+latest checkpoint retention, and permanent preservation of failed experiment reports. **Still open (`[PROPOSED]`):** exact cleanup triggers/automation for redundant checkpoints, temp tensors, download caches, intermediate datasets, and debug artifacts. | Before automated cleanup or heavy dataset/training cycles. |
| **UD-014** | Hinglish Evaluation & Normalization Standard | Human rubric + BPB on held-out Romanized Hinglish; whether to normalize spelling variants or preserve raw diversity. | Before tokenizer & eval benchmark freeze. |
