"""Per-window statistical features, shared by training and inference.

Channels derived from linear acceleration a = (ax, ay, az) [m/s^2] and, when
available, the gravity vector g = (gx, gy, gz) [m/s^2], both in the phone frame:

- `x`, `y`, `z`: raw device-frame axes (depend on how the phone is mounted)
- `mag`:   |a|, orientation-invariant
- `vert`:  a . g_hat, the component along gravity (road-normal), orientation-invariant
- `horiz`: sqrt(|a|^2 - vert^2), the in-plane component, orientation-invariant

Statistics per channel:
- time domain (playbook 2.3): mean, std, RMS, min, max, peak-to-peak
- shape: max |v|, kurtosis, skewness, jerk std, max |jerk|
- frequency (added because the audit confirmed uniform 100 Hz sampling): share of
  spectral energy in 0-3, 3-8, 8-15, 15-25 and 25-50 Hz bands, and log total energy

`reference_label` is never an input here.
"""

from __future__ import annotations

import warnings

import numpy as np
from scipy.stats import kurtosis, skew

STATS = ("mean", "std", "rms", "min", "max", "ptp",
         "absmax", "kurt", "skew", "jerk_std", "jerk_absmax",
         "band_0_3", "band_3_8", "band_8_15", "band_15_25", "band_25_50", "log_energy")
BANDS_HZ = ((0, 3), (3, 8), (8, 15), (15, 25), (25, np.inf))
CHANNEL_SETS: dict[str, tuple[str, ...]] = {
    "device": ("x", "y", "z", "mag"),
    "oriented": ("vert", "horiz", "mag"),
}
GRAVITY_CHANNELS = {"vert", "horiz"}


def requires_gravity(channel_set: str) -> bool:
    return bool(GRAVITY_CHANNELS & set(CHANNEL_SETS[channel_set]))


def feature_names(channel_set: str = "device") -> list[str]:
    return [f"{ch}_{st}" for ch in CHANNEL_SETS[channel_set] for st in STATS]


def _derive_channels(accel: np.ndarray, gravity: np.ndarray | None, channels) -> dict[str, np.ndarray]:
    """accel, gravity: [n_windows, L, 3]. Returns {channel: [n_windows, L]}."""
    out: dict[str, np.ndarray] = {}
    mag = np.linalg.norm(accel, axis=-1)
    for i, name in enumerate(("x", "y", "z")):
        if name in channels:
            out[name] = accel[..., i]
    if "mag" in channels:
        out["mag"] = mag
    if GRAVITY_CHANNELS & set(channels):
        if gravity is None:
            raise ValueError("This feature set needs gravity_x/y/z to orient the signal.")
        g_mean = gravity.mean(axis=1, keepdims=True)  # per-window gravity direction
        g_hat = g_mean / np.clip(np.linalg.norm(g_mean, axis=-1, keepdims=True), 1e-9, None)
        vert = np.sum(accel * g_hat, axis=-1)
        out["vert"] = vert
        out["horiz"] = np.sqrt(np.clip(mag**2 - vert**2, 0.0, None))
    return out


def _channel_stats(v: np.ndarray, rate_hz: float) -> list[np.ndarray]:
    """v: [n_windows, L] -> list of len(STATS) arrays of shape [n_windows]."""
    jerk = np.diff(v, axis=1) * rate_hz
    flat = v.std(axis=1) < 1e-9  # constant windows have undefined higher moments -> 0
    with np.errstate(all="ignore"), warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)
        k = np.where(flat, 0.0, np.nan_to_num(kurtosis(v, axis=1), nan=0.0))
        s = np.where(flat, 0.0, np.nan_to_num(skew(v, axis=1), nan=0.0))
    spec = np.abs(np.fft.rfft(v - v.mean(axis=1, keepdims=True), axis=1)) ** 2
    freqs = np.fft.rfftfreq(v.shape[1], d=1.0 / rate_hz)
    total = spec.sum(axis=1)
    safe_total = np.where(total > 0, total, 1.0)
    bands = [spec[:, (freqs >= lo) & (freqs < hi)].sum(axis=1) / safe_total for lo, hi in BANDS_HZ]
    return [v.mean(axis=1), v.std(axis=1), np.sqrt(np.mean(v**2, axis=1)),
            v.min(axis=1), v.max(axis=1), v.max(axis=1) - v.min(axis=1),
            np.abs(v).max(axis=1), k, s, jerk.std(axis=1), np.abs(jerk).max(axis=1),
            *bands, np.log1p(total)]


def extract_feature_matrix(signals: np.ndarray, channel_set: str = "device",
                           rate_hz: float = 100.0) -> np.ndarray:
    """signals: [n_windows, L, 3|6] (accel xyz [+ gravity xyz]) -> [n_windows, n_features]."""
    signals = np.asarray(signals, dtype=float)
    if signals.ndim != 3 or signals.shape[-1] not in (3, 6):
        raise ValueError(f"expected [n, L, 3|6] signals, got {signals.shape}")
    accel = signals[..., :3]
    gravity = signals[..., 3:6] if signals.shape[-1] == 6 else None
    chans = _derive_channels(accel, gravity, CHANNEL_SETS[channel_set])
    cols = []
    for ch in CHANNEL_SETS[channel_set]:
        cols += _channel_stats(chans[ch], rate_hz)
    return np.column_stack(cols)


def extract_features(accel_x, accel_y, accel_z, gravity_x=None, gravity_y=None, gravity_z=None,
                     channel_set: str = "device", rate_hz: float = 100.0) -> np.ndarray:
    """Single-window convenience wrapper -> 1-D feature vector ordered as feature_names()."""
    accel = np.column_stack([accel_x, accel_y, accel_z]).astype(float)
    parts = [accel]
    if gravity_x is not None:
        parts.append(np.column_stack([gravity_x, gravity_y, gravity_z]).astype(float))
    return extract_feature_matrix(np.concatenate(parts, axis=1)[None, ...], channel_set, rate_hz)[0]
