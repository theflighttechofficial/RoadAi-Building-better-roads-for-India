# BumpAhead: riders' phones feel potholes, warn the riders behind, and feed the city's existing systems

Road Safety Hackathon 2027 (CoERS, IIT Madras). Idea submission, Card 01.

> Every number comes from `eval/results/` (made by `make eval` on real rides) or from a
> `verified: yes` row of `docs/evidence.md`. `TODO(result)` and `TODO(cite)` mark numbers that are
> not ready yet.

## 1. Theme

Theme 02: Protecting Two-Wheeler Riders and Pedestrians. Our focus is riders and pillions.

## 2. Problem

Potholes and unmarked speed breakers throw two-wheeler riders off balance, worst at night and when
rainwater hides a pothole's depth. Riders get no warning. Cities learn about potholes slowly, through
complaints and periodic surveys, so the same hazard keeps hurting riders for weeks. Reporting apps
need people to stop and file a complaint, and give nothing back to the next rider.

## 3. Road users and place

Two-wheeler riders and pillions on Chennai's roads, especially interior roads, at night and in the
north-east monsoon (October to December), when potholes fill with water.

## 4. Proposed solution

A rider-sourced hazard layer. A phone on a handlebar mount runs the BumpAhead web app. Its motion
sensor detects sharp jolts and tags each with position, speed and heading. A server merges jolts from
many riders into hazards, confirms a hazard when a second rider hits it, and retires it when riders
pass without a jolt. Riders behind hear a short voice warning in Tamil or English, timed to their
speed; they never touch the phone. The city gets a fix-first list by ward and an open GeoJSON/CSV
feed designed to feed systems it already runs: GCC's complaint workflow, Namma Salai, navigation
alerts such as Mappls, and the IIT Madras road safety dashboard. No integration exists yet.

## 5. Novelty

Prior work first: Street Bump (Boston, 2011–2014), Mappls pothole voice alerts (co-built with
IIT Madras) and citizen reporting tools such as RoadWatch (TODO(cite) for each). What is new:

1. **Two-rider sensor confirmation:** a hazard needs jolts from two separate rides, not one report.
2. **Automatic expiry:** riders passing without a jolt retire repaired hazards; nobody reports fixes.
3. **Direction-aware warnings timed to speed:** no warnings for the other carriageway.
4. **Ranked by danger to riders**, not by repair cost.
5. **Measured behaviour change:** approach speed with warnings on and off, from real rides.
6. **Open feed for existing systems** instead of another silo.
7. **Privacy by design:** the default level sends no route at all; the phone works out clean passes.

## 6. Road safety impact

**Headline (E5, warnings on vs off, last 50 m before a hazard):** mean speed TODO(result) km/h
lower, minimum speed TODO(result) km/h lower (95 % CI TODO(result), N TODO(result) hazards); hard
jolts per hazard TODO(result) vs TODO(result); riders heard TODO(result) of N TODO(result) warnings.

We are honest about the crash case: potholes are a small recorded cause of road deaths
(TODO(cite): MoRTH 2024, Table 3.5), and recording looks uneven between states. Our case rests on
measured rider behaviour and on the **interior-road gap**: after the 2026 rains GCC counted most of
its pothole roads as interior roads, while the paid camera survey covers bus routes twice a year
(TODO(cite): GCC via NewsBytes, Nov 2026; NITI Aayog, Jun 2025). A survey vehicle sees a road twice a
year. Riders see it every day, at near-zero marginal cost. Speed breakers hit the same riders.

## 7. Evidence

- **Our field log:** TODO(result) potholes measured on foot on a TODO(result) km Chennai route.
- **Detection (E1):** precision TODO(result), recall TODO(result) against pillion taps, N
  TODO(result) rides; recall per type (pothole, speed breaker, other) TODO(result).
- **Map (E3):** matched TODO(result) of the logged potholes; median position error TODO(result) m.
- **Field trial:** TODO(result) riders, TODO(result) km, TODO(result) hazards confirmed by a second
  rider.
- **National figures:** only `verified: yes` rows of `docs/evidence.md` (TODO(cite)).

## 8. Feasibility

- **Rider:** own phone and a handlebar mount (TODO(cost)). Web app, no store install, works offline.
- **Data cost, measured:** Rider level TODO(result) kB per km (`data_cost.csv`); no rupee claim
  until it is measured.
- **Pilot:** one GCC zone (suggested: Kodambakkam), about 50 delivery or student riders, 4 weeks.
  Measures: hazards found, share confirmed by a second rider, share matching GCC's own list, days
  to repair, approach speed, heard rate.
- **Funding routes:** a GCC or TN Highways pilot under existing maintenance budgets; a
  CoERS-mentored pilot; later DPIIT recognition and GeM Startup Runway.
- **After the pilot:** one small server, the measured data cost, and city staff time to act on the
  list (which already exists for complaints). AGPL-3.0 and OpenStreetMap.

Code: TODO(link). Demo video and deck: TODO(link).
