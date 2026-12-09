"""Load RoadSens-4M v3 sessions, map labels and cut labelled sensor windows.

Source component: Figshare "Combined CSV with GIS and Weather Data" (sessions 1-103,
except 3 which is absent and 99 which is only shipped inside "Isolated Data").
Raw files under data/raw/ are only read, never modified.

Signal facts established by the audit (ml/notebooks/01_audit.py):
- `seconds_elapsed` is relative time; uniform 0.01 s steps (100 Hz) in every session.
- `accelerometer_*` is linear acceleration (gravity removed) in m/s^2;
  `gravity_*` holds the gravity vector (|g| = 9.80665 m/s^2), device frame.
- `annotation_text` is `Pothole` / `Bump` over an interval of rows, empty otherwise
  (the dataset's own summary files call the empty rows "Clean Road Rows").
- GPS columns exist only in annotated sessions; normal-only sessions have no GPS.
"""

from __future__ import annotations

import csv
import os
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

REPO_ROOT = Path(__file__).resolve().parents[2]
DATA_ROOT = Path(os.getenv("RCIS_DATA_ROOT", REPO_ROOT / "data" / "raw" / "roadsens4m_v3"))
LABEL_MAPPING_PATH = REPO_ROOT / "data" / "annotations" / "label_mapping.csv"

SOURCE_DATASET = "RoadSens-4M v3"
SAMPLING_RATE_HZ = 100.0
WINDOW_S = 1.0
HOP_S = 0.5  # 50% overlap; safe because the train/test split is by session
MIN_LABEL_COVERAGE = 0.5  # window label must cover strictly more than this fraction
MAX_NAN_FRACTION = 0.1

CLASSES = ("normal", "bump", "pothole")
ACCEL_COLS = ("accelerometer_x", "accelerometer_y", "accelerometer_z")
GRAVITY_COLS = ("gravity_x", "gravity_y", "gravity_z")
SIGNAL_COLS = ACCEL_COLS + GRAVITY_COLS  # order of the signal tensor's last axis


@dataclass(frozen=True)
class SessionFile:
    session_id: str
    number: int
    path: Path
    kind: str  # "annotated" or "normal_only"


def load_label_mapping(path: Path = LABEL_MAPPING_PATH) -> dict[str, str]:
    """Return {source_label: rcis_label}; '' is the empty annotation, '*' the fallback."""
    mapping: dict[str, str] = {}
    with open(path, newline="", encoding="utf-8") as fh:
        for row in csv.DictReader(fh):
            if row["source_dataset"] == SOURCE_DATASET:
                mapping[row["source_label"]] = row["rcis_label"]
    return mapping


def map_labels(raw: pd.Series, mapping: dict[str, str]) -> np.ndarray:
    fallback = mapping.get("*", "unknown")
    text = raw.fillna("").astype(str).str.strip()
    return text.map(lambda v: mapping.get(v, fallback)).to_numpy(dtype=object)


def session_id_for(number: int) -> str:
    return f"roadsens4m_{number:03d}"


def _has_sensor_header(path: Path) -> bool:
    return "seconds_elapsed" in pd.read_csv(path, nrows=0).columns


def discover_sessions(root: Path = DATA_ROOT) -> list[SessionFile]:
    """Locate one CSV per session; skips summary tables such as csv/anomalies/99.csv."""
    root = Path(root)
    found: dict[int, SessionFile] = {}
    for p in (root / "csv" / "anomalies").glob("*.csv"):
        if p.stem.isdigit() and _has_sensor_header(p):
            n = int(p.stem)
            found[n] = SessionFile(session_id_for(n), n, p, "annotated")
    # Session 99's full file is only distributed inside "Isolated Data".
    for p in (root / "isolated").glob("**/*_combined_with_annotations_and_gis.csv"):
        n = int(p.name.split("_")[0])
        if n not in found and _has_sensor_header(p):
            found[n] = SessionFile(session_id_for(n), n, p, "annotated")
    for p in (root / "csv" / "normal").glob("* - Normal Road.csv"):
        n = int(p.name.split(" ")[0])
        found.setdefault(n, SessionFile(session_id_for(n), n, p, "normal_only"))
    if not found:
        raise FileNotFoundError(f"No RoadSens-4M session CSVs under {root}. See data/README.md.")
    return [found[k] for k in sorted(found)]


def load_session(sf: SessionFile, mapping: dict[str, str] | None = None) -> pd.DataFrame:
    """Return a tidy per-sample frame: t, 6 signal columns, lat, lon, label."""
    mapping = mapping or load_label_mapping()
    wanted = {"seconds_elapsed", "annotation_text", "location_latitude", "location_longitude",
              *SIGNAL_COLS}
    df = pd.read_csv(sf.path, usecols=lambda c: c in wanted, low_memory=False)
    df = df.sort_values("seconds_elapsed").drop_duplicates("seconds_elapsed", keep="first")
    out = pd.DataFrame({"t": df["seconds_elapsed"].to_numpy(dtype=float)})
    for c in SIGNAL_COLS:
        out[c] = pd.to_numeric(df[c], errors="coerce").to_numpy(dtype=float)
    for src, dst in (("location_latitude", "lat"), ("location_longitude", "lon")):
        out[dst] = pd.to_numeric(df[src], errors="coerce").to_numpy(dtype=float) if src in df else np.nan
    if sf.kind == "normal_only" or "annotation_text" not in df:
        out["label"] = "normal"
    else:
        out["label"] = map_labels(df["annotation_text"], mapping)
    return out.reset_index(drop=True)


def estimate_sampling_rate(t: np.ndarray) -> float:
    dt = np.diff(t)
    return float(1.0 / np.median(dt)) if len(dt) else float("nan")


def _haversine_m(lat1, lon1, lat2, lon2) -> float:
    r = 6_371_000.0
    p1, p2 = np.radians(lat1), np.radians(lat2)
    dphi, dlmb = p2 - p1, np.radians(lon2 - lon1)
    a = np.sin(dphi / 2) ** 2 + np.cos(p1) * np.cos(p2) * np.sin(dlmb / 2) ** 2
    return float(2 * r * np.arcsin(np.sqrt(a)))


def window_label(labels: np.ndarray, min_coverage: float = MIN_LABEL_COVERAGE) -> tuple[str | None, float]:
    """Majority label of a window and its coverage; None if no label covers > min_coverage."""
    values, counts = np.unique(labels, return_counts=True)
    i = int(np.argmax(counts))
    coverage = counts[i] / len(labels)
    if coverage <= min_coverage or values[i] == "unknown":
        return None, float(coverage)
    return str(values[i]), float(coverage)


def make_windows(df: pd.DataFrame, session_id: str, rate_hz: float = SAMPLING_RATE_HZ,
                 window_s: float = WINDOW_S, hop_s: float = HOP_S,
                 min_coverage: float = MIN_LABEL_COVERAGE) -> tuple[pd.DataFrame, np.ndarray]:
    """Cut fixed-length windows. Returns (metadata frame, signals[n, L, 6])."""
    L, hop = int(round(window_s * rate_hz)), int(round(hop_s * rate_hz))
    sig_all = df[list(SIGNAL_COLS)].to_numpy(dtype=float)
    labels, t = df["label"].to_numpy(dtype=object), df["t"].to_numpy(dtype=float)
    lat, lon = df["lat"].to_numpy(dtype=float), df["lon"].to_numpy(dtype=float)
    meta, sigs = [], []
    for start in range(0, len(df) - L + 1, hop):
        end = start + L
        sig = sig_all[start:end]
        nan_rows = np.isnan(sig).any(axis=1)
        if nan_rows.mean() > MAX_NAN_FRACTION:
            continue
        if nan_rows.any():  # short gaps only: linear interpolation inside the window
            sig = pd.DataFrame(sig).interpolate(limit_direction="both").to_numpy()
        label, coverage = window_label(labels[start:end], min_coverage)
        if label is None:
            continue
        mid = start + L // 2
        has_gps = not (np.isnan(lat[start]) or np.isnan(lat[end - 1]))
        speed = (_haversine_m(lat[start], lon[start], lat[end - 1], lon[end - 1])
                 / max(t[end - 1] - t[start], 1e-9) * 3.6) if has_gps else None
        meta.append({
            "session_id": session_id,
            "window_index": len(meta),
            "t_start": float(t[start]),
            "t_end": float(t[end - 1]),
            "latitude": None if np.isnan(lat[mid]) else float(lat[mid]),
            "longitude": None if np.isnan(lon[mid]) else float(lon[mid]),
            "speed_kmh": None if speed is None else round(speed, 2),
            "reference_label": label,
            "label_coverage": round(coverage, 3),
        })
        sigs.append(sig)
    signals = np.stack(sigs) if sigs else np.empty((0, L, len(SIGNAL_COLS)))
    # Missing GPS/speed are NaN here; exporters convert NaN to JSON null.
    meta_df = pd.DataFrame(meta, columns=[
        "session_id", "window_index", "t_start", "t_end", "latitude", "longitude",
        "speed_kmh", "reference_label", "label_coverage"])
    meta_df = meta_df.astype({"latitude": float, "longitude": float, "speed_kmh": float})
    return meta_df, signals


def build_window_table(root: Path = DATA_ROOT, **window_kwargs) -> tuple[pd.DataFrame, np.ndarray]:
    """Window every discovered session. Returns (metadata, signals[n, L, 6])."""
    mapping = load_label_mapping()
    metas, sigs = [], []
    for sf in discover_sessions(root):
        df = load_session(sf, mapping)
        rate = estimate_sampling_rate(df["t"].to_numpy())
        if abs(rate - SAMPLING_RATE_HZ) > 0.05 * SAMPLING_RATE_HZ:
            raise ValueError(f"{sf.session_id}: sampling rate {rate:.1f} Hz != {SAMPLING_RATE_HZ} Hz")
        meta, sig = make_windows(df, sf.session_id, **window_kwargs)
        meta["session_kind"] = sf.kind
        metas.append(meta)
        sigs.append(sig)
    return pd.concat(metas, ignore_index=True), np.concatenate(sigs)


CACHE_PATH = REPO_ROOT / "data" / "processed" / "roadsens4m_windows.npz"


def load_or_build_windows(cache: Path = CACHE_PATH, rebuild: bool = False) -> tuple[pd.DataFrame, np.ndarray]:
    """Cached wrapper around build_window_table (cache lives in git-ignored data/processed)."""
    if cache.exists() and not rebuild:
        z = np.load(cache, allow_pickle=False)
        meta = pd.read_json(cache.with_suffix(".meta.json"), orient="records")
        return meta, z["signals"]
    meta, signals = build_window_table()
    cache.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(cache, signals=signals)
    meta.to_json(cache.with_suffix(".meta.json"), orient="records")
    return meta, signals


if __name__ == "__main__":
    m, s = load_or_build_windows(rebuild=True)
    print(f"windows: {len(m)}  signal tensor: {s.shape}")
    print(m.groupby("reference_label").size())
    print(f"sessions: {m.session_id.nunique()}")
