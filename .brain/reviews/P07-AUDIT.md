# MARCUS-1 Phase `P07` Pre-Closure Audit Report

**Phase:** `P07` — Repository Layout, License (`UD-001`) & Packaging Spec (`CORE`)  
**Prepared Under:** `TASK-004C` (recording external independent technical review)  
**Audited Revision:** `61151b1` (`61151b17b3a0ef115ebe8cd5c67908d6efcef1af`) on `research/repository-foundation` *(base: `05ed548`)*  
**Audit Date:** `2027-01-01`  
**Phase Status:** **`completed` — INDEPENDENT TECHNICAL REVIEW `PASS` (`REV-002`); OWNER-APPROVED `P07` CLOSURE (`2027-01-01`)**<br>
**Recorded By:** Implementation / Evidence-Recording Agent (Antigravity) · **Independent Technical Reviewer:** ChatGPT Codex (`separate_agent`) · **Closure Approved By:** Aditya Kumar Sharma (project owner, `2027-01-01`)

> **Closure & Authority Notice:** External independent technical reviewer **ChatGPT Codex** issued verdict **`pass`** in [REV-002.json](REV-002.json) supported by verified evidence [EV-005.json](../evidence/EV-005.json) at commit `61151b17b3a0ef115ebe8cd5c67908d6efcef1af`. Project owner **Aditya Kumar Sharma** explicitly approved **`P07` closure** on **`2027-01-01`** (`"Approve P07 closure"`, `completed_at: "2027-01-01T15:41:46+05:30"`). Antigravity recorded the supplied review evidence faithfully and did **not** independently review its own implementation. Closing `P07` applies exclusively to `P07` and does **not** authorize `P08`, package builds/installations, dataset downloads, training (`Policy #7`), public releases (`Policy #8`), or financial expenditure (`Policy #9`).

---

## 1. Commit History Inspected (`05ed548`..`61151b1`)

All seven commits introduced on `research/repository-foundation` since the `P06` merge baseline (`05ed548`):

- `f8652cc` — `TASK-001`: `ADR-001.json` (`Apache-2.0` for original code, training engine, and `.brain/`; model weights deferred pending `UD-002`; `UD-001` partial)
- `fb007e8` — `TASK-002`: `ADR-002.json` (resolving `UD-011`: hybrid modular research architecture under `src/marcus/`)
- `4cebb06` — `TASK-003A`: Official verbatim `Apache-2.0` root `LICENSE`
- `8f5b879` — `TASK-003B`: Adaptive SVG brand wordmarks (`docs/assets/marcus-1-{dark,light}.svg`) and expanded `README.md`
- `9514699` — `TASK-003`: Vertical `flowchart TD` Transformer architecture diagram correction
- `62868da` — `TASK-004A`: Minimal PEP 517/518/621/639 `pyproject.toml` packaging specification (`marcus-1` / `src/marcus`, zero declared runtime deps, `namespaces = false`)
- `61151b1` — `TASK-004B`: Licensing gate clarification and `P07` / `P18` reconciliation (owner-authorized for clarification only)

---

## 2. Independent Technical Review Results (`ChatGPT Codex`)

| Check | Reported Outcome | Details |
| :--- | :--- | :--- |
| Static governance validator | **`7/7 PASS`** | `0` errors, `0` warnings, `2.3641s`, exit code `0` (`Python 3.10.11` / `jsonschema 4.26.0`) |
| Full regression suite | **`107/107 PASS`** | `228.718s`, exit code `0` (`2027-01-01T15:25:00.4797341+05:30` → `2027-01-01T15:28:50.2239142+05:30`) |
| Clean-tree & tracking check | **PASS** | Clean working tree at `2027-01-01T15:28:55.0715060+05:30`; local `HEAD` matches upstream tracking revision |
| Packaging metadata check | **PASS (metadata only)** | `Python 3.12.16` / `setuptools 84.2.1`; TOML parsing and `setuptools` validation passed; `0` declared runtime dependencies |
| Whitespace / diff check | **PASS** | `git diff --check` against `05ed548` passed |
| ADR inspection | **PASS** | `ADR-001` and `ADR-002` owner approval records inspected |
| License integrity | **PASS** | Canonical Git blob SHA-256 of `LICENSE`: `cfc7749b96f63bd31c3c42b5c471bf756814053e847c10f3eb003417bc523d30` |
| Deferred licensing safeguards | **PASS** | `P18` dataset licensing safeguards preserved; model-weight licensing remains deferred under `UD-001` pending `UD-002` |
| Blocking findings | **None** | Verdict: **`pass`** (`REV-002.json`) |

---

## 3. Canonical Git Blob Artifact Manifest (`61151b17b3a0ef115ebe8cd5c67908d6efcef1af`)

All byte sizes and SHA-256 digests were computed directly from raw binary Git objects (`git show 61151b17b3a0ef115ebe8cd5c67908d6efcef1af:<path>`), matching [EV-005.json](../evidence/EV-005.json):

| Path | Bytes | Canonical Git Blob SHA-256 |
| :--- | ---: | :--- |
| `.brain/decisions/ADR-001.json` | `8,539` | `55e8f5b982a8c935f296fbba453e475ccaf403fc17f44f0c1e34864088950738` |
| `.brain/decisions/ADR-002.json` | `9,455` | `6d9064193ca2c3178d07d98ec0c17424885369291fecc0027e36283584899ff5` |
| `.brain/phases/P07.json` | `5,418` | `c17d9730e000036fbadb902fe83a68254a62adbc468148f7196b7dd0aa011061` |
| `.brain/phases/P18.json` | `4,448` | `e304fddf522c2bf06c2e472a9c11d4e1d618e951049b46fc7b7a71e75b46d57b` |
| `.brain/PROJECT.md` | `33,280` | `ed6f03543896517a6cecc160cc55950b3ef602c86bda43b980b40eea58a50bbf` |
| `.brain/START-HERE.md` | `27,381` | `2fe41fb05261ae5fb0a3bc239ec476eaa452fb3a2501160deba04c342592a6a3` |
| `.brain/ROADMAP.md` | `49,559` | `7d3b4a8e5de627aa727f1d5b10e8e7f3e34201164a8679313bb36db3b85676e0` |
| `LICENSE` | `11,358` | `cfc7749b96f63bd31c3c42b5c471bf756814053e847c10f3eb003417bc523d30` |
| `README.md` | `20,120` | `7cdbcc05928f64747bcbdc2307d8163a3d79312bb4260da1403f28daede3b9ea` |
| `docs/assets/marcus-1-dark.svg` | `1,105` | `0b5f35398968e19c13f59b78c6993c124836f81eb42b6a36241e082e2b569c21` |
| `docs/assets/marcus-1-light.svg` | `1,105` | `8ef015d5eb4601853662ca9333e081ac0a5b3bf4e3afea9eeb96ced5bcb0615e` |
| `pyproject.toml` | `1,174` | `c0390a12c4a479e79141acfa753b7dd8d151b71381d22aa7c78aa7466fe32278` |

---

## 4. Licensing Gate Verification (`TASK-004B` Clarified Criteria)

1. Original source-code licensing documented (`Apache-2.0` in `ADR-001` and root `LICENSE`) — **verified**.
2. `Apache-2.0` licensing boundaries preserved (no automatic relicensing of third-party code, data, weights, publications, or branding) — **verified**.
3. Third-party datasets retain their respective source licenses — **verified**.
4. Model-weight licensing remains deferred under `UD-001` pending `UD-002` — **verified**.
5. Dataset-specific licensing and redistribution rights must be verified before acquisition or tokenizer fitting under `P18` — **verified** (`P18.json` remains `planned`; no dataset approved).

---

## 5. Non-Blocking Limitations & Deferred Scope

1. **Package build & installation unverified:** `pyproject.toml` passed TOML parsing and `setuptools 84.2.1` metadata checks only; `src/marcus/`, wheel/sdist builds, and editable installs remain deferred until later phases.
2. **Deferred decisions:** `UD-001` remains partially resolved (model weights deferred); `UD-002` remains open under `P18`; no training dataset has been approved.
3. **Validator Python split:** Static governance validation and regression tests ran on global `Python 3.10.11` (`jsonschema 4.26.0`, no `'date-time'` format plugin); project `.venv` (`Python 3.12.16`) does not carry `jsonschema`.
4. **No `P06` or `P18` changes in `TASK-004C`:** `P06` remains `completed` (`REV-001` / `EV-004`); `P18` remains `planned`.

---

## 6. `P07` Technical Completion Conditions & Owner Closure Gate

| Condition | Status | Basis |
| :--- | :---: | :--- |
| `UD-001` and `UD-011` ADRs accepted | **`met: true`** | `ADR-001.json` (`f8652cc`), `ADR-002.json` (`fb007e8`), inspected in `REV-002` / `EV-005` |
| `LICENSE` and `README.md` verified and reviewed | **`met: true`** | `4cebb06`, `8f5b879`, `9514699`, `61151b1`; `REV-002` / `EV-005` |
| `pyproject.toml` packaging specification verified and reviewed *(build/install deferred until `src/marcus/` exists)* | **`met: true`** | `62868da`; TOML + `setuptools 84.2.1` metadata validation in `REV-002` / `EV-005` |
| **Explicit owner closure approval (`owner_approval_required: true`)** | **APPROVED** | Aditya Kumar Sharma, `2027-01-01`, `"Approve P07 closure"` (`completed_at: "2027-01-01T15:41:46+05:30"`) |
