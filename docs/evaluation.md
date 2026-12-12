# Evaluation

Every number in this file comes from `eval/results/`, written by `make eval` (E1, E3, E4, E5) and
`ml/evaluate.py` (E2). Nothing is typed by hand. Until the field rides are done, results are
`TODO(result)`.

When the database has no real rides, `make eval` runs on SYNTHETIC demo data to check the code end
to end. Those files say `data_source=synthetic` in every row and carry a SYNTHETIC watermark on
every chart. They are never quoted here; a test (`tests/test_docs_guard.py`) fails if they are.

## Test route

TODO(owner): the route (5–10 km, Chennai, arterial + residential + one divided stretch), drawn on a
map, with its length in km. Potholes on it are measured on foot first and logged in
`eval/field_log.csv` ([how](field-log-howto.md)).

## Protocols

| ID | Question | Method | Output |
|---|---|---|---|
| E1 | Does the phone find the jolts? | Pillion taps MARK at each pothole. A jolt and a tap match within ±1.5 s, one to one. Precision, recall, F1 per ride and overall. Day vs night; per phone model | `e1_bumps.csv` |
| E2 | Does the camera model label correctly? | YOLO11n on the RDD2022 India validation split (15 % of India/train, seed 42) and on owner-labelled Chennai frames split by day / night / rain. Road-AI's model is scored on potholes only, as the previous baseline | `e2_vision.csv` |
| E3 | Does the map match the road? | A logged pothole is found if a confirmed hazard lies within 15 m. Recall over logged potholes; precision over confirmed hazards inside the surveyed stretch; median position error | `e3_map.csv` |
| E4 | Are warnings early enough? | Every ride and control ride passing a confirmed hazard (within 15 m, same direction) is replayed through the warning code. Warned or not, distance and seconds before the hazard, by speed band (30 / 40 / 50 km/h). A false warning is one for a hazard the rider then did not pass; reported per km ridden | `e4_warn.csv`, `e4_lead_time.png` |
| E5 | Do warned riders slow down? | Alternate `ride` and `ride_control` runs on the same route (at least 3 each, same rider, similar time of day). Per ride and hazard: speed 100–150 m before minus speed over the last 30 m. Per hazard: mean drop with warnings minus without. Mean of paired differences with a bootstrap 95 % CI (10,000 resamples, seed 42); N stated | `e5_ab.csv`, `e5_approach.png` |

Calibration (not an evaluation): `bumpahead calibrate --session ID` on the first pillion ride
chooses `A_MIN` and `K_MAD`. E1 is then reported on the other rides, so the thresholds are not
tested on the ride they were tuned on.

## Results

### E1 — bump detection

| Rides | Phone models | Day / night | Precision | Recall | F1 |
|---|---|---|---|---|---|
| TODO(result) | TODO(result) | TODO(result) | TODO(result) | TODO(result) | TODO(result) |

### E2 — camera model

| Model | Split | Class | mAP50 | mAP50-95 |
|---|---|---|---|---|
| BumpAhead YOLO11n | RDD2022 India val | pothole / crack / all | TODO(result) | TODO(result) |
| BumpAhead YOLO11n | Chennai day / night / rain | pothole / crack | TODO(result) | TODO(result) |
| Previous baseline (Road-AI) | same splits | pothole only | TODO(result) | TODO(result) |

### E3 — map against the field log

Logged potholes TODO(result); found TODO(result); median position error TODO(result) m; precision
inside the surveyed stretch TODO(result).

### E4 — warning timing

Passes TODO(result); warned TODO(result); median lead time TODO(result) s; shortest TODO(result) s.
By speed band (30 / 40 / 50 km/h): TODO(result). False warnings per km: TODO(result).

### E5 — behaviour (A/B)

Paired hazards N = TODO(result) from TODO(result) rides. Mean extra speed drop with warnings:
TODO(result) km/h, 95 % CI TODO(result).

## Where it fails

Fill each line with the measured number or "not tested".

| Condition | What happens | Measured |
|---|---|---|
| Below 8 km/h | Nothing detected or warned (by design) | TODO(result): share of logged potholes passed below 8 km/h |
| GPS under flyovers, narrow streets | Hazard position off by several metres; no side hint above 8 m accuracy | TODO(result) from E3 |
| Loose mount | False jolts | TODO(result) from E1 false positives |
| Speed breaker vs pothole | Same jolt; only the camera separates them | TODO(result) |
| First rider | No warning until a second ride confirms | By design |
| Rain | | TODO(result) or "not tested in rain" |
| Night (camera) | Labels degrade in the dark | TODO(result) from E2 night split |
| Rural roads | | Not tested |
| Scale | | TODO(result) riders, TODO(result) phones, one route |
