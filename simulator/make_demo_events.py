"""Build demo events for the RCIS dashboard, scored by the real trained model.

Run from the repository root, with the trained model in ml/models/:

    # 1) Recorded data: windows from held-out RoadSens-4M sessions (needs data/raw or the cache)
    python -m simulator.make_demo_events roadsens --sessions 3 --out data/sample/demo_roadsens.json

    # 2) Simulated Maputo data along real roads (GeoJSON LineStrings, e.g. from overpass-turbo)
    python -m simulator.make_demo_events maputo --roads maputo_roads.geojson --out data/sample/demo_maputo.json

    # 3) Small file for the duplicate demo (import it twice in the video; a handful of events)
    python -m simulator.make_demo_events maputo --roads maputo_roads.geojson --max-events 5 \
        --hotspots 1 --vehicles 1 --runs 1 --seed 99 --out data/sample/demo_duplicates.json

Keep the two main files at 450 events or fewer together: the dashboard map loads the newest 500.

Then sign in as operator, open "Offline queue & sync" and use "Queue events from a JSON file".

Rules kept (docs/api_contract.md section 7):
- Every prediction comes from ml.src.inference / the saved model, never from a label.
- RoadSens events stay external_recorded, at their real Bangladesh coordinates.
- The dataset has no clock time, so `timestamp` is the replay time and `notes` says so (decision D2, option b).
- Maputo events are `synthetic`, `source_dataset: null`, and their notes say they are simulated.
- Event IDs are deterministic: re-running with the same arguments gives the same IDs, so a
  re-import is reported as duplicates instead of creating new records.
"""

from __future__ import annotations

import argparse
import json
import math
import random
import uuid
from collections import Counter
from datetime import datetime, timedelta, timezone
from pathlib import Path

import numpy as np

from ml.src import features, inference, preprocessing

NS = uuid.UUID("6f1c2a52-6a8e-4b8e-9a51-0c6b7f0e2d11")  # namespace for deterministic event IDs
RATE = 100.0


def iso(t: datetime) -> str:
    return t.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def clean(x):
    return None if x is None or (isinstance(x, float) and math.isnan(x)) else x


def write(events: list[dict], out: str) -> None:
    path = Path(out)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"events": events}, indent=1), encoding="utf-8")
    print(f"Wrote {len(events)} events to {path}")


# --------------------------------------------------------------------------- RoadSens replay

def roadsens(args, windows=None, signals=None) -> list[dict]:
    model, meta = inference.load_model()
    if windows is None:
        windows, signals = preprocessing.load_or_build_windows()
    test = set(meta["test_sessions"])
    has_gps = windows["latitude"].notna()
    cand = windows[windows["session_id"].isin(test) & has_gps]
    if args.session_ids:
        chosen = args.session_ids
    else:  # held-out sessions with the most bump/pothole windows make the most useful demo
        anomalies = cand[cand["reference_label"] != "normal"].groupby("session_id").size()
        chosen = list(anomalies.sort_values(ascending=False).index[: args.sessions])
    rows = cand[cand["session_id"].isin(chosen)]
    rows = rows[rows["window_index"] % args.step == 0]  # step 2 = no overlapping windows
    rows = rows.sort_values(["session_id", "window_index"]).head(args.max_events)
    X = features.extract_feature_matrix(signals[rows.index.to_numpy()], meta["channel_set"])
    proba = model.predict_proba(X)
    classes = [str(c) for c in model.classes_]

    replay = datetime.now(timezone.utc).replace(microsecond=0) - timedelta(hours=2)
    events = []
    for (_, w), p in zip(rows.iterrows(), proba):
        best = int(np.argmax(p))
        t0 = replay + timedelta(seconds=float(w["t_start"]))
        events.append({
            "event_id": str(uuid.uuid5(NS, f"roadsens:{w['session_id']}:{int(w['window_index'])}")),
            "data_origin": "external_recorded",
            "source_dataset": preprocessing.SOURCE_DATASET,
            "session_id": w["session_id"],
            "timestamp": iso(t0),
            "latitude": clean(float(w["latitude"])),
            "longitude": clean(float(w["longitude"])),
            "reference_label": w["reference_label"],
            "prediction": {"class": classes[best], "score": round(float(p[best]), 4),
                           "class_scores": {c: round(float(v), 4) for c, v in zip(classes, p)}},
            "model_version": meta["model_version"],
            "speed_kmh": clean(float(w["speed_kmh"])),
            "sampling_rate_hz": RATE,
            "window_start": None,
            "window_end": None,
            "vehicle_id": None,
            "notes": (f"timestamp = replay time; recording time unknown. "
                      f"Window starts {w['t_start']:.1f} s after recording start. Held-out session."),
        })
    agree = sum(e["reference_label"] == e["prediction"]["class"] for e in events)
    print(f"Sessions: {chosen}")
    print(f"Reference labels: {dict(Counter(e['reference_label'] for e in events))}")
    print(f"Predictions:      {dict(Counter(e['prediction']['class'] for e in events))}")
    print(f"Prediction == reference label in {agree} of {len(events)} windows")
    return events


# --------------------------------------------------------------------------- Simulated Maputo

def load_lines(path: str) -> list[list[tuple[float, float]]]:
    gj = json.loads(Path(path).read_text(encoding="utf-8"))
    feats = gj["features"] if gj.get("type") == "FeatureCollection" else [gj]
    lines = []
    for f in feats:
        g = f.get("geometry") or {}
        if g.get("type") == "LineString":
            lines.append(g["coordinates"])
        elif g.get("type") == "MultiLineString":
            lines.extend(g["coordinates"])
    if not lines:
        raise SystemExit(f"{path}: no LineString features found")
    return [[(float(lon), float(lat)) for lon, lat, *_ in ln] for ln in lines]


def metres(a, b) -> float:
    (lon1, lat1), (lon2, lat2) = a, b
    k = 111_320.0
    return math.hypot((lon2 - lon1) * k * math.cos(math.radians((lat1 + lat2) / 2)), (lat2 - lat1) * k)


def sample_points(lines, spacing_m: float) -> list[tuple[float, float]]:
    pts = []
    for ln in lines:
        carry = 0.0
        for a, b in zip(ln, ln[1:]):
            d = metres(a, b)
            pos = spacing_m - carry
            while pos <= d:
                f = pos / d
                pts.append((a[0] + f * (b[0] - a[0]), a[1] + f * (b[1] - a[1])))
                pos += spacing_m
            carry = (carry + d) % spacing_m
    return pts


def jitter(pt, rng, m=3.0):
    lon, lat = pt
    return (lon + rng.gauss(0, m) / (111_320 * math.cos(math.radians(lat))), lat + rng.gauss(0, m) / 111_320)


def synth_window(scenario: str, rng: np.random.Generator) -> np.ndarray:
    """1 s of LINEAR acceleration (gravity removed) at 100 Hz; phone upright, so vertical = y."""
    n = int(RATE)
    t = np.arange(n) / RATE
    a = rng.normal(0, 0.25, (n, 3))                                     # road texture
    a[:, 1] += 0.15 * np.sin(2 * np.pi * rng.uniform(10, 16) * t)       # engine / body vibration
    t0 = rng.uniform(0.2, 0.5)
    if scenario == "bump":                                              # smooth rise and fall
        d, amp = rng.uniform(0.25, 0.4), rng.uniform(2.5, 4.5)
        m = (t >= t0) & (t < t0 + d)
        a[m, 1] += amp * np.sin(np.pi * (t[m] - t0) / d)
        m2 = (t >= t0 + d) & (t < t0 + 1.6 * d)
        a[m2, 1] -= 0.4 * amp * np.sin(np.pi * (t[m2] - t0 - d) / (0.6 * d))
        a[:, 2] += 0.3 * a[:, 1] * rng.uniform(-1, 1)
    elif scenario == "pothole":                                         # drop, then sharp impact
        drop, hit = rng.uniform(3, 6), rng.uniform(6, 12)
        m = (t >= t0) & (t < t0 + 0.06)
        a[m, 1] -= drop
        tt = t - (t0 + 0.06)
        m2 = tt >= 0
        a[m2, 1] += hit * np.exp(-tt[m2] / 0.08) * np.cos(2 * np.pi * 15 * tt[m2])
        a[m2, 0] += 0.4 * hit * np.exp(-tt[m2] / 0.06) * rng.uniform(-1, 1)
        a[m2, 2] += 0.4 * hit * np.exp(-tt[m2] / 0.06) * rng.uniform(-1, 1)
    return a


def maputo(args) -> list[dict]:
    model_info = inference.get_model_info()
    needs_gravity = bool(model_info.get("requires_gravity"))
    rng, nrng = random.Random(args.seed), np.random.default_rng(args.seed)
    pts = sample_points(load_lines(args.roads), args.spacing)
    if len(pts) < args.hotspots + 1:
        raise SystemExit("Not enough road length for this many hotspots; lower --spacing or --hotspots")
    hot_idx = set(rng.sample(range(len(pts)), args.hotspots))
    hotspots = [(pts[i], "pothole" if k % 2 == 0 else "bump") for k, i in enumerate(sorted(hot_idx))]
    normal_pts = [p for i, p in enumerate(pts) if i not in hot_idx]

    sessions = [(f"SIM-CHAPA-{v + 1:02d}", r + 1) for v in range(args.vehicles) for r in range(args.runs)]
    hot_events = len(hotspots) * len(sessions) * 3
    budget = max(args.max_events - hot_events, 0)
    keep = min(1.0, budget / max(len(normal_pts) * len(sessions), 1))

    now = datetime.now(timezone.utc).replace(microsecond=0)
    events, scen_pred = [], Counter()
    for s_i, (vehicle, run) in enumerate(sessions):
        session_id = f"sim-maputo-{vehicle.lower()}-run{run}"
        start = now - timedelta(hours=6 * (len(sessions) - s_i))
        plan = [(p, "normal") for p in normal_pts if rng.random() < keep]
        for (p, scen) in hotspots:  # each pass over a hotspot gives a few windows around it
            plan += [(p, scen), (p, scen), (p, "normal" if rng.random() < 0.5 else scen)]
        rng.shuffle(plan)
        for k, (p, scen) in enumerate(plan):
            sig = synth_window(scen, nrng)
            grav = dict(gravity_x=np.zeros(100), gravity_y=np.full(100, 9.81), gravity_z=np.zeros(100)) \
                if needs_gravity else {}
            pred = inference.predict_window(sig[:, 0], sig[:, 1], sig[:, 2], RATE, **grav)
            scen_pred[(scen, pred["class"])] += 1
            lon, lat = jitter(p, rng)
            events.append({
                "event_id": str(uuid.uuid5(NS, f"maputo:{args.seed}:{session_id}:{k}")),
                "data_origin": "synthetic",
                "source_dataset": None,
                "session_id": session_id,
                "timestamp": iso(start + timedelta(seconds=20 * k)),
                "latitude": round(lat, 6),
                "longitude": round(lon, 6),
                "reference_label": None,
                "prediction": pred,
                "model_version": model_info["model_version"],
                "speed_kmh": round(rng.uniform(15, 45), 1),
                "sampling_rate_hz": RATE,
                "window_start": None,
                "window_end": None,
                "vehicle_id": vehicle,
                "notes": (f"SIMULATED: generated vibration window (scenario: {scen}), scored by "
                          f"{model_info['model_version']}. Not a real observation."),
            })
    if len(events) > args.max_events:  # trim plain-road windows only, never hotspot passes
        normal_ids = [e["event_id"] for e in events if "scenario: normal" in e["notes"]]
        drop = set(rng.sample(normal_ids, min(len(normal_ids), len(events) - args.max_events)))
        events = [e for e in events if e["event_id"] not in drop]
    print(f"Road points: {len(pts)}; hotspots: {len(hotspots)}; sessions: {len(sessions)}; events: {len(events)}")
    print("Scenario -> model prediction:")
    for (scen, cls), n in sorted(scen_pred.items()):
        print(f"  {scen:8s} -> {cls:8s} {n}")
    print("Hotspot centres (lat, lon): " + "; ".join(f"{p[1]:.5f}, {p[0]:.5f} ({s})" for p, s in hotspots))
    return events


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("roadsens", help="replay held-out RoadSens-4M windows")
    a.add_argument("--sessions", type=int, default=3)
    a.add_argument("--session-ids", nargs="*")
    a.add_argument("--step", type=int, default=2, help="keep every Nth window (2 = no overlap)")
    a.add_argument("--max-events", type=int, default=200, help="the map loads at most 500 events in total")
    a.add_argument("--out", default="data/sample/demo_roadsens.json")
    b = sub.add_parser("maputo", help="simulated Maputo events along road lines")
    b.add_argument("--roads", required=True, help="GeoJSON with LineStrings (same file the admin imports)")
    b.add_argument("--max-events", type=int, default=250)
    b.add_argument("--spacing", type=float, default=80.0, help="metres between sampled road points")
    b.add_argument("--hotspots", type=int, default=4)
    b.add_argument("--vehicles", type=int, default=3)
    b.add_argument("--runs", type=int, default=2, help="drives per vehicle (each is one session)")
    b.add_argument("--seed", type=int, default=7)
    b.add_argument("--out", default="data/sample/demo_maputo.json")
    args = ap.parse_args()
    write(roadsens(args) if args.cmd == "roadsens" else maputo(args), args.out)


if __name__ == "__main__":
    main()
