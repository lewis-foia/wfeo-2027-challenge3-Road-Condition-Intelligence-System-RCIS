# RCIS Feasibility Study

**Road Condition Intelligence System (RCIS)** · WFEO Hackathon 2027 · Challenge 3
Owner: Member 4 (Feasibility, Costs and Final Report) · Status: living document
All figures are traceable to `docs/references.md`. Prices are indicative and must be re-verified on the day of submission.

---

## 1. Executive summary

RCIS is a low-cost, offline-first prototype that turns vehicle vibration and GPS telemetry into
road-surface observations, classifies sensor windows (`normal` / `bump` / `pothole`) and presents them
on a map so that road authorities can prioritise inspections.

This study separates two things that must never be confused:

1. **The prototype delivered in this sprint** — software only, trained on a public dataset
   (RoadSens-4M, Bangladesh); hardware cost **≈ USD 0**.
2. **The proposed embedded unit** for a future Maputo pilot — a small in-vehicle sensor node whose
   component and installed costs are estimated below from public, dated prices.

The hardware unit is estimated at **USD 112–200 installed per vehicle** (≈ MZN 7,200–12,800) and a
**3-year total cost of ownership of USD 194–336 per vehicle** (≈ MZN 12,400–21,500), depending on
sourcing channel. Where a pilot may look expensive, the honest framing is that this is a **prototype,
not a validated product**.

---

## 2. Problem context (verified facts only)

- **Classified network:** ~31,000 km, of which **22,349 km (72.5%) unpaved** (MTL, 27 Apr 2026).
- **Flood damage:** almost **5,000 km** of roads damaged across nine provinces, severing the main
  Maputo link (OCHA, 19 Jan 2026).
- **Modal split, Greater Maputo (historical 2014 estimates):** 45.9% walking/cycling, 32.9% informal
  public transport, 9.2% formal public transport, 10.2% private cars, 0.2% motorcycles
  (JICA 2014 via MobiliseYourCity 2025).
- **Motorcycles:** 31,207 registered in Maputo City in 2024 (INE/INATRO).
- **Connectivity:** 68.3% of households own a mobile phone (85.9% urban); 10.8% have internet
  (22.2% urban) — IDS 2022–23. Mobile penetration 85.8%, mobile internet 56.0% (INCM 2025).
- **Fares:** maintained from 7 Nov 2026 under a Government–FEMATRO agreement (6 Nov 2026).

The network is large, largely unpaved, exposed to flood damage and used by a population that is
mobile-connected but not always online. This motivates a **cheap, intermittent-connectivity** design.

---

## 3. Scope: prototype vs proposed embedded unit

| | Current prototype (this sprint) | Proposed embedded unit (future) |
|---|---|---|
| Hardware | None (uses public data; a phone can act as a sensor) | MCU + IMU + GNSS + cellular modem/SIM + antenna + power regulation + enclosure + wiring/mount |
| Data | RoadSens-4M (Bangladesh), CC BY 4.0 | To be collected in Maputo with ground truth |
| ML | Random Forest baseline, session-grouped validation | Retrained/fine-tuned on local data after domain alignment |
| Connectivity | Offline queue + batch sync demonstrated | Same model, on-device buffering + batched upload |
| Cost | ≈ USD 0 in hardware | See §§6–7 |
| Validation | Public-data validation only | Field pilot required before any operational claim |

**Out of scope (unchanged):** collecting a Maputo dataset this sprint; installing physical hardware;
diagnosing mechanical faults; classifying floods/mud from vibration; live SMS gateway; claims of
operational validation or measured breakdown reductions.

---

## 4. Technical feasibility

- **Sensing.** A 1-second window at 100 Hz of linear acceleration (m/s², gravity removed) plus the
  gravity vector is sufficient for statistical features; these match the audited RoadSens-4M schema.
- **Model.** The ML pipeline runs end-to-end and is validated **by recording session** (never by random
  rows), avoiding leakage. Hold-out macro-F1 is **≈ 0.45** — weak but honest, and dominated by the
  coarse interval annotations in the source data (labelled intervals are seconds long, not single impacts).
- **Backend.** FastAPI ingestion is idempotent by `event_id`, so retries and duplicate batch syncs do
  not create duplicates. Events carry explicit provenance (`data_origin`).
- **Connectivity.** The design assumes intermittent connectivity: events queue locally and upload in
  batches when a link is available; the API reports created/duplicate/rejected counts per batch.
- **Privacy.** No raw audio/video; `vehicle_id` is pseudonymous; public maps can coarsen coordinates.

**Conclusion:** the software stack is feasible to run at near-zero marginal cost; the main technical
risk is **generalisation to Maputo**, not the plumbing.

---

## 5. Data provenance and domain transfer

The four provenance categories are enforced end-to-end (API contract §7):

| Category | Meaning | Never presented as |
|---|---|---|
| `external_recorded` | Sensors recorded by RoadSens-4M (Bangladesh) | Maputo observations |
| `reference_label` | Human/video ground truth | Model output |
| `prediction` | Model class + score | A confirmed defect |
| `synthetic` | Simulated Maputo coordinates/demo | Real measurements |

**Domain shift is the central caveat.** RoadSens-4M comes from one city, with specific vehicles, phones
and mounts. Its metrics say nothing about Maputo performance. A Maputo pilot must collect local ground
truth and re-evaluate before operational use; until then, RCIS outputs are **inspection-prioritisation
signals**, not verified road defects.

---

## 6. Cost model — method and assumptions

**Currency.** USD is primary (international audience); MZN is shown as an indicative equivalent.

**Exchange rate.** 1 USD = **63.91 MZN** (Banco de Moçambique reference mean, **11 Dec 2026**;
buy 63.27 / sell 64.54). MZN figures move with the metical and must be restated with the rate and date.

**Cost layers.** Each figure is built bottom-up so readers can see what is included:

1. **Components (ex-works)** — public distributor list prices, dated.
2. **Landed cost** — freight + insurance + import duty + clearance + VAT. Modelled as a multiplier
   on component value:
   - freight + insurance ≈ 14% → CIF = 1.14 × C
   - import duty 10% of CIF (assumption; HS code dependent)
   - clearance/handling ≈ 3% of CIF
   - VAT **16%** on (CIF + duty + clearance)
   - **landed ≈ 1.49 × components**
3. **Assembly & installation (local)** — assembly/test, bracket/cabling, configuration and QA:
   **≈ USD 22 per unit** (≈ MZN 1,400, based on local technician time).
4. **Contingency** — 15% on CAPEX, 10% on OPEX (project level).

**Scenarios.** *Low* = budget channels (LCSC/AliExpress/Chinese distributors); *Base* = mixed sourcing;
*High* = authorised distributors (DigiKey/Mouser) at single-unit prices. These bracket the realistic
procurement space rather than pretend to a single precise number. The widely circulated unverified
**USD 22–28** estimate is not used.

† = local allowance for small items without a single dated catalogue listing (fuse/protection, GNSS
antenna, wiring/mounting); flagged so it can be replaced with a quote.

---

## 7. Bill of Materials (per embedded unit)

### 7.1 Sourced BOM (traceable, Base selection)

Each line states quantity, unit price, currency, supplier link and access date. Links correspond to
the **Base** selection; the Low/High columns in §7.2 map to the alternative suppliers listed in
`docs/references.md` §4.2. Installed cost (landed + assembly) is in §8.

| # | Item (role) | Qty | Unit price | Currency | Supplier (link) | Accessed |
|---|---|---:|---:|---|---|---|
| 1 | MCU/dev board — ESP32-S3-DevKitC-1U | 1 | 13.24 | USD | Mouser — https://www.mouser.com/en/ProductDetail/Espressif-Systems/ESP32-S3-DevKitC-1U-N16R8 | 2026-12-12 |
| 2 | IMU — ICM-20948 (9-axis) | 1 | 6.23 | USD | Mouser (10+ price) — https://www.mouser.com/c/semiconductors/sensor-ics/imus-inertial-measurement-units/?sensor+type=9-axis | 2026-12-12 |
| 3 | Cellular modem — SIM7600E (LTE) | 1 | 41.34 | USD | eBuy7 (budget channel) — https://www.ebuy7.com/sim7600e-sim7600e-h-sim7600e-h1c-4g-module-brand-new-original-smd-package.html | 2026-12-12 |
| 4 | 4G/LTE antenna (SMA) | 1 | 2.75 | USD | Data Alliance — https://www.data-alliance.net/antenna-4g-lte-omni-directional-3dbi-outdoor-weatherproof-sma/ | 2026-12-12 |
| 5 | GNSS antenna † | 1 | 2.75 | USD | Local allowance — quote pending | 2026-12-12 |
| 6 | DC-DC buck converter 5 V (MINI560-class) | 1 | 2.18 | USD | Zpaxo — https://zpaxo.com/products/dc-dc-buck-step-down-power-supply-module-3a-5a-mini360-mini560-voltage-regulator | 2026-12-12 |
| 7 | Fuse + reverse-polarity protection † | 1 | 1.50 | USD | Local allowance — quote pending | 2026-12-12 |
| 8 | IP65 ABS enclosure (100×68×50 mm) | 1 | 6.99 | USD | Amazon — https://www.amazon.com/dp/B08396DLCK | 2026-12-12 |
| 9 | Wiring, connectors, mounting † | 1 | 4.00 | USD | Local allowance — quote pending | 2026-12-12 |
| | **Components subtotal (ex-works, Base)** | | **≈ 81** | USD | | |

† = local allowance (defined in §6); replace with a quote. Installed cost per unit (landed components
+ assembly) is derived in §8.

### 7.2 Scenario brackets (USD)

| # | Component (role) | Low | Base | High |
|---|---|---:|---:|---:|
| 1 | MCU/dev board — ESP32-S3-DevKitC-1 | 13.24 | 13.24 | 16.36 |
| 2 | IMU — ICM-20948 (9-axis) | 5.52 | 6.23 | 7.50 |
| 3 | Cellular modem — SIM7600E (LTE; E-H variant integrates GNSS) | 26.28 | 41.34 | 75.31 |
| 4 | 4G/LTE antenna (SMA) | 1.50 | 2.75 | 2.75 |
| 5 | GNSS antenna † | 1.50 | 2.75 | 2.75 |
| 6 | DC-DC buck converter 5 V (MINI560-class) | 1.66 | 2.18 | 2.18 |
| 7 | Fuse + reverse-polarity protection † | 1.50 | 1.50 | 1.50 |
| 8 | IP65 ABS enclosure (100×68×50 mm) | 4.75 | 6.99 | 6.99 |
| 9 | Wiring, connectors, mounting † | 4.00 | 4.00 | 4.00 |
| | **Components subtotal (ex-works)** | **≈ 60** | **≈ 81** | **≈ 119** |

Component-level alternatives (for future cost reduction): replace the SIM7600E with a lower-cost
4G Cat-1 module once network compatibility is confirmed; replace the ICM-20948 (now NRND/obsolete)
with a current part (e.g. ICM-42688) after a short qualification test.

---

## 8. Installed CAPEX and 3-year TCO

**Installed CAPEX per unit** = landed components + installation (before project contingency):

| Scenario | Components (USD) | Landed (×1.49) | Installation | Installed CAPEX/unit |
|---|---:|---:|---:|---:|
| Low | 60 | 90 | 22 | **≈ 112** (≈ MZN 7,160) |
| Base | 81 | 121 | 22 | **≈ 143** (≈ MZN 9,140) |
| High | 119 | 178 | 22 | **≈ 200** (≈ MZN 12,780) |

**OPEX per unit (3 years)** — assumptions: telemetry ≈ ≤200 MB/vehicle/month; data at Vodacom
≈30.8 MZN/GB (Base/High) or Movitel promo ≈10 MZN/GB (Low); maintenance 8% of CAPEX/year; SIM
one-off; shared platform/hosting USD 25/month ÷ 50 units. The OPEX/unit column below **includes the
10% OPEX contingency**.

| Scenario | Data (3 yr) | Maintenance (3 yr) | SIM + hosting | OPEX/unit (3 yr) |
|---|---:|---:|---:|---:|
| Low | 28 | 27 | 20 | **≈ 82** |
| Base | 56 | 34 | 20 | **≈ 121** |
| High | 56 | 48 | 20 | **≈ 136** |

**3-year TCO:**

| Scenario | TCO/unit (3 yr) | TCO/unit/month | 50-unit pilot CAPEX* | 50-unit 3-yr TCO* |
|---|---:|---:|---:|---:|
| Low | **≈ 194** | ≈ 5.4 | ≈ 6,400 | **≈ 10,500** |
| Base | **≈ 264** | ≈ 7.3 | ≈ 8,200 | **≈ 14,300** |
| High | **≈ 336** | ≈ 9.3 | ≈ 11,500 | **≈ 18,300** |

\*50-unit figures = 50 × (installed CAPEX + 15% contingency) for CAPEX, plus 50 × OPEX/unit (which
already includes the 10% OPEX contingency). Base case ≈ **MZN 914,000** for a 50-vehicle, 3-year pilot.

For comparison, the **prototype itself costs ≈ USD 0 in hardware** — it runs on public data and
software. This is the strongest affordability statement available in this sprint.

---

## 9. Sensitivity analysis (Base scenario)

| Parameter | Range | Effect |
|---|---|---|
| Import duty | 0% / 10% / 20% | landed multiplier ≈ 1.36 / 1.49 / 1.63 (≈ ±9% on installed cost) |
| Exchange rate | ±10% | MZN figures move ±10% |
| Order volume | 10 / 50 / 100 units | price breaks cut ex-works ~5–10% at 100; fixed freight/setup raises per-unit at 10 |
| Maintenance rate | 4% / 8% / 12% of CAPEX per year | TCO/unit moves ≈ ±USD 20–40 over 3 years |

**Interpretation.** Even the pessimistic High case stays around **USD 10/vehicle/month over 3 years**,
which is a defensible affordability envelope for a public-road maintenance pilot. Volume and duty — not
the sensors — dominate the uncertainty.

---

## 10. Maintenance and quality assurance

**Preventive maintenance (quarterly):** clean enclosure and connectors; check/retorque mount; inspect
antenna and cable; verify clock drift and firmware version; confirm GPS fix rate and 100 Hz integrity.

**Calibration & QA:** IMU self-test at installation; cross-check against a reference phone during the
pilot; log sampling rate and missing-sample fraction; discard windows above a missing-data threshold.

**Data QA:** enforce `event_id` deduplication; validate provenance tags; reject events without both
coordinates or with both; keep `reference_label` out of the model feature vector.

**Replacement policy:** budget 8%/year failures; swap the unit, then RMA the modem to the supplier.

**Security & privacy:** pseudonymous `vehicle_id`; no audio/video capture; coarse public-map
coordinates; credentials stored only in environment variables.

---

## 11. Standards and integration

- **ISO 14813-1:2024** (ITS reference architecture: service domains, service groups and services).
  RCIS maps naturally to traffic/maintenance-management and vehicle-sensing service areas. The exact
  service-group mapping must be confirmed against the purchased standard before the final report.
- **GTFS / GTFS-Realtime (future).** Overlaying RCIS observations on transit routes and stops lets
  authorities prioritise segments on high-ridership corridors. GTFS-Realtime could later combine
  service disruptions with road-condition alerts.
- **OpenStreetMap / Leaflet** attribution is displayed on the dashboard (licence requirement).

---

## 12. Inclusion, scalability and social impact

- **Inclusion:** works on intermittent connectivity; a phone-based variant lowers the barrier versus a
  dedicated device; benefits pedestrians and informal transport users who dominate the 2014 modal split.
- **Scalability:** the marginal cost per vehicle is low and the backend is stateless/batch-based; adding
  vehicles is data ingestion, not new infrastructure.
- **Impact:** better inspection prioritisation on a mostly-unpaved, flood-exposed network; potential to
  reduce wasted inspection trips. These are **hypotheses to test in a pilot**, not measured outcomes.

---

## 13. Risks and mitigations

| Risk | Impact | Mitigation |
|---|---|---|
| Domain shift (Bangladesh → Maputo) | Model may not transfer | Local pilot data + re-evaluation; report honestly |
| Coarse annotations | Weak macro-F1 | Window-feature design; accept limited accuracy |
| GPS gaps / tunnels | Missing coordinates | Store `null`; do not fabricate pins |
| Intermittent connectivity | Data loss | Offline queue + idempotent batch sync |
| Theft/vandalism | Unit loss | Concealed mounting; 8%/yr allowance |
| Import duty/lead time | Cost/time overrun | Duty sensitivity; local-assembly options |
| FX volatility | MZN cost drift | Restate rate/date; USD primary |
| Privacy concerns | Trust/legal | Pseudonymous IDs; no raw media; coarse maps |

---

## 14. Degree of maturity (justification)

- **Technology readiness:** roughly **TRL 4** — validated in a laboratory/analysis environment with a
  public dataset, not in an operational field setting.
- **What this sprint proves:** the complete analytic→API→dashboard flow, idempotent ingestion, offline
  batch sync, provenance labelling, and a session-validated baseline model.
- **What it does not prove:** performance on Maputo roads, hardware reliability, or reductions in cost
  or repair time. These require the proposed pilot.
- **Why this is defensible:** every cost is sourced and dated, every accuracy claim is stated with its
  limitations, and external/synthetic data are never passed off as local measurements.

---

## 15. Next steps toward a Maputo pilot

1. Secure a vehicle and a small ground-truth protocol (manual annotation of known bumps/potholes).
2. Build 2–3 embedded units from the Base BOM; validate against a reference phone.
3. Collect a balanced local sample; re-evaluate the model by session and report per-class metrics.
4. Run the offline-queue and deduplication tests on real intermittent links.
5. Confirm duty/lead-time quotes and update the cost tables; obtain the ISO standard and finalise the
   service-group mapping; add a GTFS overlay.

---

*See `docs/references.md` for every source, price, URL and access date used above.*
