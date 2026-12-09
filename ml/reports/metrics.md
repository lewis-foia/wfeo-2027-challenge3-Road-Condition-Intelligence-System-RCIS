# RCIS model metrics: rf-baseline-0.1

Dataset: RoadSens-4M v3 (Rajshahi, Bangladesh), 102 sessions, 13037 labelled 1-s windows (bump: 4088, normal: 6648, pothole: 2301). Splits are by recording session. These results do **not** validate performance on Maputo roads.

### Cross-validation, feature set `device`

Session-grouped 5-fold CV, mean ± std across folds.

| Class | F1 | Recall |
|---|---:|---:|
| normal | 0.644 ± 0.032 | 0.681 ± 0.087 |
| bump | 0.356 ± 0.020 | 0.328 ± 0.043 |
| pothole | 0.324 ± 0.047 | 0.325 ± 0.095 |

**Macro-F1:** 0.441 ± 0.010

### Cross-validation, feature set `oriented`

Session-grouped 5-fold CV, mean ± std across folds.

| Class | F1 | Recall |
|---|---:|---:|
| normal | 0.630 ± 0.036 | 0.655 ± 0.092 |
| bump | 0.353 ± 0.033 | 0.331 ± 0.053 |
| pothole | 0.329 ± 0.044 | 0.341 ± 0.101 |

**Macro-F1:** 0.437 ± 0.011

### Hold-out (fold 0, 22 unseen sessions), feature set `device`

| Class | Precision | Recall | F1 | Support (windows) |
|---|---:|---:|---:|---:|
| normal | 0.630 | 0.692 | 0.660 | 1333 |
| bump | 0.365 | 0.311 | 0.336 | 816 |
| pothole | 0.366 | 0.357 | 0.362 | 459 |

**Macro-F1:** 0.453 · weighted-F1: 0.506 · accuracy: 0.514 (accuracy shown for completeness only)

Confusion matrix (rows = reference label, columns = model prediction, counts):

| reference \ predicted | normal | bump | pothole |
|---|---:|---:|---:|
| normal | 923 | 306 | 104 |
| bump | 382 | 254 | 180 |
| pothole | 159 | 136 | 164 |
