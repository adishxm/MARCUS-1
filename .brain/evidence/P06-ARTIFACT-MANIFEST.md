# P06 Canonical Artifact Checksum & Commit Manifest (`cbb0ad7`)

**Task:** `P06 / TASK-007-R3` (repaired in uncommitted `TASK-007-R4`)  
**Baseline Commit:** `cbb0ad7` (`cbb0ad70f4df50aa44396c20ba1f5013e60d745a`)  
**Evidence Status:** **`recorded` — NOT independently verified**  
**Machine-Readable Records:** `EV-001.json`, `EV-002.json`, `EV-003.json` (**20 / 20** unique artifact paths covered)

> **Canonical Git Blob vs Working-Tree Hash Notice:** All SHA-256 digests and byte sizes below are **canonical raw Git blob hashes** computed directly from committed objects via Python `subprocess.check_output(["git", "show", "cbb0ad7:<path>"])` in binary mode (no decoding, re-encoding, or newline normalization). Local Windows checkouts may show different byte sizes/hashes when Git converts `LF` → `CRLF` (notably `.gitignore`, `requirements.txt`, and `P06.json`). Current uncommitted `TASK-007-R3`/`R4` edits to `P06.json`, `START-HERE.md`, `PROJECT.md`, `test_validate_governance.py`, and `validators/README.md` are **not** part of commit `cbb0ad7`.

---

## 1. Verified Git Commit Lineage (`cc42408`–`cbb0ad7`)

All 13 commits confirmed as valid Git `commit` objects via `git cat-file -t`:

| Short SHA | Full SHA | Date | Summary |
| :--- | :--- | :--- | :--- |
| `cc42408` | `cc4240808445d4d1dd42d6ad6ecf7b68df32dad0` | `2027-01-01` | Initial commit |
| `e287ffc` | `e287ffc8d1ff06711a57a317adad691c93041073` | `2027-01-01` | chore: record MARCUS-1 Python 3.12 and CUDA 13.2 dependencies |
| `5c88169` | `5c88169d742501a4941b9bee4eef0257bed0d6d2` | `2027-01-01` | docs(brain): establish MARCUS-1 research governance v1.0.0 and ratify nine foundational policies |
| `e9203a5` | `e9203a56d429a6e22005607698cbeb63632fc432` | `2027-01-01` | chore: protect ML artifacts, datasets, checkpoints and credentials from accidental Git tracking |
| `13d88d7` | `13d88d7854f28ac89edbdb935154cece21e37e17` | `2027-01-01` | docs(brain): establish agent operating instructions and synchronize research context |
| `d1f9767` | `d1f97670629460d1b1edf1c10202c2645e93cc64` | `2027-01-01` | feat(brain): establish eight research schemas with lifecycle validation and experiment authorization constraints |
| `09d3c79` | `09d3c791e006edbd31a1faedfb61b1cd158b3bb3` | `2027-01-01` | docs(brain): establish 60-phase dependency-driven roadmap with research milestones and feature traceability |
| `7f13c54` | `7f13c542ca87adb1977822675475787011a12fbd` | `2027-01-01` | feat(brain): upgrade phase schema to v1.1.0 with roadmap alignment, resource constraints and timestamp validation |
| `352f3c5` | `352f3c5f0cf78ea787f87db8f544d3a51b5b5f49` | `2027-01-01` | feat(brain): establish 60 machine-readable phases with 200 implementation tasks and validated dependency graph |
| `86ba715` | `86ba71545fa8f710de0746574d8bf3973ce07ed3` | `2027-01-01` | docs(brain): reconcile P06 governance roadmap and restore pending template and validation tasks |
| `8bc1fae` | `8bc1fae4ca0849769c948b3fbb11f45a802fc5d2` | `2027-01-01` | feat(brain): add eight schema-aligned research record templates and contributor guidance |
| `1accf07` | `1accf07a0bd2cf4b293bd3b0efd974aba46d9196` | `2027-01-01` | feat(brain): implement static governance validator with 83 regression tests and completion integrity enforcement |
| `cbb0ad7` | `cbb0ad70f4df50aa44396c20ba1f5013e60d745a` | `2027-01-01` | fix(brain): enforce Git revision integrity for independent reviews and expand regression suite to 93 tests |

---

## 2. Canonical Git Blob SHA-256 Checksums (20 Key Files at `cbb0ad7`)

| Path | Git Blob Bytes | Canonical Git Blob SHA-256 | Current Working-Tree Note |
| :--- | ---: | :--- | :--- |
| `AGENTS.md` | 13,067 | `a5c4170c207f6c09230f974691f71e83fbb6ffd63d70761f7173c13219776126` | Identical |
| `.gitignore` | 9,300 | `4403fccbb2b9ce126da5d807ca2355a85b0ea970d455f83432940e5f55469bc6` | CRLF checkout (9775 B) |
| `requirements.txt` | 750 | `2e1b0bb4cf020bc489bbc37ddd0359dcd274d625fa8be51a8d8ef31a26b9ac74` | CRLF checkout (788 B) |
| `.brain/CONSTITUTION.md` | 41,429 | `0e7bdb672af989cfe9c1021dacdcbc726b740d205e9b64dd607fc8c74e13c2ec` | Identical |
| `.brain/PROJECT.md` | 31,634 | `72bb2ecef4ea058ff7804c711c856f7562cf21357a7222810e262b543b4c07c8` | Modified in working tree (31887 B) |
| `.brain/START-HERE.md` | 23,805 | `7452b5a2e13206e5fcdee41301356105efb7f19ef0aec4e79609df080f06c988` | Modified in working tree (24611 B) |
| `.brain/ROADMAP.md` | 48,981 | `c40c89edc8a06fcfaf98a89d9cbd3ad9e573f960fbe0755e1d88fc5d622f3cc4` | Identical |
| `.brain/phases/P06.json` | 6,271 | `4b2e6c41869897b9a8e9c4cb41d785f45facf6181b9d5510207408d81a211f71` | Modified in working tree (6994 B) |
| `.brain/schemas/phase.schema.json` | 13,590 | `55678936bcfeb7a8c1a1eaae5f05598ed5d744412f53517d408850c183cea89f` | Identical |
| `.brain/schemas/experiment.schema.json` | 12,513 | `7060b4e95ba31699377a76feb123d9ea83b107fe642d1cac1a5ca1101228934b` | Identical |
| `.brain/schemas/dataset.schema.json` | 7,245 | `a122b10e379bc6db09917671c5b4144ef3b15e9b7a85a8a361652c58ad57ff23` | Identical |
| `.brain/schemas/model.schema.json` | 7,173 | `06e0080983ea94bb8566b7c36153a279390f9673683f9dc998e1569b75ba01fa` | Identical |
| `.brain/schemas/evidence.schema.json` | 4,519 | `9950b97501685402826055631bab98dfa94189b87f54ec7cc11db80958448c1e` | Identical |
| `.brain/schemas/review.schema.json` | 4,578 | `5e76ae3ce0cb881ab250f0ccd51be7e8ba7b376fe5fb0c6ab4a0f383fd3aaff3` | Identical |
| `.brain/schemas/decision.schema.json` | 4,009 | `f12495c4da05c36ac9df6feedfce7d85c67f9ee1d83ac91fe4a4a0ae0b6b9923` | Identical |
| `.brain/schemas/checkpoint.schema.json` | 4,758 | `7900f513b5edb57a4403687110cb2f42d899b2e3e073e835fda64a5b78fb70e4` | Identical |
| `.brain/templates/README.md` | 11,839 | `ec176bc86536ded705e149bdfac4004def96d13d1d6fa26695ea31ac384651b7` | Identical |
| `.brain/validators/validate_governance.py` | 69,768 | `4267fd4e0e732e5e7b517fe4a5ae1e22fd5de3a12b1c3325bdc4fbb1a6f4b3fc` | Identical |
| `.brain/validators/test_validate_governance.py` | 55,030 | `571350064dd9e921d4c0ff6d9ac5ef990fa8612de7dd943325407678e645c82c` | Modified in working tree (60188 B) |
| `.brain/validators/README.md` | 13,346 | `e5d6cfa30186c2da3e6563359dba77b71f012ecc72a8c6a0ed615ad1120f9168` | Modified in working tree (13543 B) |

---

## 3. Historical Corrections Applied in `TASK-007-R4` (Uncommitted)

Previous `TASK-007-R3` manifest recorded **working-tree** hashes (Windows `CRLF` on `.gitignore`, `requirements.txt`, `P06.json`), had a truncated 60-character typo on `.brain/PROJECT.md`, and omitted `.brain/PROJECT.md` and `.brain/START-HERE.md` from `EV-001`–`EV-003` (`18/20` coverage). All 20 canonical Git blob digests and byte sizes are now generated programmatically and match `EV-001`–`EV-003` identically (`20/20` coverage).

---

## 4. `P00`–`P05` Historical Completion Distinction

- `P00`–`P05`: `status = "historically_reported_completed"`, `historical_completion.evidence_verified = false`, `evidence_ids = []`.

---

## 5. Exact Baseline Verification Summary (`cbb0ad7`)

- **Live validator (`--verbose`):** `2027-01-01T12:47:01+05:30`, exit `0`, `7/7` checks passed, `0` errors, `0` warnings, `1.6951s`.
- **Live validator (`--json`):** exit `0`, `7/7` checks passed, `0` errors, `0` warnings, `1.7351s`.
- **Historical `cbb0ad7` regression suite (pre-`R3` evidence files):** `2027-01-01T12:47:07+05:30` → `12:49:32+05:30`, `Ran 93 tests in 144.169s — OK` (`145.064s` wall-clock), exit `0`.
- **Independent post-`R3` audit finding (preserved verbatim):** Static validator `7/7 PASS`, regression suite **`80/93 PASS` (`13` failures, `157.601s`)** caused by `_make_fixture()` leaving `.brain/evidence/` empty while `P06.json` referenced `EV-001`–`EV-003`.
- **Environment:** `Windows-10-10.0.26300-SP0` (Windows 11 Build 26300), global `Python 3.10.11`, `jsonschema 4.26.0` (no `'date-time'` format plugin), RTX 4050 Laptop GPU (`6141 MiB` total / `5878 MiB` free, driver `610.47`), `C:` free `25.70 GiB`. Project `.venv` (`Python 3.12.16`) lacks `jsonschema`.
