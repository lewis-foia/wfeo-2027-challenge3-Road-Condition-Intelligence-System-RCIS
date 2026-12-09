"""Tests for the RCIS ML pipeline (Member 2).

These use synthetic signals only, so they run without the RoadSens-4M download.
Tests that need the trained artefact are skipped when it is absent.
"""

import inspect

import numpy as np
import pandas as pd
import pytest

from ml.src import features, inference, preprocessing, train

RATE = 100.0
L = 100


def _window(fn=lambda t: 0.0 * t, axis=2, n=L):
    t = np.arange(n) / RATE
    sig = np.zeros((n, 6))
    sig[:, axis] = fn(t)
    sig[:, 3:6] = [0.0, 9.80665, 0.0]  # gravity along device y
    return sig


# --- features ---------------------------------------------------------------

@pytest.mark.parametrize("cs", list(features.CHANNEL_SETS))
def test_feature_matrix_matches_feature_names(cs):
    X = features.extract_feature_matrix(np.stack([_window(), _window(np.sin)]), cs)
    assert X.shape == (2, len(features.feature_names(cs)))
    assert np.all(np.isfinite(X))


def test_constant_signal_statistics():
    sig = _window(lambda t: np.full_like(t, 2.0), axis=0)
    names = features.feature_names("device")
    row = dict(zip(names, features.extract_feature_matrix(sig[None], "device")[0]))
    assert row["x_mean"] == pytest.approx(2.0)
    assert row["x_rms"] == pytest.approx(2.0)
    assert row["x_std"] == pytest.approx(0.0, abs=1e-12)
    assert row["x_ptp"] == pytest.approx(0.0, abs=1e-12)
    assert row["x_kurt"] == 0.0 and row["x_skew"] == 0.0
    assert row["x_log_energy"] == pytest.approx(0.0, abs=1e-9)


def test_sine_energy_lands_in_matching_band():
    sig = _window(lambda t: np.sin(2 * np.pi * 10 * t), axis=2)
    names = features.feature_names("device")
    row = dict(zip(names, features.extract_feature_matrix(sig[None], "device")[0]))
    assert row["z_band_8_15"] > 0.95
    assert row["z_rms"] == pytest.approx(1 / np.sqrt(2), rel=1e-2)
    assert row["z_ptp"] == pytest.approx(2 * np.sin(np.radians(72)), rel=1e-6)  # sampled peaks at 72 deg


def test_oriented_channels_are_rotation_invariant():
    rng = np.random.default_rng(0)
    accel = rng.normal(size=(L, 3))
    g = np.tile([0.0, 0.0, 9.80665], (L, 1))
    theta = 0.7
    R = np.array([[1, 0, 0], [0, np.cos(theta), -np.sin(theta)], [0, np.sin(theta), np.cos(theta)]])
    a = features.extract_feature_matrix(np.hstack([accel, g])[None], "oriented")
    b = features.extract_feature_matrix(np.hstack([accel @ R.T, g @ R.T])[None], "oriented")
    np.testing.assert_allclose(a, b, rtol=1e-6, atol=1e-9)


def test_oriented_set_requires_gravity():
    with pytest.raises(ValueError):
        features.extract_feature_matrix(np.zeros((1, L, 3)), "oriented")


def test_reference_label_is_never_a_feature():
    for cs in features.CHANNEL_SETS:
        assert not any("label" in n for n in features.feature_names(cs))
    assert "reference_label" not in inspect.signature(inference.predict_window).parameters
    assert "reference_label" not in inspect.signature(features.extract_features).parameters


# --- labels and windows -----------------------------------------------------

def test_label_mapping_file():
    mapping = preprocessing.load_label_mapping()
    raw = pd.Series(["Pothole", "Bump", None, "Something else"])
    assert list(preprocessing.map_labels(raw, mapping)) == ["pothole", "bump", "normal", "unknown"]


def test_window_label_majority_rule():
    lab = np.array(["bump"] * 60 + ["normal"] * 40, dtype=object)
    assert preprocessing.window_label(lab) == ("bump", 0.6)
    tie = np.array(["bump"] * 50 + ["normal"] * 50, dtype=object)
    assert preprocessing.window_label(tie)[0] is None
    unk = np.array(["unknown"] * 80 + ["normal"] * 20, dtype=object)
    assert preprocessing.window_label(unk)[0] is None


def _session_frame(n=400, label_from=200, gps=True):
    rng = np.random.default_rng(1)
    df = pd.DataFrame({"t": np.arange(n) / RATE})
    for c in preprocessing.SIGNAL_COLS:
        df[c] = rng.normal(size=n)
    df["lat"] = np.linspace(24.37, 24.38, n) if gps else np.nan
    df["lon"] = np.linspace(88.60, 88.61, n) if gps else np.nan
    df["label"] = ["normal"] * label_from + ["pothole"] * (n - label_from)
    return df


def test_make_windows_counts_labels_and_metadata():
    meta, sig = preprocessing.make_windows(_session_frame(), "s1")
    assert sig.shape == (len(meta), L, 6)
    assert len(meta) == 6  # 7 starts (0,50,...,300); the 150-250 window is a 50/50 tie and dropped
    assert set(meta.reference_label) == {"normal", "pothole"}
    assert meta.latitude.notna().all() and (meta.speed_kmh > 0).all()


def test_make_windows_without_gps_gives_missing_coordinates():
    meta, _ = preprocessing.make_windows(_session_frame(gps=False), "s2")
    assert meta.latitude.isna().all() and meta.speed_kmh.isna().all()


def test_make_windows_drops_mostly_missing_windows():
    df = _session_frame()
    df.loc[0:60, "accelerometer_x"] = np.nan
    meta, sig = preprocessing.make_windows(df, "s3")
    assert meta.t_start.min() > 0.0
    assert not np.isnan(sig).any()


# --- split ------------------------------------------------------------------

def test_session_folds_never_share_sessions():
    groups = np.repeat([f"s{i}" for i in range(20)], 30)
    y = np.tile(["normal", "bump", "pothole"], 200)
    for tr, te in train.session_folds(y, groups):
        assert not set(groups[tr]) & set(groups[te])


# --- inference (needs the trained artefact) ---------------------------------

needs_model = pytest.mark.skipif(not inference.DEFAULT_MODEL_PATH.exists(),
                                 reason="trained model not present; run python -m ml.src.train")


def _random_window(seed=0, n=L):
    rng = np.random.default_rng(seed)
    return rng.normal(scale=1.5, size=n), rng.normal(scale=1.5, size=n), rng.normal(scale=2.0, size=n)


@needs_model
def test_predict_window_matches_contract_shape():
    out = inference.predict_window(*_random_window(), sampling_rate_hz=100)
    info = inference.get_model_info()
    assert set(out) == {"class", "score", "class_scores"}
    assert out["class"] in info["classes"]
    assert 0.0 <= out["score"] <= 1.0
    assert out["score"] == max(out["class_scores"].values())
    assert sum(out["class_scores"].values()) == pytest.approx(1.0, abs=1e-3)
    assert info["model_version"] == "rf-baseline-0.1"


@needs_model
def test_predict_window_is_deterministic():
    w = _random_window(3)
    assert inference.predict_window(*w) == inference.predict_window(*w)


@needs_model
@pytest.mark.parametrize("kwargs, n", [({}, 20), ({"sampling_rate_hz": 50}, L)])
def test_predict_window_rejects_bad_windows(kwargs, n):
    with pytest.raises(inference.InvalidWindowError):
        inference.predict_window(*_random_window(n=n), **kwargs)


@needs_model
def test_predict_window_rejects_mostly_missing_samples():
    x, y, z = _random_window()
    x[:30] = np.nan
    with pytest.raises(inference.InvalidWindowError):
        inference.predict_window(x, y, z)
