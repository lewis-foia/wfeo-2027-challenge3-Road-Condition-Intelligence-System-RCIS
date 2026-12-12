# RCIS: Road Condition Intelligence System

**WFEO Hackathon 2027 · Challenge 3: Smart, Digital and Data-Driven Transport**
**Team:** Way2Data · Leandro Tito Manjate, Lewis Foia, Laivo Casaco, Wilson Jarawani, Belvina Luísa
**Tagline:** Everyday vehicles. Smarter road decisions.

## The problem

In Greater Maputo, about a third of all trips are made by *chapa*, the informal minibuses (JICA master
plan, 2014 estimate). They run on a road network under pressure:

- **72.5%** of Mozambique's ~31,000 km classified road network is unpaved (Ministry of Transport and Logistics, April 2026).
- In January 2026, floods damaged nearly **5,000 km** of roads across nine provinces (UN, January 2026).

Road authorities need to know where surfaces are failing, and inspecting every kilometre by hand is slow
and costly. Connectivity is uneven too: only **10.8%** of households have internet access (INE, IDS
2022–23). A solution that needs a permanent connection would leave much of the country behind.

## Our solution

RCIS turns vehicles that already drive the network every day into low-cost road sensors.

1. **Sense:** a small unit fixed to the vehicle's chassis records vibration (100 times per second) and GPS.
2. **Classify:** a machine-learning model classifies each second of driving as normal road, bump or
   pothole.
3. **Queue offline:** events wait on the device when the signal drops. Nothing is lost.
4. **Sync:** when the connection returns, events upload in batches. Each event has a unique ID, so a
   re-sent batch is never stored twice.
5. **Rank:** a map groups observations by road segment. A segment becomes a *priority for inspection*
   only after repeated detections from different drives, because a single second of vibration is noisy.

## What we built and tested

We built a **working software prototype** of the whole chain, not a simulation of it:

- **Model:** trained on RoadSens-4M, a public dataset of 102 drives recorded in Rajshahi, Bangladesh
  (CC BY 4.0). It uses 1-second windows and time and frequency features with a Random Forest.
- **Test:** the model is scored only on **22 drives it has never seen**. It reaches a macro-F1 of
  **0.45**, and when it flags a pothole it is right about twice as often as chance (precision 0.37 vs a
  0.18 base rate). That is modest, but measured honestly. Tests that mix moments from the same drive look
  far better and would not hold on new roads.
- **Running system:** a FastAPI backend with a PostgreSQL database, and a Leaflet/OpenStreetMap dashboard
  with three user roles, in English and Portuguese, usable on a phone. It shows the offline queue and
  batch sync working live.
- **Honest labelling:** every event is tagged with its origin. Bangladesh recordings stay in Bangladesh
  on the map; Maputo examples are marked **SIMULATED**; the model's prediction is shown next to the
  reference label and is never presented as a confirmed defect.

## Feasibility and cost

The proposed vehicle unit (not yet built or field-tested) uses widely available parts:
- an ESP32-S3 microcontroller;
- a motion sensor (IMU) sampling at 100 Hz or more;
- GNSS (satellite positioning);
- an LTE modem with an on-board buffer;
- a sealed enclosure on regulated vehicle power.

From a sourced, dated bill of materials, it costs about **USD 143 per installed unit** (range USD
112–200). Including connectivity, hosting and maintenance, the 3-year total cost is about **USD 264 per
vehicle**, roughly **USD 7 per vehicle per month**. A 50-vehicle, 3-year pilot costs about USD 14,300
(≈ MZN 914,000). Maintenance visits check the mount and its orientation, power, SIM, firmware and any
queued events.

## Potential impact

- **For road authorities:** a continuously updated, ranked list of road segments to inspect, from
  vehicles that are already on the road. No dedicated survey fleet is needed.
- **For passengers and operators:** better-targeted repairs on the routes chapa passengers depend on.
- **Inclusive by design:** works offline, low cost per vehicle, Portuguese interface, phone-friendly,
  and no personal data (vehicles are pseudonymous).
- **Scalable:** adding a vehicle adds coverage, not infrastructure. The same system works for any
  fleet: buses, chapas, delivery vehicles or municipal cars.

These are **hypotheses to test in a pilot**, not measured outcomes.

**SDGs.**
- **SDG 9:** resilient, data-driven infrastructure maintenance.
- **SDG 11:** helping maintain the roads that public-transport passengers depend on.

## Next step

A pilot with a Maputo fleet, recording precisely timed road events (a dash-cam plus an annotation
button) to train and validate a local model. The current model learned from Bangladesh, so we make **no
claim about accuracy on Maputo roads** until that pilot is done.

## Links

- Source code, full technical report and feasibility study:
  https://github.com/lewis-foia/wfeo-2027-challenge3-Road-Condition-Intelligence-System-RCIS
  (`submission/final_report/final_report.md` and `docs/feasibility_study.md`)
- Live dashboard: https://rcis-frontend.wilsonjarawani469.workers.dev/ (login required; shown in the video)
- Data: RoadSens-4M, Khandakar *et al.*, Figshare, doi:10.6084/m9.figshare.30341143.v3, CC BY 4.0.
  Map data © OpenStreetMap contributors.
