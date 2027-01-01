# MARCUS-1 Project Constitution

**Document ID:** `GOV-001`  
**Version:** `1.0.0`  
**Status:** `ACTIVE — RATIFIED BY PROJECT OWNER`  
**Ratification Date:** `2027-01-01`  
**Phase / Task:** `P06` (Research Governance Foundation) / `TASK-001` (rev. `001-R1`, ratified `001-R2`, editorial attribution correction `001-R3`)  
**Project Owner:** Aditya Kumar Sharma  
**Repository:** `https://github.com/adishxm/MARCUS-1`  
**Model & Tokenizer Publication Account:** `adishxm-ai` (Hugging Face)  
**Effective Branch:** `research/brain-foundation`  
**Date Established:** 2027-01-01  

> **Ratification & Scope Notice:** On `2027-01-01`, the project owner (Aditya Kumar Sharma) explicitly ratified the **nine approved governance policies** (`Policy #1`–`Policy #9`, recorded in Section 16.1). That ratification applies **strictly to those nine policies and independently established owner requirements (`[APPROVED REQUIREMENT]`)**. Additional agent-authored governance procedures, templates, and enforcement checklists in this document remain **`[PROPOSED]`** recommendations unless independently authorized by the owner. **Governance ratification does NOT authorize** any training run, main pretraining, public model/code release, financial expenditure, destructive cleanup, package installation, dataset download, or unrelated implementation task.

> **Note on Epistemic Labels:** Throughout MARCUS-1 governance documents, statements are marked explicitly:
> - **`[VERIFIED FACT]`** — Directly observed from the repository, git history, or local system inspection during this task.
> - **`[APPROVED RULE]`** — One of the **nine governance policies** explicitly approved by the project owner on `2027-01-01` (`Policy #1`–`Policy #9`).
> - **`[APPROVED REQUIREMENT]`** — Constraint, objective, or methodology explicitly established by the project owner in original project/task instructions.
> - **`[PROPOSED]`** — Agent-authored governance recommendation, enforcement procedure, provisional target, candidate architecture, dataset option, or hypothesis **not** separately ratified by the owner.
> - **`[ASSUMPTION]`** — Working premise that has not yet been independently tested or confirmed.
> - **`[FUTURE]`** — Planned capability, artifact, or milestone that does not yet exist.

---

## 1. Preamble and Authority

`[PROPOSED]` This Constitution defines the founding governance framework for **MARCUS-1**, an independent, from-scratch language model research project created and owned by Aditya Kumar Sharma. Its nine `[APPROVED RULE]` policies and `[APPROVED REQUIREMENT]` owner mandates are active; additional agent-authored governance procedures remain `[PROPOSED]` recommendations pending owner approval.

### 1.1 Hierarchy of Authority

`[PROPOSED]` *(recommended conflict-resolution order)* When two documents, instructions, or outputs conflict, resolve the conflict in strict descending order:

1. **Direct, explicit instruction from the project owner** (Aditya Kumar Sharma), provided it does not silently erase historical truth or leak credentials. If an owner instruction requires modifying an approved policy, record it as an amendment under Section 16.
2. **This Constitution's `[APPROVED RULE]` policies and `[APPROVED REQUIREMENT]` items** (`.brain/CONSTITUTION.md` `v1.0.0`).
3. **Accepted Architecture & Research Decisions** (`[FUTURE]` `.brain/decisions/`).
4. **Phase Specifications and Contracts** (`[FUTURE]` `.brain/specifications/`, `.brain/contracts/`, `.brain/schemas/`).
5. **Project Definition and Onboarding Guides** (`.brain/PROJECT.md`, `.brain/START-HERE.md`).
6. **Agent prompts, scratch notes, and informal discussions.**

### 1.2 Core Purpose of Governance

MARCUS-1 operates under tight real-world constraints (single `6141 MiB` laptop GPU, ~`26.47 GiB` free disk at last inspection, solo owner learning Python and AI engineering while coming from a C/DSA background). Governance exists to prevent the most common failure modes of small independent LLM projects:

- Hidden reliance on pretrained weights or borrowed tokenizers.
- Unreproducible "one-off" scripts and unlogged hyperparameter edits.
- Silent benchmark contamination, incomparable metrics, or overfitting to test data.
- Disk exhaustion, OOM crashes, or unapproved long GPU runs.
- Publication of unverified claims, leaked secrets, or improperly licensed data.
- Black-box agent progress that leaves the owner unable to explain how their own model works.

---

## 2. Research Integrity

`[APPROVED REQUIREMENT]` Research integrity, evidence-backed claims, and non-fabrication of experimental results are established owner requirements. `[PROPOSED]` Detailed reporting sub-clauses 1–5 below are agent-authored operational guidance.

1. **Evidence Before Claims:** No document, README, model card, commit message, or agent summary may claim a component is implemented, a test passed, a metric improved, or a model exhibits a capability without citing raw artifacts (file paths, commit SHAs, logs, scripts, and outputs).
2. **No Fabricated or Placeholder Results:** Never invent loss values, perplexity numbers, throughput figures, benchmark scores, or training curves. Unmeasured values must be written explicitly as `UNMEASURED`, `TBD`, or `NOT YET RUN`.
3. **No Selective Reporting (Cherry-Picking):** Prompt generations, qualitative examples, and evaluation runs must include representative failures alongside successes, using fixed, pre-registered prompts and decoding parameters.
4. **Separation of Fact, Hypothesis, and Opinion:** Distinguish observed data (`[VERIFIED FACT]`), testable predictions (hypotheses), engineering judgments (`[PROPOSED]`), and unproven premises (`[ASSUMPTION]`).
5. **Attribution:** Give explicit credit for external papers, algorithms, open-source code patterns, and datasets. Copying code without license compatibility review or attribution is prohibited.

---

## 3. Random Initialization Requirements

`[APPROVED REQUIREMENT]` Every MARCUS-1 model intended to represent an independently pretrained model **must be trained strictly from random initialization** with an **independent tokenizer** (original project objectives #1 and #3). `[PROPOSED]` Sub-clauses 3.3–3.5 are agent-authored enforcement recommendations not separately ratified by the owner.

1. **Zero Pretrained Weights:** Pretrained model weights (e.g., from Hugging Face, PyTorch Hub, or external checkpoints) may **not** be loaded, distilled into as hidden initialization, merged, LoRA-adapted, or converted to create any MARCUS-1 foundation model checkpoint.
2. **Independent Tokenizer:** Every MARCUS-1 release family must use a tokenizer trained independently by this project on documented, licensed training data only (never on evaluation splits). Borrowing an external pretrained tokenizer's vocabulary/merges is prohibited for core MARCUS-1 releases.
3. **Explicit Initialization Documentation:** Every model implementation must implement an explicit, seeded weight-initialization routine (documenting exact distributions, standard deviations, residual scaling, and zero-initialized biases/norms where applicable) and verify via unit tests (`[FUTURE]`) that freshly constructed models start from deterministic, non-trivial random weights given a fixed seed.
4. **Permitted Reference Comparisons:** Using external pretrained models solely as *read-only external baselines* for comparison, or as *documented* data/eval tooling with explicit owner approval, is permitted **only** if completely isolated from MARCUS-1 weights, optimizer states, and training tokens, and clearly labeled as external reference baselines.
5. **Permitted Auxiliary Distillation Policy:** Any future experiment exploring knowledge distillation or synthetic data generated by external models requires a dedicated Constitutional amendment or explicit owner-approved ADR in `.brain/decisions/`, because it alters the project's independence claim. By default, training data must **not** be generated via unauthorized or undocumented distillation from external frontier models.

---

## 4. Scientific Honesty and Evaluation Rigor

`[APPROVED REQUIREMENT]` Scientific honesty and evaluation-driven experimentation are established project requirements. `[PROPOSED]` Specific operational sub-clauses below (including review-requested evaluation standards from `TASK-001-R1` unless separately ratified) are preserved as operational governance guidance.

1. **Negative Results Are Valid Science:** A hypothesis that fails is a completed scientific result, not a defect to hide.
2. **Honest Capability Framing:** A small model trained within a constrained consumer laptop GPU budget (target ~5–6 hours for main pretraining, flexible based on experimental evidence) will have severe capability ceilings relative to multi-billion-parameter commercial LLMs. Model cards, READMEs, and research notes must state limitations plainly, including hallucination risks, arithmetic errors, code syntax/logic errors, Hinglish code-mixing errors, and reasoning breakdowns.
3. **Baseline Comparison Fairness:** Architecture modifications and variant comparisons must be evaluated against a **reproducible baseline** under documented, controlled conditions (compute budget, token count, optimizer schedule, evaluation set, and decoding settings) — or explicitly disclose every uncontrolled variable.
4. **Scientific Evaluation Rules:**
   - **Compatible Token-Level Perplexity:** Token-level perplexity (PPL) comparisons are valid **only** under compatible tokenization (identical vocabulary/merges and pre-tokenization) and identical evaluation conditions (same split, context windowing/stride, and loss reduction).
   - **Cross-Tokenizer Normalization:** Experiments comparing **different tokenizers** must report normalized, tokenization-independent measures — such as **bits per byte (BPB)** (or bits per character where appropriate) — computed on **identical held-out raw text**.
   - **Strict Test Isolation:** Final test data must remain strictly isolated from hyperparameter optimization, checkpoint selection, early stopping, tokenizer fitting, and data filtering.
   - **Size Is Not Quality:** Model parameter count alone is **not** a measure of quality. Always pair model size with held-out quality metrics, failure modes, and efficiency metrics.
   - **Documented Compute Budgets:** Training throughput (tokens/sec, wall-clock time, peak VRAM) and model quality must always be evaluated and compared under **documented compute budgets** (hardware, precision, driver/runtime, tokens seen, and estimated FLOPs where computed).
5. **No Silent Redefinition of Success:** Success criteria must be set *before* running the decisive evaluation. If criteria change after seeing results, record both the original criteria and the amended criteria with rationale.
6. **Error Transparency:** If an agent or contributor discovers a bug in a prior script, data pipeline, evaluation metric, or published artifact (e.g., causal mask leak, off-by-one target shift, duplicated eval sequence), it must be disclosed immediately, logged in `.brain/failures/`, and all affected prior results must be marked `INVALIDATED` or `SUSPECT`.

---

## 5. Reproducibility Requirements

`[APPROVED REQUIREMENT]` Reproducible scientific engineering and reproducible experiments are established project objectives. `[PROPOSED]` The exact 7-item reproducibility bundle checklist below is an agent-authored implementation recommendation.

Every non-trivial experiment, benchmark, tokenizer build, or training run must record a complete **reproducibility bundle** containing:

1. **Code Identity:** Exact git commit SHA, branch name, and whether the working tree was clean (`git status --porcelain`). Uncommitted code changes must never produce a "release" or "official" checkpoint.
2. **Environment Snapshot:**
   - Python interpreter path and exact version (note: use `.venv\Scripts\python.exe` — Python `3.12.16` — **not** system Python `3.10.11`).
   - Exact versions of `torch`, CUDA runtime (`torch.version.cuda`), `numpy`, `huggingface_hub`, and every relevant dependency from `requirements.txt`.
   - OS build, CPU, RAM, GPU model, VRAM, and NVIDIA driver version.
3. **Determinism & Seeds:** Explicit global seed values recorded for Python `random`, `numpy`, `torch` (CPU and CUDA), data shuffling, and dataloader workers. Any known non-determinism (e.g., specific CUDA/cuDNN fused kernels) must be documented rather than hidden.
4. **Configuration & Command:** Exact immutable config file (YAML/JSON) and exact CLI invocation used to start the run.
5. **Data Lineage:** Exact dataset identifiers, version/revision hashes, licensing, preprocessing script commit SHA, tokenizer artifact SHA-256 hash, and train/val/test split definitions.
6. **Hardware/Thermal Context:** Start/end timestamps, wall-clock duration, peak VRAM, average throughput (tokens/sec), and any observed thermal throttling or interruption events.
7. **Artifact Checksums:** SHA-256 checksums for released tokenizers, final model weights, and key evaluation datasets/manifests.

*(Note: `[FUTURE]` Automated manifest writers and hash validators do not exist yet. Until implemented, record these fields manually in `.brain/evidence/` and `.brain/experiments/`.)*

---

## 6. Dataset Provenance and Licensing

`[PROPOSED]` *(recommended provenance and licensing protocol; owner-approved licensing choices remain open under `UD-001` and `UD-002`)* No dataset or text file should be downloaded for training, tokenizer training, or evaluation until its provenance and license are documented and verified.

1. **Provenance Record Required:** Before ingesting any dataset, create a record in `[FUTURE]` `.brain/datasets/` documenting:
   - Source name, URL, author/organization, and exact revision/commit/snapshot date.
   - License name (SPDX identifier where available) and verification link to the license text.
   - Whether redistribution of *derived model weights* and *tokenized shards* is permitted.
   - Language(s), domain(s), approximate raw size on disk, and download footprint (must respect Section 9).
   - Known biases, PII risks, copyright concerns, or toxic/harmful content risks.
   - Intended split role (`train`, `tokenizer_train`, `validation`, `test`, or `diagnostic_eval`).
2. **Prohibited Sources:** Do not ingest:
   - Datasets with missing, ambiguous, or unverifiable licenses.
   - Pirated books, scraped paywalled content, or sources restricted against ML training.
   - Datasets containing unredacted personal data, private messages, credentials, or API keys.
   - Unapproved synthetic dumps of unknown provenance.
3. **Tokenizer Data Isolation:** Tokenizers must be trained **only** on data drawn from the `train` distribution (never `validation` or `test` splits), so vocabulary statistics do not leak evaluation text characteristics.
4. **Storage Hygiene:** Do not commit raw datasets, large tokenized binary shards, or downloaded archives into git. Store them only in explicitly gitignored local directories (see Section 9.3 on the current `.gitignore` gap).

---

## 7. Training and Evaluation Isolation

`[PROPOSED]` *(recommended isolation protocol supporting owner-established scientific evaluation rigor)* Training and evaluation data should be strictly separated in storage, code, and process.

1. **Dedicated Split Registry:** Validation and test sets must have immutable manifest files (`[FUTURE]`) with SHA-256 checksums stored in `.brain/datasets/` or `.brain/benchmarks/`.
2. **Document-Level / Source-Level Splitting:** Splits must occur *before* chunking, packing, or sliding-window sequence construction so that two overlapping windows from the same document, story, code file, or math problem never span `train` and `val`/`test`.
3. **No Evaluation Feedback Loops:**
   - Never run gradient updates, optimizer steps, tokenizer fitting, or automated data filtering on `test` splits.
   - `validation` splits may be used for loss curves, early stopping, checkpoint selection, and hyperparameter tuning — document how many times a validation set was consulted.
   - `test` (held-out final evaluation) splits must remain sealed until a model candidate is frozen for final reporting.
4. **Synthetic / Curated Probes:** Hand-written diagnostic prompts (e.g., for English grammar, Hinglish coherence, basic C/Python syntax, elementary arithmetic, constrained reasoning) must be stored separately from training templates and must never be inserted into training sets to inflate scores.

---

## 8. Prevention of Benchmark Contamination

`[PROPOSED]` *(recommended anti-contamination protocol)* MARCUS-1 should actively detect, prevent, and disclose any overlap between training corpora and evaluation benchmarks.

1. **Deduplication Before Training:**
   - Perform exact hash deduplication (e.g., SHA-256 on normalized documents) within training data and *against* all held-out validation/test/benchmark sets.
   - Perform near-duplicate detection (e.g., n-gram / MinHash overlap, `[FUTURE]` implementation) against evaluation benchmarks before final pretraining runs.
2. **Contamination Audits:** Before publishing any benchmark score, run a documented overlap check against the exact training corpus snapshot and record the overlap rate and methodology in `.brain/evidence/`.
3. **Contamination Remediation:** If contamination is discovered *before* training, remove offending items from the training set (never from the benchmark to hide overlap). If discovered *after* training, do not silently re-score; disclose the contamination level prominently alongside the affected metric and record an incident in `.brain/failures/`.
4. **Code & Math Specific Guardrails:** Because programming exercises, standard algorithms (e.g., sorting, binary search), and classic math problems appear frequently online, report clearly whether coding/math evaluation tasks are *novel held-out problems* vs *public benchmarks with known pretraining overlap risk*.

---

## 9. Hardware and Storage Limitations

`[APPROVED REQUIREMENT]` Respecting the development machine's hardware and storage limits (and rechecking storage before use) is an established owner requirement; `Policy #1` (`8 GiB` reserve) and `Policy #5` (best+latest checkpoints) are **`[APPROVED RULE]`** policies. Sub-rules 3, 4, and 6 below are **`[PROPOSED]`** operational recommendations.

### 9.1 Verified Physical Envelope

`[VERIFIED FACT]` As inspected on 2027-01-01 (note: PowerShell `1GB` divides by `1024^3`, so those figures are binary **`GiB`**):
- **GPU:** NVIDIA GeForce RTX 4050 Laptop GPU — `6141 MiB` total VRAM (`5771 MiB` free at idle; driver `610.47`).
- **RAM:** `15.71 GiB` total physical memory (system spec describes 16 GB DDR5).
- **Storage:** `26.47 GiB` free disk space on drive `C:` (`448.95 GiB` used). `.venv` alone consumes `3.26 GiB` (already counted in used space).
- **OS:** Windows 11 Home Single Language, Version `10.0.26300`, Build `26300`.
- **Thermals:** Laptop chassis — sustained GPU loads risk thermal throttling and power-limit fluctuations.

### 9.2 Resource Rules

1. **Recheck Disk Before Heavy Operations:** `[APPROVED REQUIREMENT]` Before downloading any dataset, creating tokenized shards, or launching a training run expected to write checkpoints, recheck free disk space on `C:`.
2. **Minimum Free Storage Reserve (`8 GiB`):** `[APPROVED RULE — Policy #1]` Maintain at least **`8 GiB`** of free disk space on `C:` as an operating safety buffer for Windows virtual memory (pagefile), CUDA caches, temp files, and git operations. Abort or halt writes before crossing this floor; any cleanup still requires authorized retention/owner approval.
3. **Git Repository Hygiene:** `[PROPOSED]` Large binary artifacts (`*.pt`, `*.pth`, `*.safetensors`, `*.bin`, `*.ckpt`, raw/processed datasets, checkpoints, logs) should **never** be committed to git. *(Note: `[VERIFIED FACT]` The current `.gitignore` does **not** yet ignore ML checkpoint/data extensions; resolve this in a dedicated task before creating data or weight files.)*
4. **VRAM Headroom & OOM Discipline:** `[PROPOSED]` Never assume all `6141 MiB` is available. Account for OS/display usage, PyTorch CUDA context, activation memory, gradients, and optimizer states (e.g., AdamW fp32 states). Validate peak memory on short pilot runs before any long run.
5. **Storage-Conscious Retention & Checkpoint Rotation:** `[APPROVED RULE — Policy #5]` Retain the **best validation checkpoint** and the **latest resumable checkpoint** for active/completed training runs; apply Section 10.2 for other disposable artifacts (without unauthorized deletion).
6. **Thermal & Power Awareness:** `[PROPOSED]` Long runs should run on AC power, monitor GPU temperature/utilization/clock speed, and support clean checkpoint-and-resume on interruption.

---

## 10. Experiment Retention and Preservation of Failed Experiments

`[APPROVED RULE — Policy #6]` **Failed experiment reports** (crashed runs, NaN losses, OOM incidents, degraded ablations, and invalidated benchmarks) **must be permanently preserved**, never deleted to make the history look cleaner.

### 10.1 Preserved Research Records

`[PROPOSED]` *(recommended permanent record set; **failed experiment reports** are mandated under **`[APPROVED RULE — Policy #6]`**, while the remaining record categories support `[APPROVED REQUIREMENT]` reproducibility)*:

- **Research hypotheses** (pre-registered predictions and criteria).
- **Experiment configurations** (immutable YAML/JSON, CLI invocation, seeds).
- **Dataset and environment manifests** (provenance, licenses, splits, package/CUDA/driver versions, commit SHA).
- **Metrics** (raw summaries, loss/eval curves, throughput, VRAM, timestamps).
- **Failure reports** (`.brain/failures/`: failure ID, date, phase/task, related ID, commit SHA, symptom, root cause labeled `Confirmed` or `Suspected`, fix applied or open follow-up, and lesson link).
- **Research conclusions** (including negative and inconclusive findings).
- **Reproduction instructions** (exact commands and lineage required to re-run).
- **Relevant artifact hashes** (SHA-256 checksums for datasets, tokenizers, configs, and key/released checkpoints).

### 10.2 Checkpoint Retention & Large Disposable Artifacts

`[APPROVED RULE — Policy #5]` Training runs **must retain the best and latest checkpoints** (with SHA-256 hashes recorded). For all other large disposable binary/intermediate files below, pruning guidance remains **`[PROPOSED]`** pending task-specific authorization and may occur **only after** all Section 10.1 records and artifact hashes are saved:

| Artifact Class | Policy / Status |
| :--- | :--- |
| **Best & latest training checkpoints** | **`[APPROVED RULE — Policy #5]`** Retain both the **best validation checkpoint** and the **latest resumable checkpoint** (plus explicit milestone snapshots if disk budget allows). |
| **Redundant superseded checkpoints** | **`[PROPOSED]`** Eligible for removal once superseded by newer best/latest checkpoints, metadata/hashes are logged, and cleanup is explicitly authorized. |
| **Temporary tensors** | **`[PROPOSED]`** Eligible for removal after the step/diagnostic completes (keep summary stats and hashes if relevant). |
| **Download caches** | **`[PROPOSED]`** Eligible for clearing (HF / pip / archive caches) only after verifying extracted artifacts and provenance manifests exist, and when authorized to protect the `8 GiB` reserve. |
| **Reproducible intermediate datasets** | **`[PROPOSED]`** Eligible for removal once final packed/tokenized shards pass verification and SHA-256 hashing *and* preprocessing scripts are committed, with manifest notes. |
| **Temporary debugging artifacts** | **`[PROPOSED]`** Eligible for removal once the root cause and minimal excerpt are captured in `.brain/failures/` or `.brain/evidence/`. |

- **No Unauthorized Deletion:** `[APPROVED REQUIREMENT]` Agents must **never** delete existing artifacts without explicit owner authorization or an explicitly approved cleanup procedure. Governance ratification itself does **not** authorize destructive cleanup.
- **Immutable History:** `[PROPOSED]` Never rewrite git history (`push --force`, rebasing shared branches) to hide mistakes, and never overwrite an existing experiment ID with a different configuration.

---

## 11. Independent Review Requirements

`[APPROVED REQUIREMENT]` Independent verification and human-supervised execution are established project methodology requirements. `[PROPOSED]` The specific review-gate list, severity labels, verdicts, and adversarial checklist in 11.1–11.4 below are agent-authored governance recommendations (except explicit owner approval gates covered by `Policies #2, #3, #7, #8, #9`).

1. **Self-Check Is Not Independent Review:** Passing unit tests written by the same agent in the same turn is necessary but insufficient for high-impact milestones.
2. **Mandatory Review Gates:** Independent review (by the human owner, a separate reviewer agent operating from primary artifacts, or both) is required before:
   - Approving a dataset manifest for main pretraining.
   - Freezing a tokenizer or model architecture for main pretraining.
   - Approving a **long training run** exceeding the ratified **`15-minute` autonomous GPU limit** (unless covered by an approved bounded experiment batch under Section 14.2) — and **always** before **any** main pretraining run (Section 14.1).
   - Declaring a benchmark result valid or publishing comparisons.
   - Merging major milestone branches into `main`.
   - Publishing code, weights, tokenizers, or claims publicly to GitHub or Hugging Face.
3. **Review Record:** Store formal reviews in `[FUTURE]` `.brain/reviews/`, stating reviewer identity (human or separate agent role), exact commit SHA reviewed, evidence inspected, findings by severity (`Blocker`, `Major`, `Minor`, `Note`), and final verdict (`APPROVED`, `APPROVED WITH CONDITIONS`, `CHANGES REQUESTED`, or `REJECTED`).
4. **Adversarial Verification Mindset:** Reviewers must actively check for subtle LLM failure modes: causal mask leakage, label-shift off-by-one bugs, eval contamination, incompatible perplexity comparisons, unseeded randomness, silent fp16/bf16 overflow, dead parameters, fake metrics, and undocumented license terms.

---

## 12. Agent Authority Boundaries

`[APPROVED REQUIREMENT]` Controlled autonomous research and human-supervised agent execution are established project methodology requirements. Policies `#2`, `#3`, `#4`, `#7`, `#8`, and `#9` are **`[APPROVED RULE]`** boundaries; additional bulleted workflow restrictions below are **`[APPROVED REQUIREMENT]`** (where stated in task instructions) or **`[PROPOSED]`** recommendations.

### 12.1 Permitted Without Extra Approval (Within Assigned Task Scope)

- Reading repository files and `.brain/` records.
- Inspecting read-only system state (disk, GPU, Python/package versions, git status/log).
- Creating or editing files explicitly requested by the current task.
- Writing and running fast, bounded unit tests or dry runs within the ratified autonomous limits (**`≤15 minutes` GPU** [`Policy #2`] and **`≤1 GiB` new disk writes** [`Policy #3`], keeping **`≥8 GiB` free on `C:`** [`Policy #1`]).
- **`[APPROVED RULE — Policy #4]`** Executing individual experiments **already authorized** within an active owner-approved **Bounded Experiment Plan / budget** (see Section 14.2), without repeatedly asking approval for each in-budget run.
- Drafting plans, specifications, ADRs, failure records, and educational lessons.

### 12.2 Prohibited Unless Explicitly Authorized

- `[PROPOSED]` Modifying `.brain/CONSTITUTION.md` (requires Section 16 amendment process) or self-ratifying amendments.
- `[APPROVED REQUIREMENT]` Modifying files outside the stated task scope, installing packages, downloading datasets, committing, or pushing without task authorization.
- `[APPROVED REQUIREMENT]` **Destructive operations:** deleting checkpoints, experiment logs, raw data, or `.brain/` records without explicit authorization.
- **`[APPROVED RULE — Policies #2, #3]`** Exceeding **`15 minutes` GPU** (`Policy #2`) or **`1 GiB` new disk writes** (`Policy #3`) outside an approved **Bounded Experiment Plan** (Section 14.2) or specific owner approval.
- **`[APPROVED RULE — Policies #7, #8, #9]`** **Main pretraining**, **public model/external releases** (GitHub / Hugging Face `adishxm-ai`), or **financial expenditure** (cloud GPU, paid APIs/services) without explicit owner approval.
- `[PROPOSED]` Modifying system-level settings, drivers, environment variables, or authentication configs.

---

## 13. Credential Protection

`[APPROVED REQUIREMENT]` Protecting authentication tokens, credentials, and private data from appearing in repository files or outputs is an established owner requirement. `[PROPOSED]` Detailed procedural sub-clauses 1–5 below are agent-authored operational recommendations implementing that requirement.

1. **Protected Secrets Include:** Hugging Face write/read tokens (`HF_TOKEN`), GitHub PATs, API keys, `.env` contents, SSH private keys, cookies, session files, and private credentials.
2. **Never Echo or Inspect Secret Files:** Agents must never print secret environment variable values, read credential stores (e.g., `~/.cache/huggingface/token`), or copy tokens into command outputs, markdown, or scripts.
3. **Environment-Based Injection Only:** When authentication is genuinely required by an owner-approved publication step, authenticate via interactive CLI login or runtime environment variables — never hardcode tokens in Python scripts or YAML configs.
4. **Incident Response:** If a credential is ever accidentally written to a file or commit, **stop immediately**, inform the owner, do not push, and instruct the owner to **revoke and rotate** the credential immediately (deleting it in a follow-up commit does *not* make an exposed token safe).
5. **Personal Data Minimization:** Do not embed personal email addresses, machine usernames/absolute home paths unnecessarily, or private metadata in published research documentation or `.brain/` governance files.

---

## 14. Human Approval, Bounded Experimentation, and Publication

`[APPROVED RULE]` Human supervision governs high-impact actions. The numeric thresholds, bounded-experiment rule, and mandatory explicit approval gates below were **explicitly approved by Aditya Kumar Sharma on `2027-01-01`**.

### 14.1 Autonomous Thresholds & Long Training Approval Gate

`[APPROVED RULE — Policies #2, #3, #7, #8, #9]` Outside an owner-approved experiment batch (Section 14.2), explicit owner approval is required before any run projected to exceed **`15 minutes` of wall-clock GPU time** (`Policy #2`) or **`1 GiB` of new disk writes** (`Policy #3`).

**Always requires explicit owner approval** (never bypassed by a general experiment plan or by ratification of this Constitution):
- **Main pretraining** runs (`Policy #7`; target ~5–6 hours, flexible based on experimental evidence).
- **Public model releases & external publication** (`Policy #8`; Section 14.3).
- **Financial expenditure** (`Policy #9`; cloud GPU rental, paid APIs, storage, or subscriptions).
- **Destructive operations** (deleting existing records, datasets, or checkpoints without explicit authorization).

`[PROPOSED]` *(recommended pre-flight brief format for approval requests)* Before requesting approval for a long or main pretraining run, present a pre-flight brief containing:
1. Exact hypothesis and goal of the run.
2. Clean git commit SHA and frozen config path.
3. Dataset manifest, license status, and contamination check result.
4. Pilot/smoke-test evidence (verified loss decrease, zero NaNs, no OOM).
5. Measured tokens/sec, peak VRAM, estimated wall-clock runtime, and thermal check.
6. Exact disk space currently free (`GiB`), estimated checkpoint/log footprint, and projected remaining free space (must stay above the ratified **`8 GiB` free storage reserve**, `Policy #1`).
7. Resume/recovery procedure, best+latest checkpoint retention plan (`Policy #5`, Section 10.2), and explicit stop/abort criteria (e.g., loss divergence, NaN, thermal limit, wall-clock cap).

### 14.2 Bounded Experiment Authorization

`[APPROVED RULE — Policy #4]` To enable **controlled autonomous research** without needless approval friction, the owner may approve a single **Bounded Experiment Plan** that pre-authorizes **multiple related experiments** (e.g., LR sweeps, ablations, pilot sizing benchmarks) within explicit hard bounds. `[PROPOSED]` *(recommended 7-field plan template)* Every approved Bounded Experiment Plan should specify:

1. **Maximum cumulative GPU time** across the entire batch of experiments.
2. **Maximum individual experiment duration** for any single run.
3. **Maximum disk consumption** (plus verification that `C:` stays above the ratified **`8 GiB` free-storage reserve**, `Policy #1`).
4. **Maximum number of attempts** (including retries/restarts after transient errors).
5. **Permitted configuration changes** (exact tunable hyperparameters/architectural flags allowed; anything outside requires re-approval).
6. **Evaluation metrics** (primary and secondary metrics, respecting Section 4.4 — e.g., BPB across tokenizers, compatible PPL within tokenizer).
7. **Early termination conditions** (e.g., NaN/Inf loss, divergence threshold, OOM, thermal throttling limit, plateau criterion, or budget exhaustion).

**Operational rule:** Once the owner approves a Bounded Experiment Plan, agents execute authorized in-budget runs **without repeatedly requesting authorization**. Agents must log cumulative GPU time, disk usage, attempt count, and outcomes after each run — and **stop and report** immediately if any bound is reached, an early termination condition triggers, or a finding requires stepping outside the plan.

### 14.3 External Publication & Public Model Release Gate

`[APPROVED RULE — Policy #8]` Explicit human owner approval is required before:
- Pushing commits to GitHub (`origin`) or opening public PRs/releases.
- Uploading **any** weights, tokenizers, datasets, or model cards to Hugging Face (`adishxm-ai`).
- Changing repository visibility or licensing.
- Announcing benchmark claims externally.

`[PROPOSED]` *(recommended release verification checklist)* Every Hugging Face model/tokenizer upload should include: verified random-init lineage, SHA-256 checksums, complete Model Card (including limitations, failed behaviors, exact compute/data summary, license), verified clean load test, and owner sign-off.

---

## 15. Learning Requirements for Every Major Phase

`[APPROVED REQUIREMENT]` Education of the project owner is a **first-class project objective**, not an optional side note. MARCUS-1 fails its mission if it produces working weights that the owner does not understand. The owner must **progressively develop independent AI engineering and research capabilities** across phases.

### 15.1 Owner Context

`[VERIFIED FACT]` (per project charter): The owner currently understands **C programming** and **Data Structures & Algorithms (DSA) in C**, and is actively learning **Python** and **AI / LLM engineering**.

### 15.2 Mandatory 10-Part Learning Artifact per Major Phase

At the close of every major development phase, create a focused lesson in `[FUTURE]` `.brain/lessons/` containing **all ten components**:

1. **Basic explanation** — plain-language intuition of what was built and why it matters.
2. **Detailed technical explanation** — exact mechanics, invariants, data flow, and edge cases.
3. **Real-world analogy** — a concrete everyday analogy, explicitly noting where the analogy *breaks down*.
4. **Mathematical foundations** — the formulas behind the design with small numeric mini-examples (e.g., 2×2 or 4-token toy matrices) rather than unmotivated symbolic walls.
5. **C programming or DSA connection (where relevant)** — bridging accurately to familiar concepts (e.g., tensors as contiguous typed buffers with stride metadata; autograd graphs as DAGs with reverse topological traversal; embeddings as lookup tables indexed by integer IDs; KV cache as a ring/dynamic buffer; BPE as iterative frequency-based symbol merging).
6. **Python implementation walkthrough** — line-by-line walkthrough of the actual MARCUS-1 code written in that phase, highlighting Python idioms (classes, dataclasses, broadcasting, decorators, context managers, generators) and tensor shape transitions.
7. **Manual learning exercise** — a hands-on pencil-and-paper or small coding exercise (e.g., predicting shapes, tracing a single gradient step, computing attention weights manually, or modifying a config).
8. **Verification experiment** — a small, runnable check the owner can execute themselves to observe the concept (and confirm behavior) on real code/data.
9. **Failure analysis** — concrete explanation of what breaks when a key piece is removed or buggy (e.g., missing causal mask, wrong `1/sqrt(d_k)` scaling, unnormalized residuals, tokenizer leak, wrong LR warmup).
10. **Connection to previous and future concepts** — explicit links showing how this phase builds on prior phases and unlocks upcoming MARCUS-1 phases.

---

## 16. Rules for Amending the Constitution

`[PROPOSED]` *(recommended amendment procedure; owner authority over changes is self-evident under project ownership)* This Constitution is a living scientific charter, not a stone tablet — yet it should be hard to weaken impulsively and easy to improve deliberately.

1. **Amendment Trigger:** Amendments are warranted when verified hardware changes, new research scope decisions (e.g., exploring distillation, cloud compute, or `XL`/`1B` scaling), newly discovered risks, or practical workflow bottlenecks make a rule inaccurate or counterproductive.
2. **Propose, Don't Silently Edit:** Any agent or contributor proposing a change must draft an Amendment Proposal documenting:
   - Exact section and rule to be added, changed, or removed.
   - Rationale and concrete evidence motivating the change.
   - Risks introduced (especially to integrity, reproducibility, security, or budget).
   - Migration impact on existing `.brain/` records, code, or planned phases.
3. **Approval Authority:** Only the **project owner** (Aditya Kumar Sharma) may ratify this Constitution or approve an amendment to it. AI agents may *draft* revisions when asked, never *ratify* them unilaterally.
4. **Version & Change Log:** Every approved amendment (or tracked draft revision) must:
   - Update the version / revision date in the document header.
   - Record a concise entry in the Amendment Log below.
   - Cross-reference a decision record in `[FUTURE]` `.brain/decisions/` once created.
   - Preserve the prior version in git history.
5. **Core Non-Negotiables:** Amending rules around **scientific honesty**, **credential protection**, or **preservation of historical records** to conceal past errors is prohibited.

### 16.1 Amendment Log

| Version | Date | Summary | Decision Ref | Status / Approved By |
| :--- | :--- | :--- | :--- | :--- |
| `0.1.0` | 2027-01-01 | Initial founding draft created in `P06 / TASK-001` on `research/brain-foundation`. | `PENDING` | Superseded by `0.1.1` (draft) |
| `0.1.1` | 2027-01-01 | `TASK-001-R1` independent review corrections: unified draft status, distinguished proposed vs approved rules, fixed Section 16 cross-references and `15 min` threshold consistency, added bounded experiment authorization (Sec. 14.2), separated permanent records from disposable artifacts (Sec. 10), added explicit scientific evaluation rules (Sec. 4.4), expanded mandatory phase learning artifact to 10 parts (Sec. 15.2), and aligned binary storage units (`GiB`). | `PENDING` | Superseded by `1.0.0` |
| `1.0.0` | 2027-01-01 | **`TASK-001-R2` Founding Governance Ratification:** Project owner **Aditya Kumar Sharma** explicitly approved the nine core policies: (1) `8 GiB` min free storage reserve; (2) `15-minute` max autonomous GPU experiment outside approved batch; (3) `1 GiB` max autonomous disk writes outside approved batch; (4) autonomous execution within approved experiment budgets without repeated authorization; (5) retain best and latest training checkpoints; (6) permanently preserve failed experiment reports; (7) explicit approval for main pretraining; (8) explicit approval for public model releases; (9) explicit approval for financial expenditure. Does **not** authorize training, publication, expenditure, destructive cleanup, or unrelated implementation tasks. | `TASK-001-R2` (owner approval; formal ADR in `.brain/decisions/` `[FUTURE]`) | **Ratified (9 policies) — Aditya Kumar Sharma (`2027-01-01`)** |
| `1.0.0` *(editorial)* | 2027-01-01 | **`TASK-001-R3` Approval Attribution Correction:** Narrowed `[APPROVED RULE]` tags strictly to the nine explicitly approved policies (`Policy #1`–`Policy #9`); tagged owner-chartered objectives/constraints as `[APPROVED REQUIREMENT]`; reclassified additional agent-authored governance recommendations, checklists, and enforcement procedures as `[PROPOSED]`. No substantive safety, integrity, credential, or reproducibility guidance removed; no owner consent fabricated. | `TASK-001-R3` (independent verification correction) | Editorial attribution correction — owner approval scope unchanged |
