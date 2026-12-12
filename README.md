# WFEO Hackathon 2027 — Challenge 3
## Road Condition Intelligence System (RCIS)

RCIS is a prototype system that uses vehicle sensor data and GPS
telemetry to identify potential road-surface anomalies.

The system processes accelerometer data, classifies sensor windows,
aggregates observations and presents road-condition information
through a map-based dashboard.

## Live Demo

| | |
|---|---|
| **Dashboard** | https://rcis-frontend.wilsonjarawani469.workers.dev/ |
| **API** | https://rcis-api.onrender.com/api/v1 |
| **API documentation** | https://rcis-api.onrender.com/api/v1/docs |
| **Health check** | https://rcis-api.onrender.com/api/v1/health |

- The dashboard requires a login (roles: viewer, operator, administrator). A walkthrough is shown in
  the submission video; demo access can be given on request.
- The API runs on a free hosting tier that sleeps when idle. **The first request can take up to a
  minute.**
- Every marker carries its origin: `RECORDED DATA · EXTERNAL` is RoadSens-4M data from Rajshahi,
  Bangladesh, shown at its real location (use "Go to data: Bangladesh"); `SIMULATED` markers in Maputo
  are generated for demonstration and are not real road defects.
- A model prediction is not a confirmed road defect. The model score is not a probability.

Check the live API from the repository root (Python 3, no extra packages):

```bash
python scripts/api_smoke_test.py                       # health check, no login
python scripts/api_smoke_test.py --email <your-account> # + data and role checks
```

## Project Objectives

- Process labelled vehicle sensor datasets.
- Identify potential road-surface anomalies.
- Evaluate machine learning classification performance.
- Store and retrieve observations through a REST API.
- Visualise observations and road-segment summaries.
- Demonstrate offline event queueing and batch synchronisation.

## Product Scope

### Product statement

The **Road Condition Intelligence System (RCIS)** uses vehicle vibration and GPS telemetry to identify **potential road-surface anomalies**, aggregate observations by road segment, and help road authorities prioritise inspections. The system is designed for low-cost deployment and intermittent connectivity.

### MVP: build these features

1. Process labelled accelerometer data from an existing public dataset.
2. Classify road windows into the classes supported by the chosen dataset, initially `normal`, `bump` and `pothole`.
3. Ingest structured events through a FastAPI backend and store them in a database.
4. Display road events and segment summaries on a Leaflet map.
5. Demonstrate offline queueing and batch synchronisation.
6. Provide a basic fleet view showing vehicle-level vibration events, without diagnosing mechanical faults.
7. Deploy a public demonstration dashboard and API where feasible.

### Explicitly out of scope for this sprint

- Collecting a new Maputo sensor dataset. The team has no dedicated vehicle, fixed sensor setup or event-logging resources. This is **not a dependency** for the prototype.
- Building or installing physical ESP32/IMU/GPS/GSM hardware.
- Predicting specific suspension, engine, brake or drivetrain faults.
- Classifying floods or mud from vibration alone.
- Integrating a live SMS gateway.
- Claiming operational validation in Mozambique or proven reductions in breakdowns and road-repair times.

## Technology Stack

### Backend
- Python
- FastAPI
- SQLAlchemy
- PostgreSQL

### Machine Learning
- NumPy
- Pandas
- SciPy
- Scikit-learn
- Joblib

### Frontend
- HTML
- CSS
- JavaScript
- Leaflet
- OpenStreetMap

## Repository Structure

```text
wfeo-2027-challenge3-Road-Condition-Intelligence-System-RCIS/
├── README.md                         # Shared overview, setup, API and demo URLs
├── CONTRIBUTING.md                   # Git workflow and naming conventions
├── .gitignore
├── .gitattributes                    # Line-ending normalisation
├── .env.example                      # Environment variable template (copy to .env)
├── pytest.ini
├── requirements.txt                  # Or separate backend/ml requirements if needed
│
├── docs/
│   ├── technical_design.md           # Member 1; technical input from Members 2 and 3
│   ├── architecture.png              # Member 1
│   ├── api_contract.md               # Member 3
│   ├── ml_data_methodology.md        # Member 2
│   ├── feasibility_study.md          # Member 4
│   └── references.md                 # Member 4, with contributions from all
│
├── data/                             # Member 2
│   ├── README.md                     # Member 2: data links, provenance, licence, schema and download steps
│   ├── raw/                          # Downloaded originals; git-ignored
│   ├── annotations/                  # Label mapping (label_mapping.csv) and event intervals
│   ├── processed/                    # Reproducible derived features; git-ignored
│   └── sample/                       # Small permitted sample files only
│
├── ml/                               # Member 2
│   ├── notebooks/                    # Exploration and audit scripts; not required at runtime
│   ├── src/
│   │   ├── preprocessing.py
│   │   ├── features.py
│   │   ├── train.py
│   │   ├── evaluate.py
│   │   └── inference.py
│   ├── models/                       # road_condition_model.joblib + .json metadata, if licence permits
│   └── reports/                      # Audit and evaluation metrics
│
├── backend/                          # Member 3
│   └── app/
│       ├── main.py
│       ├── schemas.py
│       ├── database.py
│       ├── routes/
│       │   ├── telemetry.py
│       │   ├── roads.py
│       │   └── fleet.py
│       └── services/
│           ├── inference.py
│           └── sync.py
│
├── simulator/                        # Member 3
│   ├── event_replay.py               # Replays permitted recorded events
│   └── offline_sync.py               # Queue, retry and batch replay
│
├── frontend/                         # Member 1
│   ├── index.html
│   ├── css/
│   └── js/
│       ├── api.js
│       ├── map.js
│       ├── fleet.js
│       └── dashboard.js
│
└── tests/
    ├── test_ml.py                    # Member 2
    ├── test_api.py                   # Member 3
    ├── test_sync.py                  # Member 3
    └── test_integration.md           # Shared manual test record
```

The final report is maintained in `submission/final_report/` and uploaded to Zealous together with the demo video and team photo. The video and photo are not stored in this repository.

**Current state of this repository.** The ML pipeline, trained model, documentation, API test script
(`scripts/api_smoke_test.py`) and demo-event generator (`simulator/make_demo_events.py`) are here. The
deployed backend (FastAPI) and dashboard are maintained by Member 3 in a separate deployment repository
and are not yet merged into `backend/` and `frontend/`; until then, use the live links above.

Do not commit large raw datasets, secrets, `.env` files, or unlicensed video/data. Keep the root README updated with exact run commands and live demo links. See [CONTRIBUTING.md](CONTRIBUTING.md).

## Local Setup

### 1. Clone the repository

```bash
git clone https://github.com/lewis-foia/wfeo-2027-challenge3-Road-Condition-Intelligence-System-RCIS.git
cd wfeo-2027-challenge3-Road-Condition-Intelligence-System-RCIS
```

### 2. Create a virtual environment

Windows:

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
```

Linux/macOS:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 3. Install dependencies

```bash
python -m pip install --upgrade pip
pip install -r requirements.txt
```

### 4. Configure environment variables

Windows:

```powershell
Copy-Item .env.example .env
```

Linux/macOS:

```bash
cp .env.example .env
```

Update `.env` with the local database configuration.

### 5. Start the API

Run from the repository root:

```bash
uvicorn backend.app.main:app --reload
```

API:
http://127.0.0.1:8000

Interactive API documentation:
http://127.0.0.1:8000/api/v1/docs

Health endpoint:
http://127.0.0.1:8000/api/v1/health

The backend code is not yet in this repository (see "Current state" above), so the steps in this section
apply once it is merged. The live API is linked in **Live Demo**.

## Testing

```bash
pytest
```

Test the live API (read-only; add `--write` with an operator account to also check that a re-sent event
is reported as a duplicate and not stored twice):

```bash
python scripts/api_smoke_test.py --email <your-account>
```

## API

Base path:

`/api/v1`

The complete API contract is maintained in:

`docs/api_contract.md`

## Data and Model Methodology

Dataset sources, provenance, preprocessing, label mapping and
model evaluation methodology are documented under `docs/`.

To reproduce the baseline model, download the dataset as described in
[data/README.md](data/README.md), then run from the repository root:

```bash
python -m ml.src.train      # writes ml/models/road_condition_model.joblib and ml/reports/metrics.md
python -m ml.src.evaluate   # re-evaluates the saved model on its held-out sessions
```

The trained model (`ml/models/road_condition_model.joblib`, saved with scikit-learn 1.8.0) is committed,
so inference works without downloading the dataset. Full method: `docs/ml_data_methodology.md`.

### Demo events

`simulator/make_demo_events.py` builds JSON files of events, all scored by the trained model: replayed
windows from held-out RoadSens-4M sessions (kept at their Bangladesh coordinates) and simulated Maputo
drives along OpenStreetMap roads (marked `synthetic`). An operator imports them in the dashboard with
"Queue events from a JSON file".

```bash
python -m simulator.make_demo_events roadsens --sessions 3
python -m simulator.make_demo_events maputo --roads maputo_roads.geojson
```

## Project Status

Submitted to the WFEO Hackathon 2027 (Challenge 3) on 12 December 2026. Prototype maturity is about
TRL 4: the full data → model → API → dashboard flow works on public and simulated data, but it has
**not** been validated on Maputo roads.
