# RCIS: data and machine-learning methodology

Owner: Member 2 (Data & ML) · Model: `rf-baseline-0.1` · Reproducible from `ml/src/` (see the end of this file).

## 1. Dataset

| Item | Value |
|---|---|
| Source | RoadSens-4M v3, Khandakar *et al.*, Figshare, [doi:10.6084/m9.figshare.30341143.v3](https://doi.org/10.6084/m9.figshare.30341143.v3) |
| Licence | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) (Figshare page, checked 9 Dec 2026). Adapted: windowed, labelled per window, features derived. |
| Geography | Rajshahi, Bangladesh. **Not Mozambique.** |
| Used | 102 sessions, 660,291 sensor rows at 100 Hz (about 1.83 h of driving) |
| Classes | `normal`, `bump`, `pothole` (mapping in `data/annotations/label_mapping.csv`) |

Audited facts that shape the method (`ml/reports/audit_roadsens4m.json`):

- Sampling is a uniform 100 Hz. Acceleration is linear acceleration in m/s², gravity removed.
- Gravity lies mostly on the phone's **y axis** in all 102 sessions, so the phone was mounted upright. `accel_z` is not vertical.
- There is **no absolute time**, only seconds since each recording started.
- 5 normal-only sessions (9, 37, 49, 75, 87) have no GPS coordinates.
- `Bump` and `Pothole` labels cover stretches of about 4–5 s, not the moment of impact. Median vibration energy inside labelled stretches is only about 7% (pothole) to 11% (bump) higher than on unlabelled road.

The paper's figures for the full release (103 sessions, 1,034,526 records) are not used, because session 3 and part of those records are not in the files we use. The secondary Mendeley dataset (Cork, Ireland) has **not** been used.

## 2. Preprocessing

`ml/src/preprocessing.py`:

1. Each session is cut into **1-second windows** (100 samples) with a 0.5-second hop.
2. A window gets a label only if one label covers **more than 50%** of its samples. Otherwise it is dropped.
3. Windows with more than 10% missing samples are dropped. Shorter gaps are filled by linear interpolation.
4. Each window keeps its midpoint GPS position and a speed estimate. These are used for display only, **never as model inputs**.

Result: **13,037 labelled windows** (normal 6,648 · bump 4,088 · pothole 2,301).

## 3. Features

`ml/src/features.py`: for each of 4 channels (`x`, `y`, `z`, and the magnitude `|a|`), 17 statistics, giving **68 features**:

- time domain: mean, standard deviation, RMS, minimum, maximum, peak-to-peak;
- shape: maximum |value|, kurtosis, skewness, jerk standard deviation, maximum |jerk|;
- frequency: share of spectral energy in the 0–3, 3–8, 8–15, 15–25 and 25–50 Hz bands, and log total energy.

An orientation-invariant set (vertical and horizontal components using gravity) was also tested, and scored macro-F1 0.437 vs 0.441. The simpler `device` set was kept.

The inputs are **accelerometer only**. No GPS, orientation, magnetometer or barometer, and `reference_label` never enters the feature vector (checked by `tests/test_ml.py`).

## 4. Model and validation

- **Model:** Random Forest, 150 trees, maximum depth 12, at least 3 samples per leaf, balanced class weights, seed 42.
- **Split:** always **by whole recording session**, never by row, so the model is scored only on drives it has never seen.
  - Session-grouped 5-fold cross-validation.
  - Hold-out: fold 0 (**22 unseen sessions**, 2,608 windows). The model was trained on the other 80 sessions (10,429 windows).
- **Score:** the fraction of trees voting for the class. It is a model output, **not** a calibrated probability that a real defect exists.

## 5. Results

| | Value |
|---|---|
| Macro-F1, 5-fold CV | **0.44 ± 0.01** |
| Macro-F1, 22 held-out sessions | **0.45** (F1: normal 0.66 · bump 0.34 · pothole 0.36) |
| Pothole precision (hold-out) | 0.37, vs a 0.18 base rate |
| Accuracy (hold-out) | 0.51 (for completeness only) |

Full tables and the confusion matrix are in `ml/reports/metrics.md`, `metrics.json` and `holdout_reeval.json`.

**Plain reading:** the model does better than chance, and when it flags a pothole it is right about twice as often as chance. It often confuses bumps, potholes and normal road, so it is a proof of concept, not a finished detector.

## 6. Comparison with the dataset authors' baseline

The RoadSens-4M authors report 98.23% accuracy and 95.66% macro-F1 for a three-class Random Forest. Their setup differs from ours:

- they used 8 session files (34,099 rows);
- they split individual 100 Hz rows randomly 80/20;
- their 37 inputs included GPS coordinates and device orientation, which were also the most important features.

Adjacent rows are near-duplicates, and location identifies where along a route an anomaly lies. That protocol therefore measures in-session recall rather than generalisation to new drives.

RCIS evaluates on complete held-out sessions, uses accelerometer-derived features only, and classifies 1-second windows. Under this stricter protocol the baseline reaches macro-F1 0.44 ± 0.01 (cross-validation) and 0.45 (hold-out). The gap also reflects the coarse 4–5 s labels.

**Neither result establishes performance on Mozambican roads.** Do not quote the 98% figure as achievable.

## 7. Limitations and what a Maputo pilot must fix

- **Coarse labels.** Many "pothole" windows contain no impact. A pilot should record precise event times, for example a dash-cam plus an annotation button.
- **Domain shift.** Different roads, vehicles and mounts. Retrain and re-evaluate on local, session-split data.
- **Edge hardware.** The model needs ≥ 100 Hz linear acceleration, so firmware must remove gravity (high-pass filter or sensor fusion). Mount orientation matters, so maintenance must check it.

## 8. Reproduce

From the repo root, with the data downloaded as described in `data/README.md`:

```bash
python -m ml.src.train      # writes ml/models/road_condition_model.joblib + .json and ml/reports/metrics.md
python -m ml.src.evaluate   # re-scores the saved model on its 22 held-out sessions
pytest tests/test_ml.py
```

The model was saved with scikit-learn 1.8.0 and Python 3.13. Load it with the same scikit-learn version.
