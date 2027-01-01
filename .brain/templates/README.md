# MARCUS-1 Research Record Templates

**Directory:** `.brain/templates/`  
**Phase / Task:** `P06` / `TASK-006`  
**Schema Standard:** JSON Schema Draft 2020-12 (`.brain/schemas/*.schema.json`)

> **Safety Notice:** Files in this directory are **reusable blueprints**, **not** operational research records, verified evidence, or authorization artifacts. Copying a template never authorizes training (`Policy #7`), public model release (`Policy #8`), financial expenditure (`Policy #9`), package installs, dataset downloads, or destructive cleanup.

---

## 1. Template Catalog & Destinations

| Template | Schema (Version) | Destination for Real Records | Earliest State | Direct Validation? |
| :--- | :--- | :--- | :--- | :--- |
| `phase.template.json` | `phase.schema.json` (`1.1.0`) | `.brain/phases/P##.json` | `status: "planned"` | **Directly valid** |
| `experiment.template.json` | `experiment.schema.json` (`1.0.0`) | `.brain/experiments/EXP-###.json` | `status: "planned"` | **Directly valid** |
| `dataset.template.json` | `dataset.schema.json` (`1.0.0`) | `.brain/datasets/DS-*.json` | `status: "proposed"` | **Directly valid** |
| `model.template.json` | `model.schema.json` (`1.0.0`) | `.brain/release/` or future registry *(see note)* | `status: "planned"` | **Directly valid** |
| `decision.template.json` | `decision.schema.json` (`1.0.0`) | `.brain/decisions/ADR-###.json` or `UD-###.json` | `status: "proposed"` | **Directly valid** |
| `evidence.template.json` | `evidence.schema.json` (`1.0.0`) | `.brain/evidence/EV-###.json` | `verification_status: "draft"` | **Requires substitution** (`timestamp`) |
| `review.template.json` | `review.schema.json` (`1.0.0`) | `.brain/reviews/REV-###.json` | `verdict: "pending"` | **Requires substitution** (`git_commit`, `reviewed_at`) |
| `checkpoint.template.json` | `checkpoint.schema.json` (`1.0.0`) | Experiment checkpoint metadata *(no binary weights in Git)* | `status: "writing"` | **Requires substitution** (`created_at`) |

*(Note: No dedicated `.brain/models/` or `.brain/checkpoints/` directory exists in the current 19-directory `.brain/` scaffold. Keep actual model/checkpoint JSON metadata in an approved location decided with `brain.py` in `P08`, and keep all binary weight files gitignored.)*

---

## 2. Why Three Templates Require Substitution

`evidence.schema.json`, `review.schema.json`, and `checkpoint.schema.json` intentionally require non-nullable machine-formatted fields (`timestamp`, `reviewed_revision.git_commit`, `reviewed_at`, `created_at`). Rather than weakening those schemas or fabricating fake timestamps/hashes, those templates use explicit substitution tokens (`<REPLACE_RFC3339_TIMESTAMP>`, `<REPLACE_GIT_COMMIT_SHA>`) that **must** be replaced with real verified values when creating a real record.

---

## 3. Required vs Optional Fields (Quick Reference)

- **`phase`:** Required: `schema_version`, `record_type`, `id`, `title`, `objectives`, `dependencies`, `status`, `tasks`, `acceptance_criteria`, `required_evidence`, `learning_objectives`, `review_requirements`, `completion_conditions`. Optional (v1.1.0): `release_tier`, `optional_dependencies`, `feature_ids`, `rq_ids`, `expected_resources`, `owner_involvement`, `failure_recovery`, `historical_completion`, `lesson_ref`, `evidence_ids`, `review_ids`, `started_at`, `completed_at`, `notes`.
- **`experiment`:** Required: `schema_version`, `record_type`, `id`, `title`, `status`, `hypothesis`, `research_question`, `baseline_ref`, `candidate_description`, `controlled_variables`, `dataset_refs`, `model_config`, `random_seed`, `resource_budget`. Optional: `phase_id`, `evaluation_metrics`, `results`, `limitations`, `final_decision`, `failure_report_ref`, `invalidation_reason`, `evidence_ids`, `checkpoint_ids`, `started_at`, `completed_at`, `reproduction_command`, `notes`.
- **`dataset`:** Required: `schema_version`, `record_type`, `id`, `name`, `status`, `source`, `license`, `provenance`. Optional: `domains`, `cleaning_pipeline`, `deduplication`, `splits`, `token_counts`, `content_hashes`, `contamination_checks`, `evidence_ids`, `notes`.
- **`model`:** Required: `schema_version`, `record_type`, `id`, `name`, `family_tier`, `status`, `initialization`, `architecture`, `known_limitations`, `release_readiness`. Optional: `parent_model_id`, `parameter_count`, `tokenizer_ref`, `training_history`, `evaluation_refs`, `notes`.
- **`evidence`:** Required: `schema_version`, `record_type`, `id`, `associated_refs`, `evidence_type`, `execution_command`, `environment`, `timestamp`, `result`, `artifacts`, `verification_status`. Optional: `title`, `git_commit`, `working_tree_clean`, `verified_by`, `verified_at`, `notes`.
- **`review`:** Required: `schema_version`, `record_type`, `id`, `reviewer`, `independent_review`, `reviewed_revision`, `verification_methods`, `findings`, `supporting_evidence_ids`, `verdict`, `required_corrections`, `reviewed_at`. Optional: `scope`, `notes`.
- **`decision`:** Required: `schema_version`, `record_type`, `id`, `title`, `status`, `context`, `alternatives`, `approval_status`, `superseded_decisions`. Optional: `chosen_approach`, `rationale`, `consequences`, `approved_by`, `approved_at`, `superseded_by`, `related_policies`, `evidence_ids`, `notes`.
- **`checkpoint`:** Required: `schema_version`, `record_type`, `id`, `model_id`, `experiment_id`, `status`, `retention_role`, `training_step`, `tokens_processed`, `created_at`. Optional: `validation_metrics`, `artifact_path`, `artifact_hash`, `storage_size_bytes`, `optimizer_state_ref`, `scheduler_state_ref`, `random_state_ref`, `recovery_verification`, `failure_report_ref`, `notes`.

*(Authoritative definitions always live in `.brain/schemas/*.schema.json`.)*

---

## 4. Placeholder & Identifier Conventions

1. **Human-readable text placeholders:** Begin with `"REPLACE: "` (replace completely before committing a real record).
2. **Machine-format substitution markers:** Wrapped in angle brackets — `"<REPLACE_RFC3339_TIMESTAMP>"` (e.g., `2027-01-01T05:30:00+05:30` or `2027-01-01T00:00:00Z`) and `"<REPLACE_GIT_COMMIT_SHA>"` (7–40 lowercase hex chars from `git rev-parse --short HEAD`).
3. **Example IDs (must be replaced with unique real IDs):**
   - Phase: `P99` → `P00`–`P59` (`^P[0-9]{2,3}$`)
   - Task: `TASK-000` → `TASK-001`, `TASK-005A`, `TASK-005D-R1` (`^TASK-[0-9]{3,}[A-Z]?(-R[0-9]+)?$`)
   - Experiment: `EXP-000` → `EXP-001`, `EXP-001-A` (`^EXP-[0-9]{3,}(-[A-Za-z0-9]+)?$`)
   - Hypothesis: `HYP-000` → `HYP-001` (`^HYP-[0-9]{3,}(-[A-Za-z0-9]+)?$`)
   - Dataset: `DS-EXAMPLE-01` → `DS-EN-V1`, `DS-HINGLISH-01` (`^DS-[A-Z0-9][A-Z0-9_-]*$`)
   - Model: `MDL-EXAMPLE-001` → `MDL-PICO-001`, `MDL-BASE-V1` (`^MDL-[A-Z0-9][A-Z0-9_-]*$`)
   - Evidence: `EV-000` → `EV-001` (`^EV-[0-9]{3,}(-[A-Za-z0-9]+)?$`)
   - Review: `REV-000` → `REV-001` (`^REV-[0-9]{3,}(-[A-Za-z0-9]+)?$`)
   - Decision: `ADR-000` → `ADR-001` or `UD-001` (`^(ADR|UD)-[0-9]{3,}$`)
   - Checkpoint: `CKPT-EXAMPLE-000` → `CKPT-EXP001-BEST`, `CKPT-EXP001-LATEST` (`^CKPT-[A-Za-z0-9][A-Za-z0-9_-]*$`)
4. **Unavailable values:** Leave optional numeric/timestamp/hash fields as `null` — **never** invent placeholder measurements. Note that `experiment.template.json` sets `random_seed: 0` and `checkpoint.template.json` sets `training_step: 0` / `tokens_processed: 0` strictly as initial pre-run defaults to update with real values.

---

## 5. Lifecycle Transitions, Evidence & Review Rules

- **Phase:** `planned` → `active` → `in_review` → `completed` (or `blocked`/`deferred`; `historically_reported_completed` keeps `evidence_verified: false` until verified). `completed` requires `completed_at`, `evidence_ids`, all `tasks` completed/skipped, all `completion_conditions` `met: true`, and `review_ids` when independent review is required.
- **Experiment:** `planned` → `running` → `completed` | `aborted` | `failed` | `invalid`.
  - **`failed`** = legitimate scientific failure/crash/negative result (permanently preserved per `Policy #6`).
  - **`invalid`** = compromised methodology, leak, or bug (requires `failure_report_ref` + `invalidation_reason`; metrics must not be cited).
  - Main pretraining entering `running`/`completed` requires non-blank `owner_approval_ref` (`Policy #7`); non-main runs `>15 min` GPU or `>1 GiB` writes require `owner_approval_ref` or `bounded_plan_ref` (`Policies #2–#4`).
- **Dataset:** `proposed` → `approved` → `downloaded` → `processed` → `verified` (requires verified license, cleaning, dedup, splits, SHA-256 hashes, contamination checks).
- **Model:** `planned` → `training` → `evaluating` → `verified` → `released` (requires `owner_approved: true` [`Policy #8`], `independent_review_id`, `model_card_path`, `license_spdx`, `weight_sha256`). `pretrained_weights_used` must remain `false`.
- **Evidence:** `draft` → `recorded` → `verified` (requires `verified_by`, `verified_at`).
- **Review:** `pending` → `pass` | `pass_with_conditions` | `changes_requested` | `fail`. `pass` requires `is_independent: true` and **zero** unresolved `blocker` findings.
- **Decision:** `proposed` → `accepted` (requires `owner_approved`, `approved_by`, `approved_at`, rationale, alternatives, consequences) | `rejected` | `deferred` | `superseded` (requires `superseded_by`).
- **Checkpoint:** `writing` → `saved` → `verified` (requires path, SHA-256, byte size, optimizer/scheduler/RNG refs, `recovery_verification.verified: true`) | `corrupt` (requires `failure_report_ref`) | `pruned`.

---

## 6. Common Mistakes to Avoid

- Editing files inside `.brain/templates/` instead of copying them first.
- Leaving `"REPLACE: ..."` or `"<REPLACE_...>"` markers in committed operational records.
- Treating a non-blank `owner_approval_ref` string as proof of approval without an actual owner approval artifact.
- Using `status: "failed"` for a data-leak bug (use `"invalid"` so metrics are never cited as valid).
- Putting `verdict: "pass"` on a self-check or while a `blocker` finding has `resolved: false`.
- Filling unmeasured RAM/VRAM/runtime fields with guessed numbers instead of `null`.
- Committing tokens, private emails, or binary model checkpoints into JSON records.

---

## 7. How Future `brain.py` (`P08`) Should Distinguish Templates from Records

1. **Exclude path:** Always ignore `.brain/templates/` when indexing operational records, resolving cross-file references, building DAGs, or summing experiment budgets.
2. **Filename convention:** Template files end in `*.template.json`; operational records use entity-ID filenames (`P06.json`, `EXP-001.json`, etc.).
3. **Content guards (defense-in-depth):** Reject any operational record containing `"REPLACE: "`, `"<REPLACE_"`, `"TEMPLATE ONLY"`, or example IDs (`P99`, `TASK-000`, `EXP-000`, `EV-000`, `REV-000`, `ADR-000`, `DS-EXAMPLE-01`, `MDL-EXAMPLE-001`, `CKPT-EXAMPLE-000`).

---

## 8. C Analogy: JSON Templates vs C Struct Initialization

Think of a `.schema.json` file as a **`struct` definition** (its field names, types, and valid ranges), and a `.template.json` file as a **safe zero-initialized constructor helper** (like `Experiment exp = {0};` or `default_experiment()` in C):

```c
// Analogous mental model (simplified):
Experiment exp = {
    .status = EXP_PLANNED,
    .min_free_disk_gib_reserve = 8.0,   // Policy #1 safe default
    .results = NULL,                     // unmeasured, not fabricated 0.0!
    .owner_approval_ref = NULL           // never pre-authorized
};
```

**Where the analogy breaks down:** In C, the compiler enforces struct field names and types statically, and uninitialized stack memory holds garbage; in JSON, a template file is plain text that carries explicit `null` or `"REPLACE: ..."` values and is checked at validation time by JSON Schema (and later cross-file runtime checks in `brain.py`).
