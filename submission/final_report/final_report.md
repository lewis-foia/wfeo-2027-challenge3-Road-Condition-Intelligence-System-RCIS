# Road Condition Intelligence System (RCIS)
## Final Report — WFEO Hackathon 2027, Challenge 3

| | |
|---|---|
| **Project** | Road Condition Intelligence System (RCIS) |
| **Challenge** | WFEO Hackathon 2027 — Challenge 3 |
| **Team roles** | M1 Architecture, UI/UX & Video · M2 Data & ML · M3 Backend & Offline Sync · M4 Feasibility, Costs & Final Report |
| **Report owner** | Member 4 |
| **Status** | Final, for submission (12 Dec 2026) |
| **Cost basis** | USD primary, MZN indicative · **1 USD = 63.91 MZN** (Banco de Moçambique mean, 11 Dec 2026) |
| **Submission** | Internal target Sat 12 Dec 2026 23:59 CAT · Official Sun 13 Dec 2026 01:59 CAT |

> Every factual claim and price is traceable in `docs/references.md`. Live prototype links are in
> Appendix B.

---

## 1. Executive summary

RCIS is a low-cost, offline-first prototype that converts vehicle vibration and GPS telemetry into
road-surface observations, classifies one-second sensor windows into `normal`, `bump` and `pothole`,
aggregates observations by road segment, and presents them on an OpenStreetMap/Leaflet dashboard so
road authorities can prioritise inspections.

Three points define the project's honesty and its value:

1. **The prototype is software, not hardware.** It runs on a public dataset (RoadSens-4M, Bangladesh)
   and adds no field hardware. Hardware cost in this sprint is therefore **≈ USD 0**.
2. **A future embedded unit is specified and costed**, not claimed to exist. Its bill of materials is
   built from dated, linked distributor prices and estimated at **USD 112–200 installed per vehicle**
   with a **3-year total cost of ownership of USD 194–336 per vehicle** — modest for a public-road
   maintenance pilot.
3. **External and simulated data are never disguised as local measurements.** Every event carries an
   explicit provenance tag (`external_recorded`, `reference_label`, `prediction`, `synthetic`).

The system is presented as a **technology readiness level (TRL) ~4** prototype: the full
analysis→API→dashboard flow works end-to-end on public data, but it has **not** been validated on
Maputo roads. The report states this limitation plainly and proposes the pilot that would change it.

---

## 2. Problem and context (verified facts only)

Mozambique's classified road network is large, largely unpaved, and exposed to recurring flood damage,
while the population is mobile-connected but not always online. RCIS targets this combination.

- **Classified network:** ~31,000 km, of which **22,349 km (72.5%) unpaved** (Ministry of Transport and
  Logistics, 27 Apr 2026). The unverified "78%" figure is not used.
- **Flood damage:** almost **5,000 km** of roads damaged across nine provinces, interrupting the main
  Maputo–rest-of-country link (UN/OCHA, 19 Jan 2026).
- **Modal split, Greater Maputo (historical 2014 estimates):** walking/cycling 45.9%; informal public
  transport 32.9%; formal public transport 9.2%; private cars 10.2%; motorcycles 0.2% (JICA 2014 via
  MobiliseYourCity 2025). Cited as historical estimates, not current measurements.
- **Motorcycles:** 31,207 registered in Maputo City in 2024 (INE, citing INATRO), up from 27,068 in 2020.
- **Connectivity:** 68.3% of households own a mobile phone (85.9% urban) and 10.8% have internet
  (22.2% urban) — IDS 2022–23. Mobile penetration 85.8% and mobile internet 56.0% (INCM 2025).
- **Fares:** maintained from 7 Nov 2026 under a Government–FEMATRO agreement (6 Nov 2026). We make no
  claim that fares rose.

The network is extensive, mostly unpaved, flood-exposed and used by a mobile-connected population that
is often offline. This motivates a **cheap, intermittent-connectivity** design rather than an
always-online one.

---

## 3. Product scope: what this sprint delivers

**In scope (MVP delivered):**
1. Process labelled accelerometer data from a public dataset (RoadSens-4M).
2. Classify one-second road windows into `normal`, `bump`, `pothole`.
3. Ingest structured events through a FastAPI backend into a persistent database.
4. Display events and per-segment summaries on a Leaflet map with required OpenStreetMap attribution.
5. Demonstrate an offline storage queue and idempotent batch synchronisation.
6. Provide a basic fleet view of vibration events per vehicle (no mechanical diagnosis).
7. Publish the dashboard (Cloudflare Workers) and API (Render + Supabase PostgreSQL). Both are live; see Appendix B.

**Explicitly out of scope (and not claimed):** collecting a new Maputo sensor dataset this sprint;
building/installing physical ESP32/IMU/GPS/GSM hardware; predicting specific mechanical faults;
classifying floods or mud from vibration alone; a live SMS gateway; and any claim of operational
validation in Mozambique or measured reductions in breakdowns or repair times.

---

## 4. System architecture

RCIS is organised as a straight, auditable pipeline. A sensor window (1 s, ~100 Hz linear acceleration
in m/s², plus GPS) is turned into statistical features, classified by a Random Forest, and emitted as a
structured **event**. Events are queued locally when connectivity is unavailable and uploaded in
idempotent batches. The FastAPI service validates each event, rejects duplicate `event_id`s, persists
accepted events in Postgres, aggregates them by road segment, and serves them to a static Leaflet
dashboard that displays each event with its provenance tag and never presents external coordinates as
Maputo observations.

```
sensor window ──► features ──► Random Forest ──► event (JSON)
       │                                              │
       └──────── offline queue (store & forward) ◄────┘
                                 │
                      POST /api/v1/events/batch (idempotent)
                                 │
                     FastAPI ──► Postgres (Supabase) ──► segment aggregation
                                 │
                     GET /api/v1/events (filters) ──► Leaflet + OpenStreetMap dashboard
```

![RCIS system architecture](../../docs/architecture.png)

*Figure 1. RCIS architecture. Solid boxes are built and deployed; dashed boxes are proposed and not yet
built or field-tested.*

**Deployed components (12 Dec 2026):**

| Component | Technology | Where |
|---|---|---|
| Dashboard | HTML/CSS/JavaScript, Leaflet, OpenStreetMap tiles | Cloudflare Workers: https://rcis-frontend.wilsonjarawani469.workers.dev/ |
| API | Python, FastAPI, contract v1.0 (`docs/api_contract.md`) | Render: https://rcis-api.onrender.com/api/v1 (docs at `/api/v1/docs`) |
| Database and login | PostgreSQL and Auth | Supabase |
| Model | Random Forest `rf-baseline-0.1` (scikit-learn 1.8.0) | `ml/models/` in the repository |

Beyond the contract, the API adds login with refresh tokens and password recovery, **role-based access**
(viewer, operator, administrator) checked on every request, road-segment import and aggregation, a fleet
summary, a dashboard summary, CSV reports and an audit log. CORS is restricted to the dashboard's origin.

This section, together with §5–§8 and the API contract, forms the project's **technical design**.

---

## 5. Data and machine-learning methodology

### 5.1 Dataset and provenance

The primary dataset is **RoadSens-4M v3** (DOI 10.6084/m9.figshare.30341143.v3), licensed
**CC BY 4.0**, recorded in **Rajshahi, Bangladesh** — *not Mozambique*. The files used contain **102 driving
sessions** (660,291 sensor rows at 100 Hz, about 1.83 h), recorded on smartphones, with GPS and interval
annotations for `normal`, `bump` and `pothole`. Of these, **13,037 one-second labelled windows** are used for modelling
(normal 6,648; bump 4,088; pothole 2,301). Source files and the full audit are documented in
`data/README.md`; raw data is never committed.

Key audited facts that shape the problem: sampling is a uniform 100 Hz with no gaps; acceleration is
linear acceleration in m/s² with gravity removed; there is **no absolute timestamp** (relative seconds);
and `Pothole`/`Bump` labels persist over **multi-second intervals**, so many one-second windows inside a
label look like ordinary driving. Empty labels are mapped to `normal` following the dataset's own
counting convention.

A secondary dataset (Mendeley, Cork, Ireland, CC BY 4.0) is reserved for a later transferability check
after harmonising axes, units, labels and sampling. It is not used in this sprint.

### 5.2 Preprocessing and features

Each session is cut into one-second windows (0.5 s hop); a window is labelled only if one label covers
more than half of it. For each of four channels (x, y, z and the magnitude), the pipeline extracts 17
statistics (68 features): time-domain statistics (mean, standard deviation, RMS, minimum, maximum,
peak-to-peak), shape statistics (kurtosis, skewness, jerk) and the share of spectral energy in five
frequency bands. Inputs are **accelerometer only**: GPS and speed are kept for display, never used as
features. Splits are **grouped strictly by recording session** — never random rows — to prevent data
leakage between windows of the same drive.

### 5.3 Model and results

The baseline is a **Random Forest** (`rf-baseline-0.1`). Because the source labels are coarse
interval annotations, per-window accuracy is intentionally reported with per-class metrics and a
confusion matrix rather than accuracy alone.

Session-grouped 5-fold cross-validation (feature set `device`):

| Class | F1 (mean ± std) | Recall (mean ± std) |
|---|---:|---:|
| normal | 0.644 ± 0.032 | 0.681 ± 0.087 |
| bump | 0.356 ± 0.020 | 0.328 ± 0.043 |
| pothole | 0.324 ± 0.047 | 0.325 ± 0.095 |
| **Macro-F1** | **0.441 ± 0.010** | |

Hold-out (fold 0, 22 unseen sessions):

| Class | Precision | Recall | F1 | Support |
|---|---:|---:|---:|---:|
| normal | 0.630 | 0.692 | 0.660 | 1,333 |
| bump | 0.365 | 0.311 | 0.336 | 816 |
| pothole | 0.366 | 0.357 | 0.362 | 459 |
| **Macro-F1** | | | **0.453** | |

Weighted-F1 0.506; accuracy 0.514 (shown for completeness only).

Confusion matrix (rows = reference label, columns = model prediction):

| reference \ predicted | normal | bump | pothole |
|---|---:|---:|---:|
| normal | 923 | 306 | 104 |
| bump | 382 | 254 | 180 |
| pothole | 159 | 136 | 164 |

**Interpretation.** These results are **weak but honest**: they are dominated by the dataset's coarse
interval labels and describe **Bangladesh data only**. They do **not** establish performance on Maputo
roads and are reported with their limitations rather than hidden behind a single accuracy figure.

The full method, including the comparison with the dataset authors' 98% figure and why it is not
comparable, is in `docs/ml_data_methodology.md`. All numbers above match `ml/reports/metrics.md` and
`holdout_reeval.json`; the trained model is committed in `ml/models/` and passes `tests/test_ml.py`.

---

## 6. API, provenance and data integrity

The shared contract (`docs/api_contract.md`, v1.0) is the reference for all components.

- **Event object (required):** `event_id`, `data_origin`, `source_dataset`, `session_id`, `timestamp`,
  `latitude`, `longitude`, `reference_label`, `prediction` (with `class`, `score`, optional
  `class_scores`) and `model_version`. Timestamps are ISO 8601 UTC (`Z`); coordinates are WGS84 or
  `null`; acceleration is m/s²; unknown values are `null`.
- **Endpoints:** `POST /api/v1/events/batch` (returns created / duplicate / rejected counts),
  `GET /api/v1/events` (paginated, filterable by `data_origin`, `prediction_class`, `session_id`),
  `GET /api/v1/events/{event_id}` and `GET /api/v1/health`.
- **Provenance is enforced end-to-end:**

| Category | Meaning | Never shown as |
|---|---|---|
| `external_recorded` | Sensors recorded by RoadSens-4M (Bangladesh) | Maputo observations |
| `reference_label` | Human/video ground truth | Model output |
| `prediction` | Model class + score (subject to error) | A confirmed defect |
| `synthetic` | Simulated Maputo coordinates/demo queue | Real measurements |

- **Integrity rules:** batch ingestion is idempotent on `event_id` (a repeated id creates no second
  record); `reference_label` is **never** used as a model feature; invalid records are reported with a
  reason, not silently dropped; a prediction is not presented as a verified road defect.

---

## 7. Offline queue and batch synchronisation

RCIS assumes intermittent connectivity. When the network is unavailable, events are held in a local
queue; on reconnection they are sent as a batch and each `event_id` is de-duplicated server-side, so
retries and overlapping batches do not create duplicates.

**How it works in the prototype.** The browser plays the role of the vehicle unit, so the behaviour
can be demonstrated without hardware:

1. Each event gets a unique `event_id` (UUID) when it is created.
2. Events are queued in the browser's local database (IndexedDB) and survive a page reload or sign-out.
3. While there is no connection (real, or simulated with the "Simulate connectivity loss" switch), events
   wait in the queue, marked `PENDING SYNC`.
4. When the connection returns, the queue uploads in batches of up to 100 events to
   `POST /api/v1/events/batch`. Failed uploads retry automatically after 5 s, doubling up to 5 minutes.
5. The API answers per event: `created`, `duplicate` or `rejected` with a reason. Created and duplicate
   events leave the queue; rejected events stay visible with the reason, for retry or discard.
6. When the API cannot be reached, the dashboard keeps showing the last data it received, with the time
   it was cached.

Operators can also queue events from a JSON file, which is how recorded and simulated sessions are
replayed (`simulator/make_demo_events.py`). `scripts/api_smoke_test.py --write` checks idempotency
end-to-end: the same event sent twice must come back as `duplicate` and must not be stored twice.

![Offline queue during a simulated connectivity loss](img/fig_offline_queue.jpg)

*Figure 2. Simulated connectivity loss: three SIMULATED events wait in the queue (`PENDING SYNC`) and
the status bar shows "SIMULATED connectivity loss · 3 pending". Live dashboard, 12 Dec 2026.*

---

## 8. Prototype demonstration (dashboard)

The dashboard is a static frontend using Leaflet and OpenStreetMap tiles (attribution displayed as a
licence requirement). It shows events on a map, per-segment summaries and a fleet view, and it labels
each item with its provenance (`RECORDED DATA`, `REFERENCE LABEL`, `MODEL PREDICTION`, `SIMULATED`).
External (Bangladesh) coordinates stay in their original geography and are never plotted as Maputo.

**Live:** https://rcis-frontend.wilsonjarawani469.workers.dev/ (login required; shown in the
submission video). Main features:

- **Map:** events with provenance styling (solid: external recording; dashed: simulated), road segments
  coloured by inspection priority, and "Go to data" buttons that jump to each region, so Bangladesh data
  is shown in Bangladesh.
- **Event details:** origin badge, `MODEL PREDICTION` with "model score (uncalibrated, not a probability
  of damage)", `REFERENCE LABEL` shown separately, and "A prediction is not a confirmed road defect."
- **Overview by data origin:** windows, potential anomalies, segments observed and segments that are a
  priority for inspection (≥ 3 predicted anomalies from ≥ 2 sessions, ≥ 30% of the segment's
  observations).
- **Fleet view:** observations and last transmission per pseudonymous vehicle, labelled "Descriptive
  only. No mechanical diagnosis."
- **Filters and exports:** by origin, predicted class, vehicle, session, segment, sync state and time
  (CAT); CSV export of events and segments.
- **Access:** English and Portuguese, phone layout, and three roles (viewer, operator, administrator).

![Event details with provenance labels](img/fig_event_detail.jpg)

*Figure 3. Event details for a SIMULATED event: origin badge, no prediction attached, unavailable fields
shown as "Unavailable" rather than invented.*

![Dashboard on a phone, in Portuguese](img/fig_mobile_pt.jpg)

*Figure 4. The same dashboard on a phone, in Portuguese.*

---

## 9. Feasibility and cost model

The full analysis, BOM and sensitivity are in `docs/feasibility_study.md`. Summary (USD; MZN at
1 USD = 63.91 MZN, 11 Dec 2026):

**Bill of materials (per embedded unit, ex-works components only):**

| Scenario | Components (ex-works) | Landed (×1.49) | Installation | Installed CAPEX/unit |
|---|---:|---:|---:|---:|
| Low (budget channels) | ≈ 60 | 90 | 22 | **≈ 112** (≈ MZN 7,160) |
| Base (mixed) | ≈ 81 | 121 | 22 | **≈ 143** (≈ MZN 9,140) |
| High (authorised distributors) | ≈ 119 | 178 | 22 | **≈ 200** (≈ MZN 12,780) |

The Base unit comprises: ESP32-S3-DevKitC-1U, ICM-20948 IMU, SIM7600E LTE modem, 4G and GNSS antennas,
5 V buck converter, fuse/protection, IP65 enclosure, and wiring/mount. Each line's quantity, unit price,
currency, supplier link and access date are in `docs/feasibility_study.md` §7.1; the unverified
**USD 22–28** figure is not used.

**3-year total cost of ownership:**

| Scenario | TCO/unit (3 yr) | TCO/unit/month | 50-unit pilot CAPEX | 50-unit 3-yr TCO |
|---|---:|---:|---:|---:|
| Low | ≈ 194 | ≈ 5.4 | ≈ 6,400 | ≈ 10,500 |
| Base | ≈ 264 | ≈ 7.3 | ≈ 8,200 | ≈ 14,300 |
| High | ≈ 336 | ≈ 9.3 | ≈ 11,500 | ≈ 18,300 |

Base-case 50-vehicle, 3-year pilot ≈ **MZN 914,000**. Even the pessimistic High case stays around
**USD 10 per vehicle per month**, a defensible affordability envelope; volume and import duty — not the
sensors — dominate the uncertainty.

**Prototype cost in this sprint ≈ USD 0 in hardware**, because it runs on public data and software.

---

## 10. Maintenance and quality assurance

- **Preventive maintenance (quarterly):** clean enclosure/connectors; check and retorque the mount;
  inspect antenna and cable; verify clock drift, firmware version and 100 Hz integrity; confirm GPS fix
  rate.
- **Calibration & QA:** IMU self-test at installation; cross-check against a reference phone; log
  sampling rate and missing-sample fraction; discard windows above a missing-data threshold.
- **Data QA:** enforce `event_id` de-duplication; validate provenance tags; handle `null` coordinates
  without fabricating pins; keep `reference_label` out of the feature vector.
- **Replacement policy:** budget ~8%/year failure; swap the unit and RMA the modem.
- **Security & privacy:** pseudonymous `vehicle_id`; no audio/video capture; coarse public-map
  coordinates; credentials only in environment variables; role-based access checked by the API on every
  request (viewers cannot send data; only administrators manage users and road segments), with an audit
  log of administrative actions.

---

## 11. Standards and interoperability

- **ISO 14813-1:2024** (ITS reference architecture — service domains, service groups and services).
  RCIS maps naturally to traffic/maintenance-management and vehicle-sensing service areas. The exact
  service-group mapping is a best-effort proposal here and must be confirmed against the purchased
  standard before submission.
- **GTFS / GTFS-Realtime (future).** Overlaying RCIS observations on transit routes and stops lets
  authorities prioritise high-ridership corridors; GTFS-Realtime could later combine service
  disruptions with road-condition alerts.
- **OpenStreetMap / Leaflet attribution** is displayed on the dashboard (licence requirement).

*Note:* the ISO 14813-1 service-group mapping above is our proposal based on the standard's public
description; the full text was not purchased during the sprint, so the mapping is not yet verified.

---

## 12. Inclusion, scalability and social impact

- **Inclusion:** works on intermittent connectivity; the dashboard is available in **English and
  Portuguese** and works on a phone; a phone-based variant lowers the barrier versus a dedicated device; it benefits the pedestrians and informal-transport users who dominate the historical
  2014 modal split.
- **Scalability:** the marginal cost per vehicle is low and the backend is stateless and batch-based;
  adding vehicles is a data-ingestion concern, not new infrastructure.
- **Impact:** better inspection prioritisation on a mostly-unpaved, flood-exposed network, with the
  potential to reduce wasted inspection trips. These are **hypotheses to test in a pilot**, not measured
  outcomes.

---

## 13. Innovation and creativity

- **Provenance-first design:** four explicit data categories (`external_recorded`, `reference_label`,
  `prediction`, `synthetic`) make it structurally impossible to pass Bangladesh or simulated data off as
  Maputo measurements — a discipline often missing in low-resource pilots.
- **Honest modelling:** session-grouped validation and reporting of per-class metrics/confusion in place
  of a flattering single accuracy number.
- **Offline-first, idempotent ingestion:** a batch, de-duplicating API designed for intermittent links.
- **Cost transparency:** a fully sourced, dated BOM with a defensible 3-year TCO and scenario brackets.

---

## 14. Affordability and sustainability

The prototype costs ≈ USD 0 in hardware. The proposed unit is **USD 112–200 installed** with a
**USD 194–336** 3-year TCO, ≈ USD 5–9/vehicle/month. Costs are dominated by the cellular modem and
import duty, not by sensors, so two levers matter: **local/budget sourcing** and **duty/lead-time
negotiation**. Sustainability rests on quarterly preventive maintenance, an 8%/year failure allowance,
and a deliberately simple stack that a small local team can operate.

---

## 15. Risks, limitations and maturity

| Risk | Impact | Mitigation |
|---|---|---|
| Domain shift (Bangladesh → Maputo) | Model may not transfer | Local pilot data + re-evaluation; report honestly |
| Coarse interval annotations | Weak per-class F1 | Window-feature design; state limited accuracy |
| GPS gaps / tunnels | Missing coordinates | Store `null`; no fabricated pins |
| Intermittent connectivity | Data loss | Offline queue + idempotent batch sync |
| Theft/vandalism | Unit loss | Concealed mount; 8%/yr allowance |
| Import duty / lead time | Cost/time overrun | Duty sensitivity; local assembly |
| FX volatility | MZN cost drift | Restate rate/date; USD primary |
| Privacy concerns | Trust/legal | Pseudonymous IDs; no raw media; coarse maps |

**Maturity:** roughly **TRL 4**. The sprint proves the complete analytic→API→dashboard flow, idempotent
ingestion, offline batch sync, provenance labelling and a session-validated baseline model. It does
**not** prove Maputo performance, hardware reliability, or measured cost/repair-time reductions.

---

## 16. Roadmap toward a Maputo pilot

1. Secure a vehicle and a small ground-truth protocol (manual annotation of known bumps/potholes).
2. Build 2–3 embedded units from the Base BOM; validate against a reference phone.
3. Collect a balanced local sample; re-evaluate the model by session and report per-class metrics.
4. Run offline-queue and de-duplication tests on real intermittent links.
5. Confirm duty/lead-time quotes; finalise the ISO 14813-1 service-group mapping; add a GTFS overlay.

---

## 17. References

All sources, prices, URLs and access dates are maintained in **`docs/references.md`**, the single source
of truth for factual claims. It also lists the claims we deliberately do **not** use (the "78%" figure,
the USD 22–28 estimate, fare-increase claims, unattributed FAMBA validator failures, and any claim of
operational validation in Mozambique). Model metrics are reproducible from `ml/reports/metrics.md`,
`metrics.json` and `holdout_reeval.json`.

---

## Appendix A — Evaluation-weight → section map

| Criterion (weight) | Where addressed |
|---|---|
| Design & Technical Quality (20%) | §4 architecture, §5 data/ML, §6 API/provenance |
| Technical Feasibility & Practical Implementation (20%) | §9 feasibility, §7 sync, §8 demo |
| Inclusion, Scalability & Social Impact (20%) | §12, §2 context |
| Innovation & Creativity (15%) | §13, §6 provenance-first design |
| Affordability & Sustainability (15%) | §9 costs, §10 maintenance, §14 |
| Prototype Demonstration (10%) | §8 dashboard, §7 offline sync |

## Appendix B — Prototype access and verification

| Item | Link or value |
|---|---|
| Dashboard | https://rcis-frontend.wilsonjarawani469.workers.dev/ (login required; demo access on request) |
| API base URL | https://rcis-api.onrender.com/api/v1 |
| API documentation | https://rcis-api.onrender.com/api/v1/docs |
| Health check | https://rcis-api.onrender.com/api/v1/health |
| Source code | https://github.com/lewis-foia/wfeo-2027-challenge3-Road-Condition-Intelligence-System-RCIS |

The API runs on a free hosting tier that sleeps when idle: the first request can take up to a minute.

**Verify it yourself** (Python 3, no extra packages), from the repository root:

```bash
python scripts/api_smoke_test.py
```

Without a login it checks the health endpoint; with `--email <account>` it also checks data provenance
and that each role can only do what it is allowed to do.
