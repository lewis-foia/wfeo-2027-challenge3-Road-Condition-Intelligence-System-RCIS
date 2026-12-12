"""Quick checks against the RCIS API. Read-only unless you pass --write.

Run from the repository root (Python 3.9+, standard library only):

    python scripts/api_smoke_test.py                                   # health only, no login
    python scripts/api_smoke_test.py --email viewer@gmail.com          # + login, data and role checks
    python scripts/api_smoke_test.py --email operator@gmail.com --write

--write (operator or admin only) stores ONE synthetic event, sends it again to prove
it is not stored twice, and sends one invalid event that must be rejected. It prints
the event_id to delete afterwards.

The password is asked for interactively, or read from the RCIS_PASSWORD variable.
RCIS_API overrides the base URL (default: the Render deployment).
"""

from __future__ import annotations

import argparse
import getpass
import json
import os
import sys
import time
import urllib.error
import urllib.request
import uuid
from collections import Counter
from datetime import datetime, timezone

API = os.getenv("RCIS_API", "https://rcis-api.onrender.com/api/v1").rstrip("/")
FAILS: list[str] = []


def call(method: str, path: str, body=None, token: str | None = None, timeout: int = 90):
    headers = {"Content-Type": "application/json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    data = None if body is None else json.dumps(body).encode()
    req = urllib.request.Request(API + path, data=data, method=method, headers=headers)
    start = time.time()
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            raw, code = r.read(), r.status
    except urllib.error.HTTPError as e:
        raw, code = e.read(), e.code
    try:
        payload = json.loads(raw)
    except ValueError:
        payload = raw.decode(errors="replace")
    return code, payload, time.time() - start


def check(name: str, ok: bool, detail: str = "", warn_only: bool = False) -> bool:
    tag = "PASS" if ok else ("WARN" if warn_only else "FAIL")
    print(f"[{tag}] {name}" + (f": {detail}" if detail else ""))
    if not ok and not warn_only:
        FAILS.append(name)
    return ok


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--email", help="account to sign in with (skip to test /health only)")
    ap.add_argument("--write", action="store_true", help="also test batch upload and duplicates (stores 1 event)")
    args = ap.parse_args()
    print(f"API: {API}\n")

    # 1. Health (first call may take ~20-60 s while Render wakes up)
    code, h, secs = call("GET", "/health")
    check("health responds", code == 200, f"HTTP {code} in {secs:.1f} s")
    model_version = h.get("model_version") if isinstance(h, dict) else None
    check("health status is ok", isinstance(h, dict) and h.get("status") == "ok", json.dumps(h))
    check("model is loaded", model_version not in (None, "unavailable"), f"model_version={model_version}")
    check("database connected", isinstance(h, dict) and h.get("database") == "connected")
    if not args.email:
        return finish()

    # 2. Login
    password = os.getenv("RCIS_PASSWORD") or getpass.getpass(f"Password for {args.email}: ")
    code, tok, _ = call("POST", "/auth/login", {"email": args.email, "password": password})
    if not check("login", code == 200, f"HTTP {code}"):
        return finish()
    token, role = tok["access_token"], tok["user"]["role"]
    print(f"       signed in as {args.email} (role: {role})")

    # 3. Data checks
    code, ev, _ = call("GET", "/events?limit=500", token=token)
    check("GET /events", code == 200, f"HTTP {code}")
    items = ev.get("items", []) if isinstance(ev, dict) else []
    total = ev.get("total", 0) if isinstance(ev, dict) else 0
    by_origin = Counter(e["data_origin"] for e in items)
    print(f"       {total} events in database; first {len(items)} by origin: {dict(by_origin)}")
    check("enough events for the demo (>= 100)", total >= 100, f"{total} events", warn_only=True)
    local = [e["event_id"] for e in items if e["data_origin"] == "local_recorded"]
    check("no local_recorded events (we have no Maputo recordings)", not local, ", ".join(local))
    stale = [e["event_id"] for e in items
             if e.get("prediction") and model_version and e.get("model_version") != model_version]
    check("predictions come from the deployed model version", not stale,
          f"{len(stale)} events with another model_version, e.g. {stale[:3]}")
    no_pred = sum(1 for e in items if e["data_origin"] == "synthetic" and not e.get("prediction"))
    check("simulated events carry a model prediction", no_pred == 0,
          f"{no_pred} simulated events without prediction", warn_only=True)
    ext = [e for e in items if e["data_origin"] == "external_recorded" and e.get("prediction")]
    if ext:
        agree = sum(1 for e in ext if e.get("reference_label") == e["prediction"]["class"])
        print(f"       external events: {len(ext)}, prediction == reference label in {agree}")

    code, seg, _ = call("GET", "/segments", token=token)
    n_seg = seg.get("total", 0) if isinstance(seg, dict) else 0
    check("road segments imported", code == 200 and n_seg > 0, f"{n_seg} segments", warn_only=True)
    code, veh, _ = call("GET", "/vehicles", token=token)
    check("GET /vehicles", code == 200, f"{len(veh.get('items', [])) if isinstance(veh, dict) else 0} vehicles")
    code, _, _ = call("GET", "/events/this-id-does-not-exist", token=token)
    check("unknown event returns 404", code == 404, f"HTTP {code}")

    # 4. Role checks (an empty batch stores nothing)
    code, _, _ = call("POST", "/events/batch", {"events": []}, token=token)
    can_write = role in ("operator", "admin")
    check(f"{role} {'can' if can_write else 'cannot'} send events",
          code == (200 if can_write else 403), f"HTTP {code}")
    code, _, _ = call("GET", "/users", token=token)
    check(f"{role} {'can' if role == 'admin' else 'cannot'} list users",
          code == (200 if role == "admin" else 403), f"HTTP {code}")
    code, _, _ = call("POST", "/events/batch", {"events": []})
    check("no token: sending is refused", code == 401, f"HTTP {code}")

    # 5. Optional write test: idempotency and validation
    if args.write:
        if not can_write:
            check("--write needs an operator or admin account", False)
            return finish()
        now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        good_id, bad_id = str(uuid.uuid4()), str(uuid.uuid4())
        event = {"event_id": good_id, "data_origin": "synthetic", "source_dataset": None,
                 "session_id": "api-smoke-test", "timestamp": now,
                 "latitude": -25.9660, "longitude": 32.5830, "reference_label": None,
                 "prediction": None, "model_version": None, "vehicle_id": "SMOKE-TEST",
                 "notes": "API smoke test event; safe to delete"}
        code, r1, _ = call("POST", "/events/batch", {"events": [event]}, token=token)
        s1 = r1.get("results", [{}])[0].get("status") if isinstance(r1, dict) else None
        check("first upload is created", code == 200 and s1 == "created", json.dumps(r1))
        code, r2, _ = call("POST", "/events/batch", {"events": [event]}, token=token)
        s2 = r2.get("results", [{}])[0].get("status") if isinstance(r2, dict) else None
        check("same event again is a duplicate, not stored twice",
              code == 200 and s2 == "duplicate" and r2.get("accepted") == 0, json.dumps(r2))
        code, _, _ = call("GET", f"/events/{good_id}", token=token)
        check("stored event can be read back", code == 200, f"HTTP {code}")
        bad = {**event, "event_id": bad_id, "data_origin": "made_up_origin"}
        code, r3, _ = call("POST", "/events/batch", {"events": [bad]}, token=token)
        s3 = r3.get("results", [{}])[0] if isinstance(r3, dict) else {}
        check("invalid event is rejected with a reason",
              s3.get("status") == "rejected" and bool(s3.get("reason")), json.dumps(r3))
        code, _, _ = call("GET", f"/events/{bad_id}", token=token)
        check("rejected event was not stored", code == 404, f"HTTP {code}")
        print(f"\n       Delete the test event afterwards: event_id = '{good_id}'"
              f" (and '{bad_id}' if the last check failed)")
    return finish()


def finish() -> int:
    print("\nAll checks passed." if not FAILS else f"\n{len(FAILS)} check(s) failed: {FAILS}")
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
