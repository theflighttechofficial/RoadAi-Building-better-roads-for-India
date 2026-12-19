# BumpAhead: riders' phones feel potholes, warn the riders behind, and feed the city's existing systems

Road Safety Hackathon 2027 (CoERS, IIT Madras). Idea submission, Card 01.

> Every number comes from `eval/results/` (made by `make eval` on real rides) or from
> `docs/evidence.md`, which gives the source, table and link for every outside figure.

## 1. Theme

Theme 02: Protecting Two-Wheeler Riders and Pedestrians. Our focus is riders and pillions.

## 2. Problem

Potholes and unmarked speed breakers throw two-wheeler riders off balance, worst at night and when
rainwater hides a pothole's depth. Riders get no warning. Cities learn about potholes slowly, through
complaints and occasional surveys, so the same hazard keeps hurting riders for weeks. Reporting apps
need people to stop and file a complaint, and give nothing back to the next rider.

## 3. Road users and place

Two-wheeler riders and pillions on Chennai's roads, especially interior roads, at night and in the
north-east monsoon (October to December), when potholes fill with water.

## 4. Proposed solution

A rider-sourced hazard layer. A phone on a handlebar mount runs the BumpAhead web app. Its motion
sensor detects sharp jolts and tags each with position, speed and heading. A server merges jolts from
many riders into hazards, confirms a hazard when a second rider hits it, and retires it when riders
pass without a jolt. Riders behind hear a short voice warning in Tamil or English, timed to their
speed; they never touch the phone. An optional camera model (YOLO26n) labels a hazard as pothole or
crack. The city gets a fix-first list by ward and an open GeoJSON/CSV feed designed to feed systems
it already runs: GCC's complaint workflow, the Namma Salai app, navigation alerts and road safety
dashboards. No integration exists yet.

## 5. Novelty

Prior work first: Pothole Patrol (MIT, 2008), Nericell (Microsoft Research India, 2008), Boston's
Street Bump (2011–2012), MapmyIndia's pothole voice alerts (MoU with MoRTH and IIT Madras, 2021) and
citizen reporting such as the BIMSTEC 2026 "RoadWatch" problem. What is new:

1. **Two-rider sensor confirmation:** a hazard needs jolts from two separate rides, not one report.
2. **Automatic expiry:** riders passing without a jolt retire repaired hazards; nobody reports fixes.
3. **Direction-aware warnings timed to speed:** no warnings for the other carriageway.
4. **Ranked by danger to riders**, not by repair cost.
5. **Built to measure behaviour change:** approach speed with warnings on and off, scored by the
   same code on real rides (to be run in the pilot).
6. **Open feed for existing systems** instead of another silo.
7. **Privacy by design:** the default level sends no route at all; the phone works out clean passes.

## 6. Road safety impact

**First two real rides (10.41 km, Chennai, after dark, 17 and 19 Dec 2026):** the phone caught
**14 of 20** potholes and **48 of 59** speed breakers the pillion marked, at 5.25 kB of data per km.

**Not yet measured:** whether warned riders slow down (E5, warnings on vs off, last 50 m before a
hazard). It needs repeat rides over confirmed hazards, so it is the pilot's first measurement.

We are honest about the crash case. Potholes are a small recorded cause of road deaths: 2,385 of
1,77,175 in 2024 (1.3 %), but 2.6 % in million-plus cities like Chennai, and two-wheeler riders are
46.2 % of all road deaths (MoRTH, *Road Accidents in India 2024*, Tables 3.5, 6.9 and 4.4). Our case
rests on measured rider behaviour and on the **interior-road gap**: after the 2026 rains GCC found
14,587 potholes, 82 % of them on interior roads (DT Next, 30 Nov 2026 figures). A survey vehicle
visits a road now and then. Riders cross it every day, at near-zero marginal cost.

## 7. Evidence

- **Detection (E1), 2 rides:** 171 jolts, 161 marks, 103 matched within 1.5 s. Precision 0.602,
  recall 0.640. Recall by type: pothole 0.700, speed breaker 0.814, other bumps 0.500.
- **Camera model (E2), public data:** trained on RDD2022 India and China_MotorBike. On Indian dashcam
  images (RDD2022 India val), pothole mAP50 0.434 (498 potholes). On a motorbike set 0.905, an
  optimistic upper bound: 31 % of its test images have a near-duplicate in training. On web photos
  at night and in rain it fails (0 of 33 and 4 of 163 found). The camera is optional.
- **Data cost:** 5.25 kB per km at the default privacy level, ₹0.047 per 1,000 km (TRAI, ₹8.97 per
  GB in 2024-25). The field-trial level, with track and raw motion, uses 393.80 kB per km.
- **Not tested:** map accuracy against potholes logged on foot (E3), warning lead time on real
  rides (E4) and the A/B approach speed (E5): no hazard was confirmed by two rides yet. Outside
  figures and links: `docs/evidence.md`.

## 8. Feasibility

- **Rider:** own phone and a rigid handlebar mount. Web app, no store install, works offline.
- **Pilot:** one GCC zone (suggested: Kodambakkam), about 50 delivery or student riders, 4 weeks.
  Measures: hazards found, share confirmed by a second rider, share matching GCC's own list, days
  to repair, approach speed, heard rate.
- **Funding routes:** a GCC or TN Highways pilot under existing maintenance budgets; a
  CoERS-mentored pilot; later DPIIT recognition and GeM Startup Runway.
- **After the pilot:** one small server, the measured data cost, and city staff time to act on the
  list (which already exists for complaints). AGPL-3.0 and OpenStreetMap, in line with the
  Government of India's open-source policy.

Code: https://github.com/theflighttechofficial/RoadAi-Building-better-roads-for-India. Demo video
and deck: TODO(link).
