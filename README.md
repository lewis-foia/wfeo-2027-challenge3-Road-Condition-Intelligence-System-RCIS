# WFEO Hackathon 2027 — Challenge 3
## Road Condition Intelligence System (RCIS)


<<<<<<< HEAD
## 1. Product scope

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


## 2. Data and ML approach

### 2.1 Use existing labelled datasets first

Local passenger recordings are not suitable as the primary training dataset. A phone held by a passenger moves independently of the vehicle, changes orientation and captures body/seat movement, braking and turning. Without reliable event timestamps and ground-truth labels, a vibration peak cannot confidently be attributed to a pothole.

Use these external datasets instead:

| Priority | Dataset | What it offers | How to use it |
|---|---|---|---|
| Primary | [RoadSens-4M paper](https://www.nature.com/articles/s41597-026-07072-y) · [Figshare dataset](https://doi.org/10.6084/m9.figshare.30341143.v3) | 103 driving sessions; 1,034,526 synchronised sensor records; about 375.5 km; inertial sensors sampled above 100 Hz; GPS; timestamped annotations; about 2.86 hours of linked video. Classes include normal road, bump and pothole. Collected in Rajshahi, Bangladesh. | Main source for the first labelled model and pipeline demonstration. Inspect the actual schema, labels, class balance and reuse licence before use. |
| Secondary | [Mendeley Road Pavement Health Monitoring dataset](https://data.mendeley.com/datasets/4hmyws7cbc/1) | Two bus routes in Cork, Ireland; iPhone 11/13 fixed under the front seat; accelerometer at 100 Hz and GPS at 1 Hz; routes of approximately 6 km and 5 km; manual inspection; CC BY 4.0. | Use to inspect transferability or for a separate comparison after aligning sensor axes, units, labels and sampling. Do not assume it is directly interchangeable with RoadSens-4M. |

**Important dataset cautions**

- RoadSens-4M was collected in Bangladesh; the Mendeley data was collected in Ireland. Neither validates performance on Maputo roads.
- RoadSens-4M has class imbalance, including fewer pothole examples than bump examples. Inspect the actual distribution and use class-aware evaluation.
- Check each dataset's licence before redistributing it. Do not commit large raw datasets to GitHub. Store download instructions, provenance, licence and version in `data/README.md`; keep raw data out of version control unless redistribution is clearly permitted.
- Do not use unverified GitHub CSVs as the main training source. Their schema, annotation quality and licence must be checked first.


### 2.4 Keep four kinds of information separate

The API should carry explicit provenance fields, for example `data_origin`, `source_dataset`, `session_id`, `reference_label` and `prediction`. The dashboard and video must distinguish:

| Type | Meaning | Suggested marker |
|---|---|---|
| **Measured / recorded** | Sensor values actually recorded by the original dataset collectors. State the dataset, collection geography and session. | `RECORDED DATA · EXTERNAL` |
| **Ground truth** | The dataset's human/video/research annotation used as the reference label. | `REFERENCE LABEL` |
| **Model prediction** | The class returned by the trained model for a sensor window. It may be right or wrong. | `MODEL PREDICTION` |
| **Simulated** | Synthetic Maputo events, sample vehicles, offline queues or generated payloads used to demonstrate the product. | `SIMULATED` |

Do not display Bangladesh or Ireland GPS coordinates as Maputo events. Use separate synthetic Maputo coordinates for the local dashboard scenario. A simulated event must never be described as a measured road defect. If a synthetic scenario is sent through the model, label both its input as simulated and its output as a model prediction; do not treat the scenario's expected class as measured ground truth.


## GitHub repository structure

```text
wfeo-2027-challenge3-road-fleet-ai/
├── README.md                         # Shared overview, setup, API and demo URLs
├── .gitignore
├── requirements.txt                  # Or separate backend/ml requirements if needed
│
├── docs/
│   ├── technical_design.md           # Member 1; technical input from Members 2 and 3
│   ├── architecture.png              # Member 1
│   ├── api_contract.md                # Member 3
│   ├── ml_data_methodology.md         # Member 2
│   ├── feasibility_study.md           # Member 4
│   └── references.md                  # Member 4, with contributions from all
│
├── data/                              # Member 2
│   ├── README.md                      # Member 2: data links, provenance, licence, schema and download steps
│   ├── raw/                           # Downloaded originals; normally git-ignored
│   ├── annotations/                   # Label mapping and event intervals
│   ├── processed/                     # Reproducible derived features; git-ignored if large
│   └── sample/                        # Small permitted sample files only
│
├── ml/                                # Member 2
│   ├── notebooks/                     # Exploration; not required at runtime
│   ├── src/
│   │   ├── preprocessing.py
│   │   ├── features.py
│   │   ├── train.py
│   │   ├── evaluate.py
│   │   └── inference.py
│   └── models/                        # Small trained model artefact, if licence permits
│
├── backend/                           # Member 3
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
├── simulator/                         # Member 3
│   ├── event_replay.py                # Replays permitted recorded events
│   └── offline_sync.py                # Queue, retry and batch replay
│
├── frontend/                          # Member 1
│   ├── index.html
│   ├── css/
│   └── js/
│       ├── api.js
│       ├── map.js
│       ├── fleet.js
│       └── dashboard.js
│
├── tests/
│   ├── test_ml.py                     # Member 2
│   ├── test_api.py                    # Member 3
│   ├── test_sync.py                   # Member 3
│   └── test_integration.md            # Shared manual test record
│
└── submission/                        # Member 1 / Member 4 by subdirectory
    ├── final_report/                  # Member 4
    ├── video/                         # Member 1
    └── team_photo/                    # Member 1
```

Do not commit large raw datasets, secrets, `.env` files, or unlicensed video/data. Keep the root README updated with exact run commands and live demo links.


## Demo deployment and presentation

### Recommended low-cost deployment

- **Frontend:** [Vercel](https://vercel.com/docs/plans/hobby) for the static HTML/CSS/JavaScript dashboard and Git-connected deployments.
- **Backend:** [Render](https://render.com/docs/free) for FastAPI.
- **Database:** [Supabase](https://supabase.com/pricing) PostgreSQL for persistent hosted records.
- **Map:** Leaflet with OpenStreetMap tiles and visible attribution.

Render free web services sleep after 15 minutes without inbound traffic and have an ephemeral filesystem; local SQLite data can be lost on restart, redeploy or sleep. Do not use a local SQLite file as the deployed persistent database. Supabase Free projects can pause after a week of low activity, so test the service before judging and keep a demo fallback. Vercel Hobby is intended for personal/non-commercial use; check its terms if the project is commercialised.
=======
# RCIS - Road Condition Intelligence System

RCIS is a prototype system that uses vehicle sensor data and GPS
telemetry to identify potential road-surface anomalies.

The system processes accelerometer data, classifies sensor windows,
aggregates observations and presents road-condition information
through a map-based dashboard.

## Project Objectives

- Process labelled vehicle sensor datasets.
- Identify potential road-surface anomalies.
- Evaluate machine learning classification performance.
- Store and retrieve observations through a REST API.
- Visualise observations and road-segment summaries.
- Demonstrate offline event queueing and batch synchronisation.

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
rcis/
├── backend/
│   └── app/
│       ├── routes/
│       ├── services/
│       ├── config.py
│       └── main.py
├── data/
│   ├── raw/
│   ├── annotations/
│   ├── processed/
│   ├── sample/
│   └── README.md
├── docs/
├── frontend/
│   ├── css/
│   └── js/
├── ml/
│   ├── notebooks/
│   ├── src/
│   └── models/
├── simulator/
├── submission/
├── tests/
├── .env.example
├── .gitignore
├── pytest.ini
└── requirements.txt
```

## Local Setup

### 1. Clone the repository

```bash
git clone <REPOSITORY_URL>
cd rcis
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
http://127.0.0.1:8000/docs

Health endpoint:
http://127.0.0.1:8000/api/v1/health

## Testing

```bash
pytest
```

## API

Base path:

`/api/v1`

The complete API contract is maintained in:

`docs/api_contract.md`

## Data and Model Methodology

Dataset sources, provenance, preprocessing, label mapping and
model evaluation methodology are documented under `docs/`.

## Project Status

Development in progress.
>>>>>>> 5953b84 (docs: update the root README and the api_contract.md)
