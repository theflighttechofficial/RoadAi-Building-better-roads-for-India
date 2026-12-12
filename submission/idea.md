# BumpAhead: phones that feel potholes and warn the riders behind

Road Safety Hackathon 2027 (CoERS, IIT Madras). Idea submission, Card 01.

> Every number in this document comes from `eval/results/` (made by `make eval` on real rides).
> `TODO(result)` marks a number that does not exist yet. `TODO(cite)` marks a source still to be
> checked against the original document.

## 1. Theme

Theme 02: Protecting Two-Wheeler Riders and Pedestrians. Our focus is riders and pillions.

## 2. Problem

Potholes and unmarked speed breakers throw two-wheeler riders off balance. It is worst at night, and
when rainwater fills a pothole so its depth cannot be judged. Riders get no warning. Cities learn
about potholes slowly, through complaints, so the same hazard keeps hurting riders for weeks.
Reporting apps need people to stop and file a complaint, and they give nothing back to the next rider.

## 3. Road users and place

Two-wheeler riders and pillions on Chennai's urban and peri-urban roads. The risk is highest at night
and during the north-east monsoon (October to December), when potholes fill with water.

## 4. Proposed solution

A phone in a handlebar mount runs the BumpAhead web app. Its motion sensor detects sharp vertical
jolts and tags each one with GPS position, speed and heading. A server merges jolts from many riders
into hazards, confirms a hazard after two separate rides hit it, and retires it when riders pass the
spot without a jolt. Riders behind hear a short voice warning ("Pothole ahead, left side", in Tamil or
English), timed to their speed. They never touch the screen while moving. The city gets a fix-first
list (CSV and a printable page) sorted by danger to riders. A camera model can label and photograph
hazards offline, but the motion sensor finds them.

## 5. Novelty

Phone sensing of potholes is known: Pothole Patrol (MIT, 2008), Nericell (Microsoft Research India,
2008) and Boston's Street Bump app. TODO(cite) for each. BumpAhead uses that signal for rider safety:

1. **Closes the loop to the rider.** A detection becomes a speed-timed voice warning for the riders
   behind, not only a complaint to the city.
2. **Self-healing map.** Clean passes over a hazard count as evidence of repair, so stale warnings
   disappear without anyone reporting the fix.
3. **Direction-aware.** Hazards keep the heading they were hit at. A pothole on one carriageway does
   not warn riders on the other.
4. **Ranked by danger to riders**, not by repair cost.
5. **Measured behaviour change.** We report approach speed with warnings on and off, from real rides.
6. **Works at night and in rain**, where camera-only systems degrade, because the main sensor is the
   motion sensor.

## 6. Road safety impact

Long-term target: fewer pothole falls and injuries among two-wheeler riders on pilot corridors, and
faster repair of the most dangerous potholes. What we measure now:

- Approach speed in the 50 m before a hazard, warnings on vs off. Result: mean extra speed drop
  TODO(result) km/h, 95 % CI TODO(result), N TODO(result) hazards (E5).
- Warning lead time at 30, 40 and 50 km/h: TODO(result) s (E4).
- False warnings per km: TODO(result) (E4).

## 7. Evidence

- **National data:** TODO(cite): two-wheeler share of road deaths and the pothole figures from the
  MoRTH "Road Accidents in India" report, with table numbers, checked against the source PDF.
- **Our field log:** TODO(result) potholes measured on foot on a TODO(result) km route in Chennai,
  depths TODO(result) cm, with photos (E3 field log).
- **Detection:** the phone found TODO(result) of the jolts the pillion marked; precision
  TODO(result), recall TODO(result), N TODO(result) rides (E1). The map matched TODO(result) of the
  logged potholes, median position error TODO(result) m (E3).

## 8. Feasibility

- **Rider:** own phone and a handlebar mount, TODO(cost) rupees. No app store install: it is a web
  app that works offline and uploads later.
- **Server:** one small VPS or a free hosting tier. SQLite is enough for one city corridor.
- **Data:** a bump event is under 100 bytes. A 1 Hz GPS track is a few KB per km.
- **Deployers:** Greater Chennai Corporation, through its existing complaint and repair workflow (no
  integration exists yet); delivery fleets and bike-taxi operators, whose riders cover the city daily;
  college NSS and road-safety clubs for the first pilot.
- **Pilot:** 4 weeks on one corridor, plan in `docs/pilot-plan.md`. Cost per rider and per pilot:
  TODO(cost).
- **After the pilot:** one server, one maintainer, the city's existing repair teams. No new hardware.

Code: AGPL-3.0, TODO(link) to the GitHub repository. Demo video and deck: TODO(link).
