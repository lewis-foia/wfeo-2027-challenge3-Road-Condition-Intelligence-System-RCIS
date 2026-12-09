# Contributing to RCIS

Git workflow and naming conventions for the RCIS team, WFEO Hackathon 2027 · Challenge 3.

During the hackathon the priority is a working, integrated prototype. These rules keep `main` usable and avoid the mistakes that cost the most time: committed conflict markers, accidental data or large files, and mismatched names between components.

---

## 1. Ownership and shared files

| Member | Area | Owned paths |
|---|---|---|
| Member 1 | Architecture, UI/UX, demo video | `frontend/`, `docs/architecture.md`, `docs/architecture.png`, `docs/technical_design.md` |
| Member 2 | Data and machine learning | `data/`, `ml/`, `tests/test_ml.py`, `docs/ml_data_methodology.md` |
| Member 3 | Backend, offline sync, integration | `backend/`, `simulator/`, `tests/test_api.py`, `tests/test_sync.py`, `docs/api_contract.md` |
| Member 4 | Feasibility study and report | `docs/feasibility_study.md`, `docs/references.md` |

**Shared files** affect everyone:
- `README.md`, `CONTRIBUTING.md`, `LICENSE`
- `.gitignore`, `.gitattributes`, `.env.example`
- `requirements.txt`, `pytest.ini`
- `docs/api_contract.md` and `tests/test_integration.md`

Announce a change to a shared file in the team chat **before** making it. Changing `docs/api_contract.md` after its freeze needs a written decision, recorded in the contract (see its section 8).

---

## 2. Branches (optional)

`main` is the shared integration branch, and everyone may commit to it directly. Create a branch only when a task needs isolated work.

Branch names are lowercase, hyphen-separated, with a type prefix, and describe the work rather than the person:

```plaintext
feat/<description>   fix/<description>   docs/<description>   test/<description>   chore/<description>
```

Examples: `feat/dataset-audit`, `feat/fastapi-ingestion`, `fix/api-event-validation`, `docs/api-contract`.

---

## 3. Commit messages

Use [Conventional Commits](https://www.conventionalcommits.org/), written in English, short and specific (≤ 72 characters, imperative mood):

```plaintext
<type>: <short description>
<type>(<scope>): <short description>    # scope is optional
```

| Type | Purpose | Example |
|---|---|---|
| `feat` | New functionality | `feat(ml): add session-grouped training` |
| `fix` | Bug correction | `fix: handle missing GPS coordinates` |
| `docs` | Documentation | `docs: update API contract` |
| `test` | Tests | `test: add event validation tests` |
| `refactor` | Code restructuring without behaviour change | `refactor: simplify feature extraction` |
| `chore` | Configuration and maintenance | `chore: add project dependencies` |

Optional scopes: `ml`, `data`, `backend`, `simulator`, `frontend`, `docs`.

Commit after each coherent, working step rather than accumulating large changes.

---

## 4. Daily workflow

**Before starting work:**

```bash
git switch main
git pull --rebase origin main        # with uncommitted work: git pull --rebase --autostash origin main
```

**After making changes:**

```bash
git status                           # 1. review what changed
git add <files-or-folders>           # 2. stage explicitly; do NOT use `git add .`
git diff --cached --check            # 3. must print nothing: catches leftover conflict markers and whitespace errors
git diff --cached --stat             # 4. confirm no data, models, .env, videos or stray files are staged
pytest                               # 5. if you changed Python code
git commit -m "feat: add sensor preprocessing"
git pull --rebase origin main        # 6. integrate others' work
git push origin main
```

**Why not `git add .`:** it stages everything in the folder, including local notes, downloaded data and large files. Staging paths explicitly is the main protection against committing something that must not be public.

**Collaboration rules:**

1. Pull before starting work, and pull again before pushing.
2. Commit small, working steps regularly.
3. Announce changes to shared files first (section 1).
4. Avoid two people editing the same file at the same time.
5. **Never commit conflict markers.** After resolving a merge or rebase conflict, run:
   ```bash
   git grep -n -E '^(<<<<<<<|>>>>>>>)( |$)'   # must print nothing
   ```
   Tell the affected member if you resolved a conflict in their file.
6. Never commit `.env` files, credentials, passwords, tokens or private keys.
7. Never force-push (`git push --force`) to `main`.
8. Keep `main` runnable: if you break it, fix or revert it straight away.

---

## 5. Pull requests (optional)

Use a pull request when a branch needs review before integration. The title follows the commit format, e.g. `feat: implement RoadSens-4M preprocessing`. The description should cover:

1. What was implemented.
2. Files or modules affected.
3. How it was tested.
4. Known limitations or integration requirements.

---

## 6. Naming conventions

| Item | Convention | Example |
|---|---|---|
| Directories | lowercase, `snake_case` when multi-word | `backend/`, `final_report/` |
| Python files and modules | `snake_case` | `preprocessing.py` |
| Python functions and variables | `snake_case` | `extract_features()` |
| Python classes | `PascalCase` | `RoadEvent`, `InvalidWindowError` |
| Python constants | `UPPER_SNAKE_CASE` | `SAMPLING_RATE_HZ` |
| Test files | `test_<area>.py` | `tests/test_ml.py` |
| Notebooks and exploratory scripts | two-digit order prefix + `snake_case` | `ml/notebooks/01_audit.py` |
| JavaScript files | lowercase, hyphen-separated when multi-word | `map.js`, `event-detail.js` |
| JavaScript functions and variables | `camelCase` | `fetchEvents()` |
| JavaScript constants | `UPPER_SNAKE_CASE` | `API_BASE_URL` |
| CSS classes and HTML ids | `kebab-case` | `.event-badge`, `#map-panel` |
| JSON fields | `snake_case` | `event_id`, `data_origin` |
| Enum values (API, database) | lowercase `snake_case` | `external_recorded`, `pothole` |
| API paths | lowercase, plural nouns, versioned | `/api/v1/events`, `/api/v1/events/batch` |
| Environment variables | `UPPER_SNAKE_CASE` | `DATABASE_URL`, `MODEL_PATH` |
| Documentation | lowercase `snake_case` | `docs/api_contract.md` |
| Standard repository files | conventional upper case | `README.md`, `CONTRIBUTING.md`, `LICENSE` |
| Dated notes and reports | `YYYY-MM-DD_description.md` | `2026-12-09_ml_findings_for_team.md` |
| Model version strings | `<algorithm>-<name>-<major>.<minor>` | `rf-baseline-0.1` |
| Branches | see section 2 | `feat/model-training` |

Avoid ambiguous names such as `final.csv`, `test2.py`, `new_version.json` or `data_final_v2.csv`.

---

## 7. Data files

- Keep raw, processed and sample data in `data/raw/`, `data/processed/` and `data/sample/`.
- Preserve original file names of downloaded datasets where practical. Document every renamed, cleaned, filtered or transformed file in `data/README.md`.
- Derived files name their source and content, e.g. `data/processed/roadsens4m_windows.npz`, `data/sample/sample_events.json`.
- Raw and processed data are git-ignored and are **never** committed.
- Check the dataset licence before committing anything derived from it. RoadSens-4M is **CC BY 4.0**: derived files are allowed with attribution (see `data/README.md`).
- External, local and synthetic data stay separate (`data_origin`), as defined in `docs/api_contract.md`.

---

## 8. Large files, models and submission material

- **Size limit:** no file over **10 MB** without team agreement. GitHub warns at 50 MB and rejects files over 100 MB.
- **Model artefacts:**
  - Training always writes `ml/models/road_condition_model.joblib` and its metadata `ml/models/road_condition_model.json`. The file name never changes; `MODEL_PATH` points to it.
  - The **metadata file is the single source of truth for `model_version`**. If `MODEL_VERSION` is set in `.env`, it must equal the metadata value, and the backend should read it with `ml.src.inference.get_model_info()`.
  - The dataset licence (CC BY 4.0) allows committing the model with attribution. It stays git-ignored until it is whitelisted in `.gitignore` with `!ml/models/road_condition_model.*`.
- **Submission material:** the final video, team photo and final report PDF are uploaded to **Zealous**, not committed.
  - Raw recordings and drafts go in the team's shared drive.
  - `submission/` may only hold small source or link files.
  - Video and audio files are git-ignored.
- **Local notes and scratch files** go in `tmp/`, which is git-ignored.

---

## 9. Configuration and sensitive files

- Commit `.env.example` with every required variable name and a placeholder value. Keep it in sync whenever a variable is added, renamed or removed.
- The real `.env` stays local and is git-ignored.
- Never commit API keys, tokens, passwords, database URLs with credentials, or private keys. If one is committed by mistake, tell the team and rotate the secret; deleting the file is not enough.

---

## 10. Line endings

`.gitattributes` stores text files with LF line endings in the repository. Windows users check out CRLF automatically. Nobody needs to change editor settings; just don't override `.gitattributes`.

---

## 11. Releases

Tag the versions the team hands in, so the submitted state can always be found:

```bash
git tag -a v1.0.0-rc.1 -m "Release candidate at feature freeze"   # Sat 12 Dec, 08:00 CAT
git tag -a v1.0.0      -m "Version submitted to WFEO"               # after the Zealous upload
git push origin --tags
```

---

## 12. Licence

The repository licence is still to be agreed by the team. Until a `LICENSE` file is committed, all rights remain with the authors. Third-party data keeps its own terms in every case; RoadSens-4M is CC BY 4.0 and must be credited.

---

## 13. Collaboration principles

- Keep `main` working; integrate early instead of at the end.
- Follow the agreed repository structure and `docs/api_contract.md`.
- Communicate changes that affect other components before making them.
- Test before committing and pushing.
- Prefer small, understandable commits over large, unrelated ones.
