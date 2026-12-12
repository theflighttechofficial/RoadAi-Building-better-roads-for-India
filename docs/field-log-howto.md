# How to fill in the field log

`eval/field_log.csv` is the ground truth for E3 (does the hazard map match the potholes on the
road?). You measure each pothole on foot, once, on the route you ride. Do it in daylight, with a
second person watching traffic.

## What to take

- A phone with GPS (any map app that shows coordinates, or the Sensor Logger app)
- A steel tape measure (at least 3 m) and a straight stick or ruler to lay across the hole
- A reflective vest. Stand on the footpath side; never measure in moving traffic

## Columns

| Column | What to write | Example |
|---|---|---|
| `pothole_id` | Your own short id, unique in the file | `P01` |
| `lat`, `lon` | Decimal degrees at the centre of the pothole, 6 decimals. Wait until the GPS accuracy is 5 m or better | `13.006512`, `80.242871` |
| `depth_cm` | Deepest point below the stick laid across the hole, in cm | `6` |
| `width_cm` | Across the road, in cm | `45` |
| `length_cm` | Along the road, in cm | `70` |
| `side` | Where it is in your lane as you ride: `left`, `centre` or `right`. Add the direction of travel if the road is two-way, e.g. `left eastbound` | `left` |
| `surface_wet` | `yes` if water is standing in it, else `no` | `no` |
| `photo` | File name of a photo with the tape in the hole, saved under `data/raw/field_photos/` | `P01.jpg` |
| `notes` | Anything odd: patched edge, manhole, speed breaker, under a tree (poor GPS) | `edge of a manhole` |

Leave a cell empty if you could not measure it. Do not guess.

## Rules

- One row per pothole. Two holes less than 2 m apart are one pothole: measure the larger one.
- Record every pothole on the surveyed stretch, including small ones the rides may miss. E3 recall
  is only honest if the log is complete for that stretch.
- Write down the start and end of the surveyed stretch in `notes` of the first row.
- Photos may show people or number plates: crop them out before they go in a public repo.

## Then

```bash
bumpahead eval e3
```

writes `eval/results/e3_map.csv`. A field pothole counts as found when a confirmed hazard lies
within `EVAL_MAP_MATCH_M` (15 m, in `bumpahead/config.py`).
