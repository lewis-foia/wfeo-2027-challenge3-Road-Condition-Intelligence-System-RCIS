# RCIS JSON API Contract
## Version 1.0 | Freeze target: Wednesday, 9 December 2026, 00:00 CAT

This is the shared contract for the frontend, backend, ML and simulator branches. Implementations must follow these field names and meanings. Changes must be agreed and reflected by all consumers.

## 1. Conventions

- Base path: `/api/v1`
- Content type: `application/json`
- Timestamps: ISO 8601 UTC, ending in `Z`, e.g. `2026-12-08T18:30:00Z`.
- Coordinates: WGS84 decimal degrees. Use `null` when unavailable.
- IDs: UUID strings are recommended for `event_id`; `session_id` identifies the source recording or simulation session.
- Unknown values: use JSON `null`, not empty strings, invented values or zero.
- Acceleration: use `m/s²` unless source metadata specifies another unit. Document any conversion.
- Batch ingestion is idempotent: repeating an `event_id` must not create a duplicate.

## 2. Event object

### Required fields

| Field | Type | Required | Meaning |
|---|---|---:|---|
| `event_id` | string | Yes | Unique identifier for this event/window |
| `data_origin` | enum string | Yes | `external_recorded`, `local_recorded` or `synthetic` |
| `source_dataset` | string or null | Yes | Dataset name/version for external records; `null` for synthetic data |
| `session_id` | string | Yes | Original recording or simulation session |
| `timestamp` | string | Yes | Event/window timestamp in ISO 8601 UTC |
| `latitude` | number or null | Yes | WGS84 latitude |
| `longitude` | number or null | Yes | WGS84 longitude |
| `reference_label` | string or null | Yes | Dataset annotation/ground truth; `null` if unavailable |
| `prediction` | object or null | Yes | Model output; `null` if inference has not run |
| `model_version` | string or null | Yes | Model version; `null` if no model prediction exists |

### Optional fields

| Field | Type | Meaning |
|---|---|---|
| `speed_kmh` | number or null | Vehicle speed at/near the event |
| `sampling_rate_hz` | number or null | Actual or documented sampling frequency |
| `window_start` | string or null | Sensor-window start, ISO 8601 UTC |
| `window_end` | string or null | Sensor-window end, ISO 8601 UTC |
| `vehicle_id` | string or null | Pseudonymous vehicle identifier |
| `notes` | string or null | Short, non-sensitive context |

### Allowed values

`data_origin`:
- `external_recorded`: recorded by an external dataset collector, outside Mozambique.
- `local_recorded`: genuinely recorded in Mozambique by the project or a local pilot.
- `synthetic`: generated for simulation/demo purposes.

Initial `reference_label` values, subject to the actual source dataset's label mapping:
- `normal`
- `bump`
- `pothole`
- `rough_surface`
- `unknown`

Do not force source labels into these values until their meanings have been inspected. Preserve original labels in dataset-specific annotations where necessary.

### Prediction object

```json
{
  "class": "pothole",
  "score": 0.87,
  "class_scores": {
    "normal": 0.04,
    "bump": 0.09,
    "pothole": 0.87
  }
}
```

`class` is the predicted class. `score` is the model score for that class, between 0 and 1 where supported. `class_scores` is optional and should only be included if the model exposes comparable per-class scores. A score is not automatically a calibrated probability that a real pothole exists.

## 3. Batch ingestion

### `POST /api/v1/events/batch`

Request:

```json
{
  "events": [
    {
      "event_id": "7d9f0b6e-4d6c-4c86-ae88-10f1d5d2b001",
      "data_origin": "external_recorded",
      "source_dataset": "RoadSens-4M",
      "session_id": "session_001",
      "timestamp": "2026-12-08T18:30:00Z",
      "latitude": 23.7245,
      "longitude": 90.3972,
      "reference_label": "pothole",
      "prediction": {
        "class": "pothole",
        "score": 0.87
      },
      "model_version": "rf-baseline-0.1",
      "speed_kmh": 32.5,
      "sampling_rate_hz": 100
    }
  ]
}
```

Success response, `200 OK`:

```json
{
  "accepted": 1,
  "duplicates": 0,
  "rejected": 0,
  "results": [
    {
      "event_id": "7d9f0b6e-4d6c-4c86-ae88-10f1d5d2b001",
      "status": "created"
    }
  ]
}
```

For a repeated `event_id`, return status `duplicate` and do not create a second record. A batch may contain both created and duplicate events. Invalid individual records must be reported with a reason, not silently discarded.

## 4. Retrieve events

### `GET /api/v1/events`

Initial query parameters:

| Parameter | Type | Meaning |
|---|---|---|
| `data_origin` | string | Filter by provenance |
| `prediction_class` | string | Filter by predicted class |
| `session_id` | string | Filter by source session |
| `limit` | integer | Maximum records; default 100, maximum 500 |
| `offset` | integer | Pagination offset; default 0 |

Success response, `200 OK`:

```json
{
  "items": [
    {
      "event_id": "7d9f0b6e-4d6c-4c86-ae88-10f1d5d2b001",
      "data_origin": "external_recorded",
      "source_dataset": "RoadSens-4M",
      "session_id": "session_001",
      "timestamp": "2026-12-08T18:30:00Z",
      "latitude": 23.7245,
      "longitude": 90.3972,
      "reference_label": "pothole",
      "prediction": {
        "class": "pothole",
        "score": 0.87
      },
      "model_version": "rf-baseline-0.1"
    }
  ],
  "total": 1,
  "limit": 100,
  "offset": 0
}
```

### `GET /api/v1/events/{event_id}`

Returns one event using the same event-object schema, or `404 Not Found`.

## 5. Health endpoint

### `GET /api/v1/health`

Success response:

```json
{
  "status": "ok",
  "api_version": "1",
  "model_version": "rf-baseline-0.1",
  "database": "connected"
}
```

If the model or database is unavailable, report the component as unavailable. Do not conceal a failed dependency behind a successful health status.

## 6. Validation and error response

Use standard HTTP status codes: `200` processed; `201` optional for single-event creation; `400` malformed request; `404` missing event; `422` validation failure; `500` unexpected server error.

Example:

```json
{
  "detail": "Validation error",
  "errors": [
    {
      "field": "timestamp",
      "message": "Must be an ISO 8601 UTC timestamp"
    }
  ]
}
```

Do not return stack traces, secrets, database credentials or internal file paths.

## 7. Provenance and ML rules

1. `reference_label` is ground-truth/evaluation metadata. **Never include it in the feature vector passed to the model.**
2. The model prediction must be generated from sensor-derived features, not copied from `reference_label`.
3. `external_recorded` events retain the actual dataset name and original session ID. Their coordinates remain in the dataset's original geography.
4. `local_recorded` is permitted only for data genuinely recorded in Mozambique.
5. `synthetic` events must have `source_dataset: null`. Identify the generator in `notes` if useful. Mark them visibly as simulated in the dashboard.
6. A synthetic event may be passed through the model. Its prediction remains a model prediction, while its input origin remains `synthetic`.
7. Never display external Bangladesh or Ireland coordinates as Maputo observations.
8. A prediction is not a verified road defect. Display the reference label and prediction separately.
9. Do not infer `pothole` from an acceleration peak without a model or verified annotation.

## 8. Ownership and acceptance criteria

**Owner:** Member 3, Backend / Offline Sync / Integration.  
**Consumers:** Member 1 (frontend), Member 2 (ML), Member 4 (report and feasibility).

Accepted when:
- The sample batch request validates in FastAPI.
- A valid event is persisted and returned by `GET /api/v1/events`.
- Replaying the same `event_id` does not create a duplicate.
- `reference_label` is stored separately from prediction and excluded from ML features.
- `data_origin` and `source_dataset` appear in API responses and the dashboard.
- `null` coordinates are handled without fabricated map pins.
- Frontend and simulator use the same field names and enum values.

Any change after the freeze requires a written decision, an update to this document and coordinated changes across all consuming branches.
