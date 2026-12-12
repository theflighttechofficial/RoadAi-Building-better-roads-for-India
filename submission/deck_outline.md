# Pitch deck outline (Card 04)

10 slides, exported to PDF, 50 MB at most. Novelty comes first. Every number comes from
`eval/results/`; `TODO(result)` until real rides exist. Screenshots are in `docs/screenshots/`.

## 1. Title

- BumpAhead: phones that feel potholes and warn the riders behind.
- Theme 02: Protecting Two-Wheeler Riders and Pedestrians (riders and pillions).
- Visual: logo and the ride screen with "Pothole ahead, left side".

## 2. Novelty

- Phone pothole sensing is known (Pothole Patrol 2008, Nericell 2008, Street Bump). TODO(cite).
- What is new, one line each:
  1. Detections become speed-timed voice warnings for the riders behind.
  2. Self-healing map: clean passes retire repaired hazards.
  3. Direction-aware: no warnings for the other carriageway.
  4. Ranked by danger to two-wheelers.
  5. Behaviour change measured: approach speed, warnings on vs off.
  6. Works at night and in rain: the motion sensor does not need light.

## 3. Problem and evidence

- Potholes throw riders off balance, worst at night and when filled with rainwater.
- TODO(cite): MoRTH two-wheeler and pothole figures, with table numbers.
- Field log: TODO(result) potholes on a TODO(result) km Chennai route, with 2 or 3 photos.

## 4. The solution

- 3-role diagram: rider phone (sense and warn), hazard map (merge, confirm, retire), city (fix-first list).
- The rider never touches the screen while moving.
- Visual: the "how it works" figure from the home page.

## 5. Current stage

- Working proof of concept: phone web app, server, map, replay, fix-first list, offline camera labels.
- Tested: TODO(result) rides, TODO(result) km, TODO(result) phone models.
- Visuals: `docs/screenshots/ride-375.png`, `map-1440.png`, `replay-1440.png`.

## 6. Road safety impact

- Target: fewer pothole falls on pilot corridors; faster repair of the worst potholes.
- A/B result (E5): mean extra speed drop TODO(result) km/h, 95 % CI TODO(result), N TODO(result).
- Chart: `eval/results/e5_approach.png` from a real run only (the synthetic chart has a watermark).
- In a pilot: approach speed across all riders, days from first detection to repair.

## 7. Results and limits

- Table: E1 precision and recall, E2 mAP50, E3 found share and position error, E4 lead time and false
  warnings per km. All TODO(result).
- Where it fails: GPS error under trees and flyovers, loose mounts, speed breakers counted as hazards,
  rain TODO(result), night camera labels TODO(result).

## 8. Feasibility and adoption

- Deployers: Greater Chennai Corporation, delivery fleets, bike-taxi operators, college road-safety clubs.
- Cost per rider: TODO(cost). Server: one small VPS.
- 4-week pilot plan (from `docs/pilot-plan.md`).

## 9. Scalability

- Any city, any road with riders. No hardware beyond a mount.
- Kilobytes per km of data. SQLite for one corridor; a larger database for a whole city.
- Roadmap: on-phone camera model (ONNX export already in `ml/export.py`).

## 10. Team, roadmap, support needed

- Team: TODO(owner), who built what.
- Ask: a pilot corridor with GCC, one fleet partner, CoERS mentoring.
- Links: GitHub TODO(link), demo video TODO(link).
