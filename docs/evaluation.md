# Evaluation

Every number in this file comes from `eval/results/`, written by `make eval` (E1, E3, E4, E5,
data cost, trial summary) and
`ml/evaluate.py` (E2). Nothing is typed by hand. A result that the rides could not produce is
marked **not tested**, with the reason; no number is given for it (D21).

When the database has no real rides, `make eval` runs on SYNTHETIC demo data to check the code end
to end. Those files say `data_source=synthetic` in every row and carry a SYNTHETIC watermark on
every chart. They are never quoted here; a test (`tests/test_docs_guard.py`) fails if they are.

**Split by vehicle.** Each session records the vehicle picked on the ride start screen
(`two_wheeler`, `car` or `bicycle`). `make eval` runs every evaluation once per vehicle type, on a
copy of the database that holds only that vehicle's sessions, with the hazard map rebuilt from
them. Every CSV row has a `vehicle_type` column; charts for a vehicle other than a two-wheeler get
its name in the file name (`e4_lead_time_car.png`). Car results are labelled **car proxy**:
the thresholds were set for a handlebar mount and a car damps jolts. Ride 1 predates the picker
and was on a two-wheeler, so old sessions default to `two_wheeler`.

## Test route

Planned: one fixed 5–10 km route (arterial, residential and one divided stretch), ridden several
times, with its potholes measured on foot first and logged in `eval/field_log.csv`
([how](field-log-howto.md)).

Done: two different routes in west Chennai, 5.875 km (17 Dec) and 4.532 km (19 Dec), close to each
other but overlapping by only a few metres. No potholes were measured on foot. The routes are not
drawn here: the bump positions would show where the rides started and ended.

## Protocols

| ID | Question | Method | Output |
|---|---|---|---|
| E1 | Does the phone find the jolts? | Pillion taps a marker button at each hazard: POTHOLE, SPEED BREAKER or OTHER. A jolt and a tap match within ±1.5 s, one to one. Precision, recall, F1 per ride and overall. Per type: recall, and the share of all detections that matched each type or no tap ("unmarked"); for a pothole target, the speed-breaker, other and unmarked shares are the false positives split by type. Day vs night; per phone model | `e1_bumps.csv`, `e1_by_type.csv` |
| E2 | Does the camera model label correctly? | YOLO11n and YOLO26n, trained on RDD2022 India (85 %) plus RDD2022 China_MotorBike (70 %), split in blocks of 50 file names, seed 42. Tested on RDD2022 India val (the other 15 %), the held-out China_MotorBike 30 % (motorbike view) and MWPD v2 web photos (test only, pothole only, subsets by night and rain tag). mAP50 and mAP50-95 per class. Per-class threshold: the lowest confidence with precision of at least 0.8 on India val; precision and recall at that threshold on every test set, matched at IoU 0.5, with 95 % Wilson intervals. The model with the higher pothole mAP50 on India val is used (D18). Near-duplicate check (pHash, Hamming distance 6 or less) between train and each held-out split, and leakage-free subsets scored separately (D18) ONNX CPU time over 50 runs. Road-AI's model is scored on potholes only, as the previous baseline, if its weights are present | `e2_vision.csv`, `e2_operating.csv`, `e2_thresholds.json`, `e2_latency.csv`, `e2_leakage.csv` |
| E3 | Does the map match the road? | A logged pothole is found if a confirmed hazard lies within 15 m. Recall over logged potholes; precision over confirmed hazards inside the surveyed stretch; median position error | `e3_map.csv` |
| E4 | Are warnings early enough? | Every ride and control ride passing a confirmed hazard (within 15 m, same direction) is replayed through the warning code. Warned or not, distance and seconds before the hazard, by speed band (30 / 40 / 50 km/h). A false warning is one for a hazard the rider then did not pass; reported per km ridden | `e4_warn.csv`, `e4_lead_time.png` |
| E5 | Do warned riders slow down? | Alternate `ride` (warnings on) and `ride_control` (warnings logged, not played) runs on the same route (at least 3 each, same rider, similar time of day). **Headline:** mean and minimum speed over the last 50 m before each confirmed hazard; per hazard, control minus ride (positive = warned riders slower); mean of paired differences with a bootstrap 95 % CI (10,000 resamples, seed 42); N stated. Also: speed drop (100–150 m before minus last 30 m); hard jolts (peak ≥ `HARD_JOLT_PEAK` within 15 m of a confirmed hazard) per hazard approached; heard rate = HEARD taps / warnings played, with N (no tap = unknown, so it is a lower bound) | `e5_ab.csv`, `e5_runs.csv`, `e5_approach.png` |
| Cost | What does it cost in data? | The server records the body size of every upload. Bytes per km ridden, per consent level (Rider vs Field-trial), from real uploads only; rupees per km = MB per km × ₹ per GB from [evidence.md](evidence.md) E6 | `data_cost.csv` |
| Trial | Who rode? | Riders (distinct anonymous devices), sessions, km, hazards by status, hazards confirmed by a second rider (hits from two different phones). Also `bumpahead trial-summary` | `trial_summary.csv` |

Calibration (not an evaluation): `bumpahead calibrate --session ID` on the first pillion ride
chooses `A_MIN` and `K_MAD`. E1 is then reported on the other rides, so the thresholds are not
tested on the ride they were tuned on.

## Results

**Rides so far.**

| Ride | Date | Length | Mode | Privacy level | Light, weather |
|---|---|---|---|---|---|
| Ride 1 | 17 Dec 2026 | 5.875 km | `ride` | Rider (no track, no raw motion) | After dark, dry |
| Ride 2, confirmation run | 19 Dec 2026 | 4.532 km | `collect` | Field trial (track and raw motion) | After dark, dry |

Both are two-wheeler rides in Chennai with a pillion marking hazards. Lengths come from
`data_cost.csv` (`km`; one ride at each privacy level).

**What each ride can show.**

- Ride 1 has no GPS track and no raw motion. It counts for E1, the data cost and the trial
  summary only.
- Ride 2 has the track and the raw motion. It counts for E1, the Field-trial data cost, the
  trial summary and calibration.
- **E3, E4 and E5 are still not possible.** E3 needs `eval/field_log.csv`, which is empty. E4 and
  E5 need confirmed hazards, and a hazard is confirmed only when two rides hit it. Ride 2 took a
  different route from Ride 1: only 1 of its 79 jolts lies within 15 m of a Ride 1 jolt. So there
  are 0 confirmed hazards (`trial_summary.csv`). E5 also needs `ride` and `ride_control` runs on
  a stored segment, and none were ridden. See D20.

### E1 — bump detection

From `eval/results/e1_bumps.csv` and `e1_by_type.csv`. Thresholds were not changed between the
rides (D19, D20). "Aborted starts" are two sessions a minute before Ride 1: one tap, no jolts.

| Ride | Jolts | Taps | Matched | Precision | Recall | F1 |
|---|---|---|---|---|---|---|
| Ride 1 | 92 | 82 | 53 | 0.576 | 0.646 | 0.609 |
| Aborted starts | 0 | 1 | 0 | | 0.000 | |
| Ride 2 | 79 | 78 | 50 | 0.633 | 0.641 | 0.637 |
| **All** (N = 3 sessions) | 171 | 161 | 103 | 0.602 | 0.640 | 0.621 |

Both rides were after dark, on one phone model each, so there is no day vs night or phone-model
split. Day rides and more phone models: not tested.

Recall by the pillion's marker type, and share of all jolts:

| Marker type | Ride 1 | Ride 2 | All |
|---|---|---|---|
| Pothole | 13 of 14 (0.929) | 1 of 5 (0.200) | 14 of 20 (0.700) |
| Speed breaker | 15 of 21 (0.714) | 33 of 38 (0.868) | 48 of 59 (0.814) |
| Other | 25 of 47 (0.532) | 16 of 35 (0.457) | 41 of 82 (0.500) |
| No tap (share of jolts) | 0.424 | 0.367 | 0.398 |

The "All" pothole row also counts the aborted starts' one pothole tap. Ride 2 had only 5
pothole taps, so its pothole recall rests on very few cases.

**Calibration on Ride 2** (not an evaluation). `bumpahead calibrate` re-ran the Python detector
on Ride 2's raw motion for 42 threshold pairs
(`eval/results/calibration_036f7478-3f81-4ab9-a1c3-de82e1448232.csv`). At the current setting
(`A_MIN` 4.0, `K_MAD` 6.0) it finds 69 jolts: precision 0.594, recall 0.526, F1 0.558. The best F1
is at `A_MIN` 3.0, `K_MAD` 10.0: precision 0.652, recall 0.577, F1 0.612. The thresholds were
not changed (D20). The Python re-run finds fewer jolts than the phone did (69 vs 79) because the
privacy trim removes the track, and with it the speed, in the first and last 200 m.

### E2 — camera model

From `eval/results/e2_vision.csv` (all thresholds; N = labelled boxes).

| Model | Test set (images) | Class | N | mAP50 | mAP50-95 |
|---|---|---|---|---|---|
| YOLO26n (used) | China_MotorBike held-out (600)* | pothole | 88 | 0.905* | 0.449 |
| YOLO26n (used) | China_MotorBike held-out (600)* | crack | 1,375 | 0.886* | 0.524 |
| YOLO26n (used) | China_MotorBike clean (284) | pothole | 46 | 0.872 | 0.395 |
| YOLO26n (used) | RDD2022 India val (1,200) | pothole | 498 | 0.434 | 0.158 |
| YOLO26n (used) | RDD2022 India val (1,200) | crack | 517 | 0.514 | 0.227 |
| YOLO26n (used) | RDD2022 India clean (674) | pothole | 214 | 0.353 | 0.139 |
| YOLO26n (used) | MWPD all (357) | pothole | 865 | 0.061 | 0.025 |
| YOLO26n (used) | MWPD night (22) | pothole | 33 | 0.054 | 0.015 |
| YOLO26n (used) | MWPD rain (37) | pothole | 163 | 0.076 | 0.032 |
| YOLO11n | China_MotorBike held-out (600)* | pothole | 88 | 0.905* | 0.462 |
| YOLO11n | China_MotorBike held-out (600)* | crack | 1,375 | 0.866* | 0.514 |
| YOLO11n | China_MotorBike clean (284) | pothole | 46 | 0.869 | 0.432 |
| YOLO11n | RDD2022 India val (1,200) | pothole | 498 | 0.409 | 0.144 |
| YOLO11n | RDD2022 India val (1,200) | crack | 517 | 0.496 | 0.228 |
| YOLO11n | RDD2022 India clean (674) | pothole | 214 | 0.361 | 0.134 |
| YOLO11n | MWPD all (357) | pothole | 865 | 0.031 | 0.011 |
| YOLO11n | MWPD night (22) | pothole | 33 | 0.116 | 0.028 |
| YOLO11n | MWPD rain (37) | pothole | 163 | 0.051 | 0.017 |
| Previous baseline (Road-AI) | same sets | pothole only | | not scored: weights not on the training machine | |

\* China_MotorBike held-out: optimistic upper bound, sequence leakage possible. 188 of 600 held-out images (31.3 %) have a near-duplicate
in train (pHash, Hamming distance 6 or less; India val: 94 of 1,200, 7.8 %), from
`eval/results/e2_leakage.csv`. "Clean" rows keep only held-out images with no train image within
distance 10 (D18).

YOLO26n is used. It was picked on RDD2022 India val pothole mAP50, 0.434 vs 0.409 for YOLO11n
(`ml/weights/bumpahead_camera.json`). On the motorbike set the two tie (0.9052 vs 0.9048). On the
clean India subset YOLO11n is slightly ahead (0.361 vs 0.353).

At the YOLO26n thresholds (pothole 0.580, crack 0.587, chosen on India val), from
`eval/results/e2_operating.csv`:

| Test set | Class | Found / labelled | False alarms | Precision (95 % CI) | Recall (95 % CI) |
|---|---|---|---|---|---|
| China_MotorBike held-out | pothole | 60 / 88 | 4 | 0.938 (0.850–0.975) | 0.682 (0.579–0.770) |
| China_MotorBike held-out | crack | 754 / 1,375 | 43 | 0.946 (0.928–0.960) | 0.548 (0.522–0.575) |
| RDD2022 India val | pothole | 72 / 498 | 18 | 0.800 (0.706–0.870) | 0.145 (0.116–0.178) |
| RDD2022 India val | crack | 147 / 517 | 37 | 0.799 (0.735–0.850) | 0.284 (0.247–0.325) |
| MWPD all | pothole | 18 / 865 | 4 | 0.818 (0.615–0.927) | 0.021 (0.013–0.033) |
| MWPD night | pothole | 0 / 33 | 0 | no detections | 0.000 (0.000–0.104) |
| MWPD rain | pothole | 4 / 163 | 1 | 0.800 (0.376–0.964) | 0.025 (0.010–0.061) |

CPU time (`eval/results/e2_latency.csv`): 11.4 ms median per 640 px image with ONNX Runtime and
15.2 ms with Ultralytics, Intel i7-14650HX, 50 runs.

### E3 — map against the field log

**Not tested.** `eval/field_log.csv` is empty and there are 0 confirmed hazards (D20, D21). No
recall, precision or position error is given.

### E4 — warning timing

**Not tested** on real rides. A warning needs a confirmed hazard, and there are 0 (D20, D21). The
warning distance at each speed is computed, not measured, in [algorithms.md](algorithms.md).

### E5 — behaviour (A/B)

**Not tested.** No `ride` and `ride_control` runs were ridden, no segment is stored and there are
0 confirmed hazards (D20, D21). The scoring code (paired differences, bootstrap 95 % CI, speed
drop, hard jolts, heard rate) runs end to end on the SYNTHETIC demo data in `make eval` and in the
tests, but no real number exists. This is the first measurement a pilot should make
([pilot-plan.md](pilot-plan.md)).

### Data cost and trial

From `eval/results/data_cost.csv` and `trial_summary.csv`. Rupees use ₹8.97 per GB
(evidence.md E6).

| Level | Rides | km | Bytes | kB per km | ₹ per 1,000 km |
|---|---|---|---|---|---|
| Rider (jolts, taps, warnings) | 1 | 5.875 | 30,858 | 5.25 | 0.047 |
| Field trial (adds track and raw motion) | 1 | 4.532 | 1,784,713 | 393.80 | 3.53 |

Trial so far: 4 sessions from 3 browser installs (one install made only the 2 aborted starts),
10.41 km, 135 candidate hazards, 0 confirmed, 0 confirmed by a second rider. A second ride over
the same spots is needed to confirm any hazard. More riders: not tested.

## Where it fails

Fill each line with the measured number or "not tested".

| Condition | What happens | Measured |
|---|---|---|
| Below 8 km/h | Nothing detected or warned (by design) | Not measured: no field log |
| GPS under flyovers, narrow streets | Hazard position off by several metres; no side hint above 8 m accuracy | Not measured (E3 not tested) |
| Loose mount | False jolts | Jolts with no tap within 1.5 s: Ride 1 39 of 92, Ride 2 (`collect`) 29 of 79 (`e1_bumps.csv`, fp). Unmarked bumps and false jolts are still mixed; separating them needs the camera or a second marker |
| Speed breaker vs pothole | Same jolt; the pillion's marker type or the camera separates them | Both rides: pothole 14 of 20, speed breaker 48 of 59, other 41 of 82 (`e1_by_type.csv`) |
| First rider | No warning until a second ride confirms | By design |
| Rain | | Not tested yet: both rides were dry |
| Night (camera) | Labels degrade in the dark | MWPD night web photos: 0 of 33 potholes found at the chosen threshold (22 images). Not tested on handlebar frames |
| Rain (camera) | Wet roads and water-filled potholes | MWPD rain web photos: 4 of 163 potholes found (37 images) |
| Indian roads (camera) | Most potholes missed at precision 0.8 | RDD2022 India val: 72 of 498 potholes found |
| Rural roads | | Not tested |
| Scale | | 2 rides (10.41 km) on two nearby routes, both after dark, one rider; more riders and day rides not tested |
