# Algorithms

Every constant below lives in [`bumpahead/config.py`](../bumpahead/config.py), marked *chosen*,
*calibrate* or *literature*. The phone and the server run the same maths: `web/js/bumpdetector.js`
mirrors `bumpahead/bumps.py`, and `web/js/warner.js` mirrors `bumpahead/warn.py`. Shared fixtures in
`tests/fixtures/` keep each pair identical.

## 1. Bump detection (phone)

Input: `devicemotion` at about 60 Hz (acceleration including gravity) and GPS at about 1 Hz.

1. **Gravity estimate.** Low-pass filter: `g ← α·g + (1 − α)·a`, with `α = GRAVITY_ALPHA = 0.9`.
2. **Vertical acceleration.** `a_v = (a − g) · g/|g|`. This is the part of the motion along gravity,
   so it does not depend on how the phone is mounted.
3. **Road-noise baseline.** Median and MAD (median absolute deviation) of `|a_v|` over the last
   `BASELINE_WINDOW_S = 5 s`. No detection until 30 samples exist.
4. **Trigger.** `|a_v| > max(A_MIN, median + K_MAD · MAD)` with `A_MIN = 4.0 m/s²` and `K_MAD = 6`,
   and GPS speed of at least `SPEED_GATE_KMH = 8 km/h` from a fix no older than 5 s.
5. **Refractory period.** No new event for `REFRACTORY_S = 1.0 s`.
6. **Features.** In a ±0.4 s window: `peak` (max `|a_v|`), `p2p` (peak to peak), time above the
   threshold; plus position, speed and heading interpolated to the trigger time.

`A_MIN` and `K_MAD` are starting values. `bumpahead calibrate --session ID` sweeps them against the
pillion's MARK taps on a ride and writes precision, recall and F1 for each pair to
`eval/results/calibration_<session>.csv`. It never edits `config.py`: the owner reads the table
and changes the values by hand.

Calibrated values: not changed yet. Ride 1 sent no raw motion, so it cannot be swept. Ride 2 was
swept (`eval/results/calibration_036f7478-3f81-4ab9-a1c3-de82e1448232.csv`); the owner kept the
starting values until another ride can test a new setting (D20).

## 2. Hazards (server)

Rebuilt from raw data every time (`bumpahead rebuild`, and when a ride finishes).

1. **Cluster** all jolts with DBSCAN, haversine distance, `eps = 12 m`, `min_samples = 1`.
2. **Split by heading.** Within a cluster, jolts whose headings differ by more than 60° become
   separate hazards (complete-linkage clustering on heading difference). A pothole on one side of a
   divided road never warns riders on the other side.
3. **Position** = median latitude and longitude; **heading** = circular mean.
4. **Clean pass.** A ride passes a hazard cleanly if its track comes within 8 m, heading within
   45°, at 8 km/h or more, with no jolt of its own within 15 m. Field-trial rides upload a track
   and the server applies this rule. Rider-level rides upload no track, so the **phone** applies
   the same rule (`CleanPasser` in `web/js/warner.js`, mirrored in `bumpahead/warn.py`) to candidate
   and confirmed hazards it knows about, and reports "passed hazard N cleanly" once it is more than
   15 m past. The per-segment test is one shared function (`warn.segment_crosses`), and both paths
   give the same answer on `tests/fixtures/cleanpass_cases.json`. The rebuild matches a phone's
   report to a hazard by position (within 12 m) and heading, not by id.
5. **Confidence** (Laplace-smoothed): `conf = (riders_hit + 1) / (riders_hit + clean_passes + 2)`.
6. **Status.**
   - *candidate*: one rider so far. Shown grey on the map; never warned.
   - *confirmed*: two or more riders and `conf ≥ 0.5`, or a camera label with confidence ≥ 0.5.
   - *retired*: three or more clean passes and `conf < 0.3`. Likely repaired; no more warnings.
7. **Type.** The majority type of pillion marker taps within 15 m (pothole, speed breaker,
   other); else the camera label (crack counts as "other"); else pothole. Speed breakers stay
   hazards, because they hurt the same riders, but the warning uses the speed-breaker clip.
8. **Crash cross-check** (only with imported crash data, `bumpahead import-crashes`). Crash points
   are clustered with DBSCAN (100 m, at least 2 crashes). A hazard within 100 m of a clustered crash
   point stores that distance; the map then offers a "near recorded crashes" filter. Without crash
   data nothing is shown. BumpAhead never generates crash points.

## 3. Danger score

```
severity  = clip(median_peak / S_REF, 0, 1)            S_REF = 15 m/s²
exposure  = 0.5 + 0.5 × min(1, riders_hit / 5)
condition = 1 + 0.3 × (any hit at night) + 0.3 × (any hit in rain)
danger    = round(100 × min(1, severity × exposure × condition))
```

Night means the sun was below −0.833° at the jolt's time and place (computed offline with astral).
This is a **transparent heuristic, not a validated crash model**. A pilot would fit the weights to
recorded falls or complaints. The map shows each factor for every hazard ("why this score").

Danger levels for display: 0–19 Low, 20–39 Guarded, 40–59 Elevated, 60–79 High, 80–100 Severe.
Colours always come with the number and the label.

## 4. Warning distance

```
v      = GPS speed, averaged over the last 3 s (m/s)
d_warn = max(D_MIN, v·T_REACT + v²/(2·A_DECEL) + GPS_BUFFER)
T_REACT = 1.5 s, A_DECEL = 3.0 m/s², GPS_BUFFER = 10 m, D_MIN = 40 m
```

### Worked example at 40 km/h

| Step | Calculation | Value |
|---|---|---|
| Speed | 40 km/h ÷ 3.6 | 11.11 m/s |
| Reaction distance | 11.11 m/s × 1.5 s | 16.67 m |
| Braking distance | 11.11² ÷ (2 × 3.0) | 20.58 m |
| GPS margin | | 10.00 m |
| Sum (unrounded) | 16.667 + 20.576 + 10.000 | 47.24 m |
| Floor | max(40, 47.24) | **47.24 m** |
| Time to the hazard | 47.24 m ÷ 11.11 m/s | about 4.3 s |

The same formula gives 40 m (the floor) at 30 km/h and about 63 m at 50 km/h.

### When a warning fires

All of these must hold, for a confirmed hazard:

- distance to the hazard ≤ `d_warn`
- the hazard is ahead: the bearing to it is within 30° of the rider's heading
- the hazard was hit in the rider's direction: headings within 60°
- not warned for this hazard in the last 60 s
- speed ≥ 8 km/h

**Side hint.** The hazard's cross-track offset from the rider's path gives left (< −1.5 m), centre or
right (> 1.5 m). With GPS accuracy worse than 8 m the hint is left out.

**Voice clip.** `{lang}_{type}_{side}.mp3`, for example `ta_pothole_left.mp3`, plus a 200 ms
vibration where supported. In `ride_control` mode the warning is logged but not played (the A/B test).

## 5. Camera check (optional)

For each jolt in a ride with video, five frames from 0.8 s before to 0.2 s after the jolt go
through YOLO11n. The most confident detection (≥ 0.25) is stored with its frame. The rebuild copies
the best label and photo of a hazard's jolts onto the hazard. Classes: `pothole` (RDD2022 D40) and
`crack` (D00, D10, D20 merged).
