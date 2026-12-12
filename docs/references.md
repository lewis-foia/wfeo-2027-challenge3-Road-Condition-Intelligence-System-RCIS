# References and Verified Sources

Owner: Member 4 (Feasibility, Costs and Final Report).

This file is the single place where every factual claim used in the feasibility
study, the final report and the demonstration video is tied to a source and a
date. **Only verified facts are listed.** Unverified figures circulating in the
brief are listed at the end and must not be used.

Conventions:
- Dates are given as published/accessed (CAT/UTC as stated by the source).
- Prices are indicative list prices in USD as displayed on the distributor page,
  accessed on the date shown; they exclude shipping, import duty and VAT unless
  stated. See `docs/feasibility_study.md` for the landed-cost model.
- RoadSens-4M is **CC BY 4.0**; attribution is required wherever it is reused.

---

## 1. Mozambique road and transport context

### 1.1 Classified road network
- **Claim:** nearly 31,000 km of classified roads, of which 22,349 km (72.5%) are unpaved.
- **Source:** Ministry of Transport and Logistics (MTL), public statement, **27 April 2026**.
- **Use:** problem framing; do **not** use the unverified 78% figure.

### 1.2 Flood damage
- **Claim:** almost 5,000 km of roads damaged by floods across nine provinces, interrupting the main link between Maputo and the rest of the country.
- **Source:** UN/OCHA report, **19 January 2026**.
- **Use:** urgency and maintenance prioritisation narrative.

### 1.3 Modal split, Greater Maputo
- **Claim (historical estimates, 2014):** walking/cycling 45.9%; informal public transport 32.9%;
  formal public transport 9.2%; private cars 10.2%; motorcycles 0.2%.
- **Source:** JICA Master Plan (2014) estimates reproduced in the MobiliseYourCity fact sheet (2025).
- **Use:** must always be cited as **historical 2014 estimates**, not current measurements.

### 1.4 Motorcycle fleet
- **Claim:** 31,207 motorcycles registered in Maputo City in 2024 (5.5% of the listed vehicle fleet),
  fluctuating from 27,068 in 2020.
- **Source:** INE (2024), citing INATRO.
- **Use:** sizing of a low-cost, motorcycle-friendly deployment option.

### 1.5 Mobile phone and internet access
- **Households (IDS 2022–23, INE):** 68.3% own a mobile phone (85.9% urban); 10.8% have internet (22.2% urban).
- **Individuals aged 15–49 (IDS 2022–23):** smartphone ownership 22% (women) and 27% (men).
- **Mobile subscriptions (INE 2024):** 17,590,798 mobile subscriptions, 98.8% pre-paid.
- **Penetration (INCM 2025):** mobile 85.8%; mobile internet 56.0%.
- **Internet users (INTIC 2025):** about 7 million users (19.8%).
- **Use:** connectivity/inclusion argument. **Do not mix household, subscription and sector
  indicators as if they measured the same thing.**

### 1.6 Transport tariffs
- **Claim:** on **6 November 2026** the Government and FEMATRO agreed to keep current fares from
  **7 November 2026**, with temporary compensation to operators.
- **Use:** context only. **Do not claim that fares rose**, and do not attribute FAMBA validator
  failures to passenger pressure without a verified source.

---

## 2. Datasets

### 2.1 RoadSens-4M (primary)
- **Name:** RoadSens-4M Dataset, version 3.
- **DOI:** https://doi.org/10.6084/m9.figshare.30341143.v3
- **Paper:** Scientific Data (2026), https://www.nature.com/articles/s41597-026-07072-y
  (article text/figures are CC BY-NC-ND 4.0 — do not adapt them).
- **Licence:** **CC BY 4.0** (Figshare page, checked 2026-12-09). Reuse and adaptation allowed with attribution.
- **Geography:** Rajshahi, Bangladesh — **not Mozambique**.
- **Content:** 103 driving sessions (102 usable), >1 million records at 100 Hz, GPS and interval
  annotations for `normal` / `bump` / `pothole`.
- **Use:** training data for the baseline model. External recordings keep their original geography
  and session IDs; they are never presented as Maputo observations.

### 2.2 Mendeley Road Pavement Health Monitoring (secondary)
- **DOI:** https://data.mendeley.com/datasets/4hmyws7cbc/1
- **Licence:** CC BY 4.0 (Cork, Ireland).
- **Status:** not used in this sprint; reserved for a future transferability check after harmonising
  axes, units, labels and sampling rate.

---

## 3. Model results used in reports

- Local metrics: `ml/reports/metrics.json`, `ml/reports/metrics.md`, `ml/reports/holdout_reeval.json`.
- Baseline `rf-baseline-0.1` (Random Forest), session-grouped split. Hold-out macro-F1 **≈ 0.45**
  (normal 0.66, bump 0.34, pothole 0.36). These results describe **Bangladesh** data only and do
  **not** validate performance on Maputo roads. Report them with the confusion matrix, not accuracy alone.

---

## 4. Costing sources (BOM, OPEX, exchange rate)

### 4.1 Exchange rate
- **Source:** Banco de Moçambique, daily reference rates, https://bancomoc.mz/pt/areas-de-actuacao/mercados/mercado-cambial/
- **Rate used:** **1 USD = 63.91 MZN** (reference mean, **11 December 2026**; buy 63.27 / sell 64.54).
- **Note:** MZN figures are indicative; the metical is volatile. Restate the rate and date in every table.

### 4.2 Component reference prices (accessed 2026-12-12)

| Component (role) | Source (URL) | Price shown |
|---|---|---|
| MCU/dev board — ESP32-S3-DevKitC-1 | DigiKey: https://www.digikey.com/en/products/detail/espressif-systems/ESP32-S3-DEVKITC-1-N32R16V/26658348 | USD 16.36 (qty 1) |
| MCU/dev board — ESP32-S3-DevKitC-1U | Mouser: https://www.mouser.com/en/ProductDetail/Espressif-Systems/ESP32-S3-DevKitC-1U-N16R8 | USD 13.24 (qty 1) |
| IMU — ICM-20948 (9-axis) | Mouser: https://www.mouser.com/c/semiconductors/sensor-ics/imus-inertial-measurement-units/?sensor+type=9-axis | USD 7.50 (qty 1); 6.23 (10+); 5.52 (50+) |
| IMU — ICM-20948 (alt. listing) | DigiKey: https://www.digikey.com/en/products/detail/tdk-invensense/ICM-20948/6623535 | USD 6.78 (obsolete/NRND) |
| Cellular modem — SIM7600E | DigiKey: https://www.digikey.com/en/products/detail/simcom-wireless-hk-limited/SIM7600E/15841470 | USD 75.31 (1); 66.14 (10+); 58.62 (100+) |
| Cellular modem — SIM7600E-H (budget channel) | Chipmall: https://www.chipmall.com/products/detail/rf-modules_simcom-wireless-solutions-sim7600e-h_c15212953 | USD 26.28 (1) |
| Cellular modem — SIM7600E (budget channel) | eBuy7: https://www.ebuy7.com/sim7600e-sim7600e-h-sim7600e-h1c-4g-module-brand-new-original-smd-package.html | USD 41.34 (1) |
| 4G/LTE antenna (SMA) | Data Alliance: https://www.data-alliance.net/antenna-4g-lte-omni-directional-3dbi-outdoor-weatherproof-sma/ | USD 2.75 |
| 4G/LTE antenna (SMA, budget) | Elecbee: https://www.elecbee.com/en/product-detail/gsm-3g-4g-lte-antenna-900-1800-2100-2400-mhz-slim-patch-antenna-5dbi_2354 | USD 1.50 |
| Buck converter 5 V (MINI560-class) | Zpaxo: https://zpaxo.com/products/dc-dc-buck-step-down-power-supply-module-3a-5a-mini360-mini560-voltage-regulator | USD 2.18 |
| Buck converter 5 V (3-pack) | Amazon: https://www.amazon.com/Rakstore-Mini560-Step-Down-Stabilized-Voltage/dp/B09C1MTDNF | USD 4.99 (3 pcs ≈ 1.66 each) |
| IP65 ABS enclosure 100×68×50 mm | Amazon: https://www.amazon.com/dp/B08396DLCK | USD 6.99 (1) |
| IP65 ABS enclosure (2-pack) | Amazon: https://www.amazon.com/Electronic-Plastic-Waterproof-Junction-Enclosure/dp/B07M5SZNR9 | USD 9.49 (2 pcs ≈ 4.75 each) |

### 4.3 Mobile data (OPEX)
- **Vodacom monthly packages:** ≈ **30.77–30.86 MZN per GB** for larger monthly bundles
  (e.g. 500 MT = 16.2 GB; 100 MT = 2 GB). Source: Infromoz comparison, **10 July 2026**,
  https://infromoz.com/tecnologia/internet-mais-barata-em-mocambique-comparacao-dos-pacotes-vodacom-movitel-e-tmcel-por-preco-de-1-gb/
- **Movitel promotion:** 50 MT = 5 GB / 30 days (≈ 10 MZN/GB, subject to availability).
- **Tmcel GIGA:** 30 MT = 1 GB / 7 days; 80 MT = 3 GB / 15 days; 150 MT = 6 GB / 30 days.
  Source: https://www.tmcel.mz/recargas-giga/

---

## 5. Excluded / unverified claims (do not use)

- **"78% of roads unpaved"** — unverified. Use **72.5%** (22,349 km), MTL, 27 Apr 2026.
- **"USD 22–28 per unit"** hardware estimate — unverified. Use the sourced BOM in `docs/feasibility_study.md`.
- **"Transport fares increased"** — false for the period covered; fares were maintained from 7 Nov 2026
  under the Government–FEMATRO agreement. Do not assert fare increases.
- **FAMBA validator failures attributed to passenger pressure** — no verified source; do not use.
- **Operational validation in Mozambique / measured reductions in breakdowns or repair times** — not
  demonstrated in this sprint; do not claim.

---

## 6. Standards and specifications (to be cited in the final report)

- **ISO 14813-1:2024** — *Intelligent transport systems — Reference model architecture(s) for the ITS
  sector — Part 1: ITS service domains, service groups and services.* Used to position RCIS within the
  ITS service-domain framework (traffic/maintenance management and vehicle-related services). Exact
  service-group mapping to be confirmed against the purchased standard before submission.
- **GTFS / GTFS-Realtime** — General Transit Feed Specification, for future correlation of road-condition
  data with public-transport routes and stop locations.
- **OpenStreetMap / Leaflet attribution** — map tiles and library attribution displayed in the dashboard.

---

*Prices and rates must be re-verified on the day of final submission; state any change in this file.*
