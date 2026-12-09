"""Phase A1 audit of the RoadSens-4M v3 "Combined CSV with GIS and Weather Data" files.

Reads the extracted per-session CSVs (read-only) and writes a machine-readable
summary to ml/reports/audit_roadsens4m.json plus a console report.

Usage (from repo root):
    python -m ml.notebooks.01_audit  # not importable due to leading digit; use:
    python ml/notebooks/01_audit.py [--root data/raw/roadsens4m_v3/csv]
"""

from __future__ import annotations

import argparse
import json
from collections import Counter
from pathlib import Path

import numpy as np
import pandas as pd

ACCEL = ["accelerometer_x", "accelerometer_y", "accelerometer_z"]


def audit_file(path: Path, group: str) -> dict:
    df = pd.read_csv(path, low_memory=False)
    t = df["seconds_elapsed"].to_numpy(dtype=float)
    dt = np.diff(t)
    info: dict = {
        "file": path.name,
        "group": group,
        "rows": int(len(df)),
        "n_columns": int(df.shape[1]),
        "duration_s": float(t[-1] - t[0]) if len(t) else 0.0,
        "dt_median": float(np.median(dt)) if len(dt) else None,
        "dt_p01": float(np.percentile(dt, 1)) if len(dt) else None,
        "dt_p99": float(np.percentile(dt, 99)) if len(dt) else None,
        "dt_max": float(dt.max()) if len(dt) else None,
        "non_monotonic_steps": int((dt <= 0).sum()),
        "accel_missing_frac": float(df[ACCEL].isna().any(axis=1).mean()),
        "accel_abs_max": float(df[ACCEL].abs().max().max()),
        "gravity_mag_median": float(
            np.sqrt((df[["gravity_x", "gravity_y", "gravity_z"]] ** 2).sum(axis=1)).median()
        ),
        "has_location": {"location_latitude", "location_longitude"} <= set(df.columns),
        "has_annotation": "annotation_text" in df.columns,
        "location_cols": [c for c in df.columns if c.startswith("location_")],
        "annotation_cols": [c for c in df.columns if c.startswith("annotation_")],
    }
    if "annotation_millisecond_press_duration" not in df.columns:
        df["annotation_millisecond_press_duration"] = np.nan
    if info["has_location"]:
        loc = df[["location_latitude", "location_longitude"]].dropna()
        info["location_rows_frac"] = float(len(loc) / len(df))
        if len(loc):
            info["lat_range"] = [float(loc.iloc[:, 0].min()), float(loc.iloc[:, 0].max())]
            info["lon_range"] = [float(loc.iloc[:, 1].min()), float(loc.iloc[:, 1].max())]
    if info["has_annotation"]:
        ann = df.loc[df["annotation_text"].notna(), ["seconds_elapsed", "annotation_text",
                                                     "annotation_millisecond_press_duration"]]
        info["annotation_rows"] = int(len(ann))
        info["annotation_counts"] = dict(Counter(ann["annotation_text"].astype(str)))
        dur = ann["annotation_millisecond_press_duration"].dropna()
        info["press_ms_median"] = float(dur.median()) if len(dur) else None
        info["press_ms_max"] = float(dur.max()) if len(dur) else None
        # Spacing between consecutive annotated rows (detects runs vs single-row marks)
        at = ann["seconds_elapsed"].to_numpy(dtype=float)
        info["annotation_gap_min_s"] = float(np.diff(at).min()) if len(at) > 1 else None
    return info, list(df.columns)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default="data/raw/roadsens4m_v3/csv")
    ap.add_argument("--out", default="ml/reports/audit_roadsens4m.json")
    args = ap.parse_args()
    root = Path(args.root)

    results, schemas, skipped = [], {}, []
    for group in ("anomalies", "normal"):
        for p in sorted((root / group).glob("*.csv"), key=lambda q: int(q.name.split(" ")[0].split(".")[0])):
            header = pd.read_csv(p, nrows=0).columns
            if "seconds_elapsed" not in header:
                skipped.append({"file": p.name, "group": group, "columns": list(header)})
                continue
            info, cols = audit_file(p, group)
            results.append(info)
            schemas.setdefault(tuple(cols), []).append(p.name)

    df = pd.DataFrame(results)
    labels = Counter()
    for c in df.get("annotation_counts", pd.Series(dtype=object)).dropna():
        labels.update(c)

    summary = {
        "n_files": len(df),
        "n_files_by_group": df["group"].value_counts().to_dict(),
        "total_rows": int(df["rows"].sum()),
        "total_duration_h": float(df["duration_s"].sum() / 3600),
        "dt_median_overall": float(df["dt_median"].median()),
        "files_with_dt_max_gt_0p05": int((df["dt_max"] > 0.05).sum()),
        "files_with_non_monotonic": int((df["non_monotonic_steps"] > 0).sum()),
        "annotation_label_counts": dict(labels),
        "skipped_non_session_files": skipped,
        "distinct_schemas": [{"n_cols": len(k), "n_files": len(v), "example": v[0], "columns": list(k)}
                             for k, v in schemas.items()],
    }
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    Path(args.out).write_text(json.dumps({"summary": summary, "files": results}, indent=2, default=str))

    pd.set_option("display.width", 220, "display.max_columns", 30)
    print(json.dumps({k: v for k, v in summary.items() if k != "distinct_schemas"}, indent=2))
    for s in summary["distinct_schemas"]:
        print(f"schema: {s['n_cols']} cols, {s['n_files']} files (e.g. {s['example']})")
    print(df[["file", "rows", "duration_s", "dt_median", "dt_max", "non_monotonic_steps",
              "accel_missing_frac", "gravity_mag_median", "location_rows_frac",
              "annotation_rows", "press_ms_median"]].describe(include="all").T)


if __name__ == "__main__":
    main()
