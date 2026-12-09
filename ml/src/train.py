"""Train the Random Forest baseline with a session-grouped split.

    python -m ml.src.train                     # auto-select feature set by CV macro-F1
    python -m ml.src.train --channel-set device

Steps:
1. Load (or build) 1-s windows from RoadSens-4M v3.
2. Session-grouped, label-stratified 5-fold CV for each candidate feature set
   (no session ever appears in both train and test of a fold).
3. Fold 0 is the fixed hold-out: the shipped model is trained on its training
   sessions only, so the held-out sessions stay unseen for metrics and demo export.
4. Save ml/models/road_condition_model.joblib (compressed) + road_condition_model.json
   (metadata, incl. model_version) + metric reports in ml/reports/.
"""

from __future__ import annotations

import argparse
import json
import platform
from datetime import datetime, timezone
from pathlib import Path

import joblib
import numpy as np
import sklearn
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import StratifiedGroupKFold

from ml.src import evaluate, features, preprocessing

REPO_ROOT = Path(__file__).resolve().parents[2]
MODELS_DIR = REPO_ROOT / "ml" / "models"
# Fixed artefact name so MODEL_PATH in .env never changes between retrains.
# The version lives in the metadata file (<name>.json), the single source of truth.
MODEL_FILENAME = "road_condition_model.joblib"
MODEL_VERSION = "rf-baseline-0.1"
SEED = 42
N_FOLDS = 5


def make_model(n_estimators: int = 150, max_depth: int | None = 12) -> RandomForestClassifier:
    return RandomForestClassifier(n_estimators=n_estimators, max_depth=max_depth, min_samples_leaf=3,
                                  class_weight="balanced", n_jobs=-1, random_state=SEED)


def session_folds(y, groups):
    return list(StratifiedGroupKFold(n_splits=N_FOLDS, shuffle=True, random_state=SEED).split(
        np.zeros(len(y)), y, groups))


def cross_validate(X, y, groups, folds, classes, **model_kw) -> tuple[dict, list[dict]]:
    fold_metrics = []
    for tr, te in folds:
        assert not set(groups[tr]) & set(groups[te]), "session leakage between train and test"
        clf = make_model(**model_kw).fit(X[tr], y[tr])
        fold_metrics.append(evaluate.compute_metrics(y[te], clf.predict(X[te]), classes))
    return evaluate.summarise_folds(fold_metrics), fold_metrics


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--channel-set", default="auto", choices=["auto", *features.CHANNEL_SETS])
    ap.add_argument("--n-estimators", type=int, default=150)
    ap.add_argument("--max-depth", type=int, default=12)
    ap.add_argument("--rebuild", action="store_true", help="rebuild the window cache from raw CSVs")
    args = ap.parse_args()
    model_kw = {"n_estimators": args.n_estimators, "max_depth": args.max_depth}

    windows, signals = preprocessing.load_or_build_windows(rebuild=args.rebuild)
    classes = list(preprocessing.CLASSES)
    y = windows["reference_label"].to_numpy()
    groups = windows["session_id"].to_numpy()
    folds = session_folds(y, groups)

    candidates = list(features.CHANNEL_SETS) if args.channel_set == "auto" else [args.channel_set]
    cv = {}
    for cs in candidates:
        X = features.extract_feature_matrix(signals, cs)
        cv[cs], _ = cross_validate(X, y, groups, folds, classes, **model_kw)
        print(f"[cv] {cs:9s} macro-F1 {cv[cs]['macro_f1']['mean']:.3f} ± {cv[cs]['macro_f1']['std']:.3f}  "
              + "  ".join(f"{c}:{cv[cs]['per_class_f1'][c]['mean']:.3f}" for c in classes))
    channel_set = max(cv, key=lambda k: cv[k]["macro_f1"]["mean"])

    tr, te = folds[0]
    X = features.extract_feature_matrix(signals, channel_set)
    model = make_model(**model_kw).fit(X[tr], y[tr])
    holdout = evaluate.compute_metrics(y[te], model.predict(X[te]), classes)

    MODELS_DIR.mkdir(parents=True, exist_ok=True)
    model_path = MODELS_DIR / MODEL_FILENAME
    joblib.dump(model, model_path, compress=3)
    test_sessions = sorted(set(groups[te]))
    meta = {
        "model_version": MODEL_VERSION,
        "created_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "algorithm": "RandomForestClassifier",
        "hyperparameters": {k: v for k, v in model.get_params().items() if k != "n_jobs"},
        "classes": [str(c) for c in model.classes_],
        "channel_set": channel_set,
        "requires_gravity": features.requires_gravity(channel_set),
        "feature_names": features.feature_names(channel_set),
        "window_s": preprocessing.WINDOW_S,
        "hop_s": preprocessing.HOP_S,
        "sampling_rate_hz": preprocessing.SAMPLING_RATE_HZ,
        "window_samples": int(signals.shape[1]),
        "accel_unit": "m/s^2 (linear acceleration, gravity removed)",
        "source_dataset": preprocessing.SOURCE_DATASET,
        "train_sessions": sorted(set(groups[tr])),
        "test_sessions": test_sessions,
        "n_train_windows": int(len(tr)),
        "n_test_windows": int(len(te)),
        "score_semantics": "fraction of trees voting for the class; NOT a calibrated probability of a real defect",
        "sklearn_version": sklearn.__version__,
        "python_version": platform.python_version(),
    }
    model_path.with_suffix(".json").write_text(json.dumps(meta, indent=2))

    evaluate.REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    counts = windows.groupby("reference_label").size().to_dict()
    report = {
        "model_version": MODEL_VERSION,
        "dataset": {"source": preprocessing.SOURCE_DATASET, "n_sessions": int(windows.session_id.nunique()),
                    "n_windows": int(len(windows)), "windows_per_class": {k: int(v) for k, v in counts.items()}},
        "cross_validation": cv,
        "selected_channel_set": channel_set,
        "holdout": holdout,
        "holdout_sessions": test_sessions,
    }
    (evaluate.REPORTS_DIR / "metrics.json").write_text(json.dumps(report, indent=2))
    md = [f"# RCIS model metrics: {MODEL_VERSION}", "",
          f"Dataset: {preprocessing.SOURCE_DATASET} (Rajshahi, Bangladesh), {report['dataset']['n_sessions']} sessions, "
          f"{len(windows)} labelled 1-s windows ({', '.join(f'{k}: {v}' for k, v in counts.items())}). "
          "Splits are by recording session. These results do **not** validate performance on Maputo roads.", ""]
    for cs, s in cv.items():
        md.append(evaluate.cv_markdown(s, f"Cross-validation, feature set `{cs}`"))
    md.append(evaluate.metrics_markdown(holdout, f"Hold-out (fold 0, {len(test_sessions)} unseen sessions), "
                                                  f"feature set `{channel_set}`"))
    (evaluate.REPORTS_DIR / "metrics.md").write_text("\n".join(md), encoding="utf-8")

    size_mb = model_path.stat().st_size / 1e6
    print(f"[holdout] macro-F1 {holdout['macro_f1']:.3f}; model -> {model_path} ({size_mb:.2f} MB), "
          f"feature set '{channel_set}'")


if __name__ == "__main__":
    main()
