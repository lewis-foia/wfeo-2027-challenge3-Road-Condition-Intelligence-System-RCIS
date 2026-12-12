# RCIS Demo Video — Member 4 Segment (3:40–5:00)

Owner of this segment's content: **Member 4**. Narrator/editor: **Member 1**.
Language: **English**. Total video must be **≤ 5:00**. This segment closes the video (last 1:20).
Narration pace target ≈ 150 words/minute; on-screen text should mirror the spoken key numbers.

---

## Segment A — 3:40–4:25 (≈45 s): Proposed embedded unit, BOM and maintenance

**On-screen title:** `Low-cost embedded unit (proposed for a future pilot)`

**Visuals / b-roll:**
- Split diagram of the node: MCU + IMU + LTE/GNSS modem + antennas + 5 V regulator + protection + IP65 case.
- Pull in the BOM summary table from `docs/feasibility_study.md` §7.2 (Low / Base / High).
- Simple cost cascade graphic: Components → Landed (shipping, duty, VAT) → Installed.
- Quarterly maintenance checklist card.

**On-screen key text (change as spoken):**
- `ESP32-S3 · ICM-20948 IMU · SIM7600E LTE+GNSS · IP65 case`
- `Components ≈ $60–119  →  Installed ≈ $112–200 / vehicle`
- `3-yr TCO ≈ $194–336 / vehicle (≈ $5–9 / month)`
- `Quarterly maintenance · ~8%/yr replacement`

**Voice-over:**
> "RCIS is software today. For a future pilot we specify a small in-vehicle node: an ESP32
> microcontroller, a nine-axis IMU, an LTE modem with GPS, antennas, a five-volt regulator, protection,
> and a sealed IP65 case — every part priced from a dated, linked supplier. Components cost about sixty
> to a hundred and nineteen dollars; with shipping, duty, VAT and assembly, installed cost is roughly a
> hundred and twelve to two hundred dollars per vehicle. Over three years, including data, maintenance
> and hosting, that is a hundred and ninety-four to three hundred and thirty-six dollars — about five
> to nine dollars a month. The modem and import duty dominate the cost, not the sensors. Maintenance is
> quarterly: clean, check the mount and antenna, verify the clock and GPS fix, and budget about eight
> percent replacement per year."

*(If short on time, drop the final maintenance sentence and keep the checklist on screen.)*

---

## Segment B — 4:25–5:00 (≈35 s): Measurable indicators, limitations, future Maputo pilot

**On-screen title:** `What we measure, what we do not claim`

**Visuals / b-roll:**
- Three indicator cards: inspection-trip efficiency, event coverage per km, cost per monitored vehicle.
- Limitations card (honest framing).
- Simple four-step pilot roadmap graphic.

**On-screen key text:**
- `Pilot targets: inspection-trip efficiency · coverage/km · cost per monitored vehicle`
- `Trained on Bangladesh data only · prediction ≠ confirmed defect · not validated in Maputo`
- `Next: small pilot · known ground truth · session-level re-evaluation`

**Voice-over:**
> "What would we measure? Inspection-trip efficiency, event coverage per kilometre, and cost per
> monitored vehicle — targets for a pilot, not claimed results. What we do not claim: RCIS is trained on
> Bangladesh data only; a prediction is a prioritisation signal, not a confirmed defect, and it is not
> validated on Maputo roads. The next step is a small, honest pilot: a few vehicles, known defects as
> ground truth, a model re-evaluated by session, and real intermittent links. If it works there, it
> scales cheaply — the unit is low-cost and the platform is simple."

---

## Production notes (Member 1)

- Keep the spoken numbers identical to the on-screen numbers and to `docs/feasibility_study.md`.
- Do **not** say or imply the system is validated in Mozambique, or that costs/repairs were reduced.
- Do **not** use the "78% unpaved" or "USD 22–28" figures; use 72.5% and the sourced BOM range.
- If the video must show a URL, use the deployed dashboard/API links from Member 1/Member 3 (not localhost).
- Ensure OpenStreetMap attribution is visible in any dashboard shot.
- Final frame: project name, one-line value proposition, and a visible end within 5:00.
