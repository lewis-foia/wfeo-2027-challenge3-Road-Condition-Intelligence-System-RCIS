# RCIS: final-hours guide (Sat 12 Dec 2026)

**Written at 20:00 CAT.** Internal deadline 23:59 CAT · official deadline 23:59 UTC (01:59 CAT Sunday).
Members 1 and 4 work on the **report and video slides the whole time**. Members 2 and 3 do steps 1–5.

| Time (CAT) | What | Who |
|---|---|---|
| 20:00–20:15 | 1. Test the API, then 2. clean the database | M3 |
| 20:00–20:30 | 3. Commit the model | M2 |
| 20:30–21:00 | 4. Load the model on the server | M3 |
| 20:15–21:30 | 5. Load demo data | M2 + M3 + admin |
| 21:30 | **Stop all prototype work, whatever state it is in** | everyone |
| 21:30–22:30 | 7. Record scenes 4–5 | M1 + M3 |
| 22:30–23:30 | Edit video, export report PDF, upload to Zealous | M1 + M4 |

If you are late, skip step 6 first, then 5a–5b (segments). Never skip step 2.

Files you need (sent with this guide): `scripts/api_smoke_test.py`, `simulator/make_demo_events.py`
and the `.gitignore` change. Put them in your repo at those paths.

---

## 1. Test the API (5 min)

Run from the repo root. It only reads, unless you add `--write`.

```bash
python scripts/api_smoke_test.py --email viewer@gmail.com
```

It asks for the password. **Today it shows 4 FAIL** (model not loaded, fake Maputo events, wrong model
versions). The goal by 21:30 is all PASS. Run it again after every step below.

Optional, operator only, **run it before step 2** so its test event gets deleted there:

```bash
python scripts/api_smoke_test.py --email operator@gmail.com --write
```

It uploads one simulated event twice (the second must come back as `duplicate`) and one invalid event
(must be `rejected`). This proves the "nothing is stored twice" claim in the video.

Other ways to test: open https://rcis-api.onrender.com/api/v1/health in a browser, or the API docs at
https://rcis-api.onrender.com/api/v1/docs (the script is easier, because most endpoints need a login).

## 2. Clean the database (M3, 10 min) · never skip

Two events claim to be real Maputo recordings. We have none. In Supabase → SQL editor
(check the table name in the Table Editor; `events` is assumed):

```sql
select event_id, data_origin, source_dataset, vehicle_id, notes from events;

delete from events
where data_origin = 'local_recorded'
   or event_id = 'smoke-5'
   or vehicle_id in ('SIM-WEB', 'SMOKE-TEST');
```

If it fails with a foreign-key error, delete the matching rows in the linked table first.
**Test:** run step 1 again; "no local_recorded events" must PASS.

## 3. Commit the model (M2, 20 min)

Yes, `.gitignore` blocks it twice (`ml/models/*` and `*.joblib`). `CONTRIBUTING.md` §8 already
allows the exception. Add these two lines **after** the `*.joblib` block (order matters):

```gitignore
!ml/models/road_condition_model.joblib
!ml/models/road_condition_model.json
```

Then:

```bash
git checkout main
git pull
git checkout -b chore/commit-baseline-model
git add .gitignore ml/models/road_condition_model.joblib ml/models/road_condition_model.json
git diff --cached --stat
```

The last command must list exactly those 3 files (about 6 MB in total). Then:

```bash
git commit -m "chore(ml): commit baseline model rf-baseline-0.1 (D1)"
git push -u origin chore/commit-baseline-model
```

Merge it into `main` (pull request or directly, as you usually do).

**Test the model** (from the repo root, with `pip install -r requirements.txt` done):

```bash
python -c "from ml.src.inference import get_model_info; print(get_model_info())"
pytest tests/test_ml.py -v
python -m ml.src.evaluate
```

- The first prints `model_version: rf-baseline-0.1`.
- In pytest, the inference tests now run instead of being skipped.
- The evaluation prints macro-F1 ≈ 0.45 again.

For full proof, clone the repo into a new folder and run the first command there.

## 4. Load the model on the server (M3, 30 min)

The backend is deployed from a different repo, so it needs its own copy:

1. Copy these into the backend repo, at the same paths:
   - `ml/__init__.py`
   - `ml/src/__init__.py`, `ml/src/inference.py`, `ml/src/features.py`
   - `ml/models/road_condition_model.joblib` and `ml/models/road_condition_model.json`
   `inference.py` finds the model relative to the folder that contains `ml/`.
2. **Pin scikit-learn** in the backend requirements to the exact `sklearn_version` written in
   `road_condition_model.json`. A different version may refuse to load the file.
3. On Render, set `MODEL_PATH=ml/models/road_condition_model.joblib` and redeploy.
4. **Test:** run step 1; "health status is ok" and "model is loaded" must PASS.
   If not, check the Render logs for "Model artefact not found" or an unpickling error.

If this isn't done by 21:00, stop. Steps 5 and 7 don't depend on it, because the demo files
already contain the model's predictions.

## 5. Load demo data (M2 generates, admin and operator import, ~1 h)

### 5a. Maputo roads file (anyone, 10 min)
Open https://overpass-turbo.eu, paste this, click **Run**, then **Export → GeoJSON → download**,
and save it as `maputo_roads.geojson`:

```text
[out:json][timeout:60];
way["highway"]["name"~"Mondlane|24 de Julho|Lenine|Nyerere|Acordos de Lusaka"](-25.99,32.55,-25.94,32.61);
out geom;
```

Check that the main avenues appear on its map. I couldn't run this query myself.

### 5b. Import the roads (admin, 5 min)
Dashboard → **Administration → Import road segments** → choose the file. As the source, write
`© OpenStreetMap contributors (ODbL), Overpass export, 12 Dec 2026`.

### 5c. Generate the events (M2, 10 min)
Run from the repo root, with the model and dataset on your machine:

```bash
python -m simulator.make_demo_events roadsens --sessions 3
python -m simulator.make_demo_events maputo --roads maputo_roads.geojson
python -m simulator.make_demo_events maputo --roads maputo_roads.geojson --max-events 5 --hotspots 1 --vehicles 1 --runs 1 --seed 99 --out data/sample/demo_duplicates.json
```

- **roadsens:** windows from 3 drives the model never saw, at their real Bangladesh coordinates. Each has the real label beside the model's prediction. The timestamp is the replay time, and the notes say so (decision D2, option b).
- **maputo:** simulated vibration windows along the roads file, from 3 vehicles × 2 drives, with a few simulated bump and pothole spots. **The real model scores every window**; we only choose where the simulated bumps are.
- **duplicates:** a few events for the video's duplicate moment. Keep this file for scene 5 and don't import it now.

Each command prints how the model classified things. If few windows at the bump or pothole spots come out as bump or pothole, re-run `maputo` with `--hotspots 6` or another `--seed`.

### 5d. Import the events (operator, 5 min)
Dashboard → **Offline queue & sync → Queue events from a JSON file**. Import
`data/sample/demo_roadsens.json`, then `data/sample/demo_maputo.json`. They upload by themselves.

### 5e. Test
- Run step 1: "enough events" and "road segments imported" must PASS.
- On the dashboard, check "Priority for inspection" is above 0 and "Go to data: Bangladesh" shows many events.
- The server's priority rule is at least 3 predicted anomalies, from 2 or more drives, making up at least 30% of a segment's events.
- If priority stays at 0, re-run 5c with `--hotspots 6 --runs 3` and import again. The same seed gives the same event IDs, so nothing is stored twice.

## 6. Small dashboard fixes (M3, only if done before 21:30)

1. **Show duplicates.** The sync code counts `created` and `duplicate` together as "confirmed". Count them separately and change the message:
   - EN: "{c} new, {d} duplicates (not stored twice), {r} rejected."
   - PT: "{c} novos, {d} duplicados (não guardados duas vezes), {r} rejeitados."
2. **Hide map layers with no data source** (Traffic, Street-level imagery, Air quality), and the NASA fire layer.

**Test:** import `demo_duplicates.json` → it says "N new". Import it again → "0 new, N duplicates".

Without fix 1, scene 5 shows instead that the event count on the dashboard **does not go up** after the second import.

## 7. Record (21:30–22:30)

Follow the shot list from the review:
- **Before:** open the health URL 2 minutes before (first load can take about 20 seconds). Use Chrome in guest mode at 1920×1080 and 125% zoom, and sign in as operator.
- **Scene 4:** Maputo markers → a simulated event's prediction and score → Bangladesh, one event where the label and prediction disagree → a priority segment → fleet panel.
- **Scene 5:** "Simulate connectivity loss" → queue 5 events → untick → they sync → import `demo_duplicates.json` twice.
- **If step 5 failed:** film only what works and cut the segment-ranking sentence. Never mock the UI.

## Docs checklist (M1 and M4, in parallel all evening)

- README:
  - add a "Live demo" section: dashboard URL, API docs URL (`/api/v1/docs`), the **viewer** login for judges, "first load may take a minute" and a link to the backend code;
  - delete the empty `rcis-backend-deploy` file;
  - change "Development in progress".
- Report:
  - fill the `[PENDING]` tags;
  - add the technical design and architecture diagram (**a required output**);
  - take new screenshots after step 5.
- Video:
  - scene 3's "99.6% vs 0.23": M2 commits the result to `ml/reports/`, or cut the line;
  - `[X]` ≈ USD 143 per installed unit, `[Y]` ≈ USD 264 per unit over 3 years.
- Never give judges the operator password.
