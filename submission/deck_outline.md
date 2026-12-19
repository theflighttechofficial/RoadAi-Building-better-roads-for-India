# Pitch deck outline (Card 04)

> The deck itself is `submission/deck.html`, exported to `dist/deck.pdf` with
> `python scripts/export_deck.py`. This outline is the plan it follows; numbers and sources are in
> the deck and in `docs/evidence.md`.

10 slides, exported to PDF, 50 MB at most. Novelty and the headline result come first. Every
number comes from `eval/results/` or a `verified: yes` row of `docs/evidence.md`; a result that
was not measured is called "not tested". Screenshots are in `docs/screenshots/`. Never claim an integration exists:
say "designed to feed".

## 1. Title

- BumpAhead — riders' phones feel potholes, warn the riders behind, and feed the city's existing
  systems.
- Theme 02: Protecting Two-Wheeler Riders and Pedestrians (riders and pillions).
- Visual: logo and the ride screen with "Pothole ahead, left side".

## 2. Novelty, with the headline result

- Credit first: Pothole Patrol, Nericell, Street Bump (Boston, 2011–2012), MapmyIndia's pothole
  voice alerts (MoU with MoRTH and IIT Madras, 2021), BIMSTEC 2026 "RoadWatch" (evidence.md E7–E9).
- What is new: two-rider sensor confirmation; automatic expiry when riders pass without a jolt;
  direction-aware warnings timed to speed; danger ranking by rider risk; built to measure behaviour change;
  open feed for existing systems; privacy by design.
- **Headline:** 14 of 20 marked potholes and 48 of 59 speed breakers caught on two real rides
  (`e1_by_type.csv`). Warnings on vs off (E5): not tested, the pilot's first measurement.

## 3. Problem, honest evidence and the interior-road gap

- Potholes are a small recorded cause of deaths (2,385 in 2024, 1.3 %; 2.6 % in million-plus
  cities; MoRTH 2024 Tables 3.5 and 6.9) and recording is uneven; two-wheeler riders are the largest
  group of road deaths (46.2 %, Table 4.4).
- Interior-road gap: 82 % of the 14,587 potholes GCC found after the 2026 rains were on interior
  roads (evidence.md E3b). "A survey vehicle visits a road now and then. Riders cross it every day."
- Field log: none (no potholes measured on foot); the pillion marked 20 potholes and 59 speed
  breakers on 10.41 km of riding.

## 4. The solution

- 3-role diagram: rider phone (sense, warn, pillion marks type and HEARD), hazard map (merge,
  confirm, retire), city (fix-first list by ward, open feed, Send to the city).
- The rider never touches the screen while moving.

## 5. Current stage and results

- Working proof of concept: phone web app, server, map, replay, fix-first list, open feed, offline
  camera labels. Tested: 2 rides, 10.41 km, one rider and pillion, after dark.
- Table: E1 precision and recall (with per-type recall), E2 camera, data cost; E3, E4 and E5
  marked "not tested" with the reason (no hazard confirmed by two rides).
- E2 row: India val 0.434 is the headline; the motorbike 0.905 carries the leakage label (31% of
  its test images have a near-duplicate in training; 0.872 without them, `e2_leakage.csv`, D18).
- Side panel "At night": camera 0 of 33 potholes (MWPD web photos) next to the motion sensor 14 of
  20 (2 real rides, after dark), with "different datasets, not a paired comparison".
- Visuals: no E5 chart (not tested); `eval/results/e5_approach.png` is used only after a real run.

## 6. Road safety impact and how a pilot measures it

- Target: fewer pothole falls on pilot corridors; faster repair of the worst hazards.
- Pilot measures: hazards found, share confirmed by a second rider, share matching GCC's own list,
  days from first detection to repair, change in approach speed, heard rate.
- Crash cross-check planned with eDAR data in a pilot (no crash data shown until imported).

## 7. Limits and privacy

- Where it fails: slow traffic under 8 km/h, GPS error under flyovers, loose mounts, rain
  (not tested), first rider gets no warning.
- Privacy by design: Rider level sends no route, raw motion or video; 30-day purge; Delete my data;
  DPDP-aware (design note, not legal advice).
- Safety: voice only; the pillion handles every button; handlebar mounts are a legal grey area,
  stated plainly.

## 8. Feasibility, adoption and funding

- Deployers: GCC (one zone, suggested Kodambakkam), delivery fleets, bike-taxi operators, student
  riders.
- Costs: one small server, measured data cost (5.25 kB per km at the Rider level), city staff time that already
  exists for complaints. Mount: bought separately, price not recorded.
- Routes: GCC or TN Highways pilot under existing budgets; CoERS-mentored pilot; later DPIIT
  recognition and GeM Startup Runway.

## 9. Scalability: designed to feed existing systems

- Open GeoJSON/CSV feed; "designed to feed" table: GCC complaint workflow (Namma Chennai, 1913), Namma Salai (TN Highways), MapmyIndia-style
  navigation alerts, road safety dashboards. Status of each: not integrated;
  format compatible.
- Any city, any road with riders; no hardware beyond a mount; AGPL-3.0 and OpenStreetMap.

## 10. Team, roadmap, support needed

- Team: TODO(owner), who built what; trial volunteers with their agreement.
- Ask: a pilot zone with GCC, one fleet partner, CoERS mentoring, ward boundaries and eDAR access.
- Links: github.com/theflighttechofficial/RoadAi-Building-better-roads-for-India; demo video TODO(link).
