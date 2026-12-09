# Data Directory

This directory holds the datasets and data artefacts used by the RCIS machine learning pipeline.
Owner: Member 2 (Data and ML).

## Structure

- `raw/`: original downloaded datasets. Source files are never modified. Git-ignored.
- `annotations/`: label mappings (`label_mapping.csv`). Committed.
- `processed/`: reproducible derived artefacts, such as the window cache `roadsens4m_windows.npz`. Git-ignored.
- `sample/`: small, approved samples only. Committed only if the licence permits.

## Primary dataset: RoadSens-4M (version 3)

| Item | Value |
|---|---|
| Name | RoadSens-4M Dataset |
| DOI | [10.6084/m9.figshare.30341143.v3](https://doi.org/10.6084/m9.figshare.30341143.v3) |
| Paper | Scientific Data (2026), [s41597-026-07072-y](https://www.nature.com/articles/s41597-026-07072-y). Open access; the article itself is CC BY-NC-ND 4.0, so do not adapt its figures or text. |
| Authors | Khandakar, A.; Michelson, D. G.; Golam Rabbani, S.; Bintay Shafi, F.; Ahamed, M. F.; Radwanur Rahman, K.; *et al.* |
| Published | First online 2025-10-14; v3 posted 2026-02-24 |
| **Licence** | **[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)**, as shown on the Figshare page (checked 2026-12-09). The Figshare API's `license` field is empty, but the page is authoritative. Reuse, including commercial use and adaptation, is allowed **with attribution**: cite the dataset, link the licence and state the changes made. |
| Geography | Rajshahi, Bangladesh (GPS lat ≈ 24.37–24.53, lon ≈ 88.53–88.84). **Not Mozambique.** |
| Sensors | Smartphone recordings, Sensor Logger app format: accelerometer, gravity, gyroscope, orientation, magnetometer, barometer and GPS. Merged files also carry GIS elevation and weather columns. |

### Files used

Download from Figshare (v3) into `data/raw/roadsens4m_v3/`:

| File | Figshare URL | Size | MD5 |
|---|---|---:|---|
| `Combined CSV with GIS and Weather Data.zip` (saved as `combined_csv.zip`) | https://ndownloader.figshare.com/files/58678312 | 113,710,926 B | `371536cc260e2a590c972ce0b1fe43bd` |
| `Isolated Data.zip` (saved as `isolated_data.zip`) | https://ndownloader.figshare.com/files/58678315 | 141,188,237 B | `4d0d3a60f08e431019e8130ab43f1fdb` |

`GIS.zip` (42 MB) and the raw per-sensor files are not used. The raw files are on Google Drive, as linked from the Figshare description.

### Download and extract

The zips contain `.rar` archives, which need 7-Zip (`7z`).

```bash
cd data/raw && mkdir -p roadsens4m_v3 && cd roadsens4m_v3
curl -L -o combined_csv.zip  https://ndownloader.figshare.com/files/58678312
curl -L -o isolated_data.zip https://ndownloader.figshare.com/files/58678315
md5sum combined_csv.zip isolated_data.zip        # compare with the table above
unzip -q combined_csv.zip -d extracted
unzip -q isolated_data.zip -d extracted_iso
7z x "extracted/Combined CSV with GIS and Weather Data/Road Anomalies/Road Anomalies.rar" -ocsv/anomalies
7z x "extracted/Combined CSV with GIS and Weather Data/Normal Road (No Annotation)/Normal Road (No Annotation).rar" -ocsv/normal
7z x "extracted_iso/Isolated Data/Road Anomalies/87-103-GIS-integrated.rar" -oisolated/87-103
7z x "extracted_iso/Isolated Data/Road Anomalies/Road Anomalies (1-86).rar" -oisolated/1-86
```

The pipeline expects this layout. It can be overridden with the `RCIS_DATA_ROOT` environment variable.

```text
data/raw/roadsens4m_v3/
  csv/anomalies/<n>.csv                 # annotated sessions
  csv/normal/<n> - Normal Road.csv      # sessions 9, 37, 49, 75, 87 (no annotation, no GPS)
  isolated/87-103/99-isolated-anomalies/99_combined_with_annotations_and_gis.csv
```

### Audited schema and facts

Produced by `python ml/notebooks/01_audit.py`, with output in `ml/reports/audit_roadsens4m.json`. That audit covers the 101 files under `csv/`; session 99 was checked separately.

- **Sessions:** 102 usable, numbered 1–103.
  - 97 annotated sessions and 5 normal-only sessions.
  - Session **3 is absent** from both Figshare components.
  - `csv/anomalies/99.csv` is a summary table, not a session. Session 99's data is taken from the Isolated Data component.
- **Rows:** 660,291 at 100 Hz, about 1.83 h of driving. Session 99 contributes 43,425 rows, which matches its summary table. This is a subset of the 1,034,526 records reported for the full dataset.
- **Time:** `seconds_elapsed` is relative time in seconds. Steps are uniform at 0.01 s (100 Hz) in every session, with no gaps and no non-monotonic steps.
  - **There is no absolute timestamp** in these files.
- **Acceleration:**
  - `accelerometer_x/y/z` is linear acceleration in m/s², with gravity removed. Missing values are below 0.06%.
  - `gravity_x/y/z` is the gravity vector (|g| = 9.80665 m/s²).
  - `totalAcceleration_*` = linear + gravity.
  - `accelerometerUncalibrated_*` is also present and **is not mixed** with the calibrated signal.
  - All axes are in the phone's device frame.
- **GPS:** `location_latitude` and `location_longitude` appear in annotated sessions only, interpolated to 100 Hz. There is no speed column; the pipeline derives `speed_kmh` from GPS displacement per window.
- **Labels:**
  - `annotation_text` ∈ {`Pothole`, `Bump`}, or empty. There is no `normal` string.
  - A label persists over an **interval** of rows: median run is about 4.8 s for bumps and about 3.9 s for potholes, with a long tail up to minutes.
  - `annotation_millisecond_press_duration` (median about 80 ms) is the length of the annotator's button press, not the event duration.
  - The dataset's own `anomaly_summary_statistics.csv` counts empty-label rows as **"Clean Road Rows"**. We therefore map an empty label to `normal`.
- **Isolated Data check:** for every session checked, `isolated_all_anomalies.csv` contains exactly the labelled rows of the Combined CSV.
- **Annotated sessions by class:** 41 contain only Bump, 18 only Pothole, and 37 both.

### Label mapping

See `annotations/label_mapping.csv`: `Pothole` → `pothole`, `Bump` → `bump`, empty → `normal`, anything else → `unknown` (excluded).

### Known limitations

- **Annotation granularity.** Labelled intervals are much longer than a single impact. Vibration energy rises only modestly (about 15–20%), peaking roughly 1 s after an interval starts. Many 1-s windows inside a `pothole` interval therefore look like ordinary driving. This caps achievable accuracy. See `docs/ml_data_methodology.md`.
- **Domain shift.** The data comes from one city in Bangladesh, with its own vehicles, phones, mounts and road types. It says nothing about Maputo performance.
- **Not reported in these files.** Phone mounting and vehicle type are not given in the files we read; the paper may describe them.

## Secondary dataset: Mendeley Road Pavement Health Monitoring

[DOI 10.17632/4hmyws7cbc.1](https://data.mendeley.com/datasets/4hmyws7cbc/1), CC BY 4.0, Cork, Ireland. **Not used yet.** It would only be used for a separate transferability check after harmonising axes, units, labels and sampling.

## Data provenance rules

- `external_recorded`: from an external dataset (RoadSens-4M in this case). The original session ID and original Bangladesh coordinates are kept.
- `local_recorded`: only for data genuinely collected in Mozambique. There is none in this sprint.
- `synthetic`: generated for demonstration. Always marked `SIMULATED`, with `source_dataset: null`.

External or synthetic observations must never be presented as real Maputo road observations.

## Git policy

Raw data, processed artefacts and trained models are excluded from Git by default (`.gitignore`). Only documentation, label mappings and approved small samples are committed.

RoadSens-4M is CC BY 4.0, so small derived files (the trained model, sample events) may be committed **with attribution**. Large raw and processed files stay out of Git for size reasons: download them with the steps above instead.
