"""Public prediction interface for the RCIS backend (Member 3).

    from ml.src.inference import predict_window, get_model_info

    prediction = predict_window(accel_x, accel_y, accel_z, sampling_rate_hz=100)
    # -> {"class": "bump", "score": 0.61, "class_scores": {"normal": 0.22, "bump": 0.61, "pothole": 0.17}}

The returned dict is the `prediction` object of docs/api_contract.md. Put
`get_model_info()["model_version"]` in the event's `model_version` field.

The model is loaded from $MODEL_PATH (relative paths are resolved from the repo
root), defaulting to ml/models/road_condition_model.joblib. Its metadata must sit
next to it as road_condition_model.json; the version string comes from there.

Inputs are one window of linear acceleration (gravity removed) in m/s^2, about
`window_samples` samples long at the model's sampling rate (1 s at 100 Hz for
rf-baseline-0.1). Gravity is only needed if the model metadata says
`requires_gravity: true`. There is deliberately no `reference_label` parameter:
ground truth must never reach the model.

The score is the fraction of trees voting for the class. It is a model output,
not a calibrated probability that a real road defect exists.
"""

from __future__ import annotations

import json
import os
from functools import lru_cache
from pathlib import Path

import joblib
import numpy as np

from ml.src import features

REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_MODEL_PATH = REPO_ROOT / "ml" / "models" / "road_condition_model.joblib"
LENGTH_TOLERANCE = 0.2  # accept windows within +/-20% of the trained length
RATE_TOLERANCE = 0.05


class InvalidWindowError(ValueError):
    """The sensor window cannot be scored by this model (length, rate, NaNs, shape)."""


def _resolve_path(path: str | os.PathLike | None) -> Path:
    p = Path(path or os.getenv("MODEL_PATH") or DEFAULT_MODEL_PATH)
    return p if p.is_absolute() else REPO_ROOT / p


@lru_cache(maxsize=4)
def _load(path_str: str):
    path = Path(path_str)
    if not path.exists():
        raise FileNotFoundError(f"Model artefact not found: {path}. Run `python -m ml.src.train`.")
    meta_path = path.with_suffix(".json")
    model = joblib.load(path)
    meta = json.loads(meta_path.read_text()) if meta_path.exists() else {}
    if list(map(str, model.classes_)) != meta.get("classes", list(map(str, model.classes_))):
        raise RuntimeError("Model classes do not match its metadata file.")
    return model, meta


def load_model(path: str | os.PathLike | None = None):
    """Return (model, metadata). Cached; path defaults to $MODEL_PATH or the shipped baseline."""
    return _load(str(_resolve_path(path)))


def get_model_info(path: str | os.PathLike | None = None) -> dict:
    """Small, JSON-safe summary for /health and the dashboard."""
    _, meta = load_model(path)
    keys = ("model_version", "classes", "window_s", "sampling_rate_hz", "window_samples",
            "requires_gravity", "accel_unit", "source_dataset", "score_semantics")
    return {k: meta.get(k) for k in keys}


def _as_1d(name: str, values) -> np.ndarray:
    arr = np.asarray(values, dtype=float).reshape(-1)
    if arr.size == 0:
        raise InvalidWindowError(f"{name} is empty")
    return arr


def predict_window(accel_x, accel_y, accel_z, sampling_rate_hz: float = 100.0,
                   gravity_x=None, gravity_y=None, gravity_z=None,
                   model_path: str | os.PathLike | None = None) -> dict:
    """Classify one sensor window. Raises InvalidWindowError for unusable input."""
    model, meta = load_model(model_path)
    axes = [_as_1d("accel_x", accel_x), _as_1d("accel_y", accel_y), _as_1d("accel_z", accel_z)]
    if len({a.size for a in axes}) != 1:
        raise InvalidWindowError("accel_x, accel_y and accel_z must have the same length")

    expected_rate = float(meta.get("sampling_rate_hz", 100.0))
    if abs(float(sampling_rate_hz) - expected_rate) > RATE_TOLERANCE * expected_rate:
        raise InvalidWindowError(f"sampling_rate_hz={sampling_rate_hz} but the model expects {expected_rate} Hz")
    expected_len = int(meta.get("window_samples", 100))
    n = axes[0].size
    if abs(n - expected_len) > LENGTH_TOLERANCE * expected_len:
        raise InvalidWindowError(f"window has {n} samples; expected about {expected_len}")

    cols = axes
    if gravity_x is not None:
        grav = [_as_1d("gravity_x", gravity_x), _as_1d("gravity_y", gravity_y), _as_1d("gravity_z", gravity_z)]
        if any(g.size != n for g in grav):
            raise InvalidWindowError("gravity arrays must match the acceleration length")
        cols = axes + grav
    elif meta.get("requires_gravity"):
        raise InvalidWindowError("this model needs gravity_x/y/z")

    sig = np.column_stack(cols)
    nan_rows = np.isnan(sig).any(axis=1)
    if nan_rows.mean() > 0.1:
        raise InvalidWindowError("more than 10% of samples are missing")
    if nan_rows.any():
        idx = np.arange(n)
        for j in range(sig.shape[1]):
            ok = ~np.isnan(sig[:, j])
            sig[:, j] = np.interp(idx, idx[ok], sig[ok, j])

    X = features.extract_feature_matrix(sig[None, ...], meta.get("channel_set", "device"), expected_rate)
    if not np.all(np.isfinite(X)):
        raise InvalidWindowError("non-finite feature values")
    proba = model.predict_proba(X)[0]
    classes = [str(c) for c in model.classes_]
    best = int(np.argmax(proba))
    return {
        "class": classes[best],
        "score": round(float(proba[best]), 4),
        "class_scores": {c: round(float(p), 4) for c, p in zip(classes, proba)},
    }
