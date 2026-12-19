# Pilot plan

A 4-week pilot in one Greater Chennai Corporation zone, then a plan for running BumpAhead after the
pilot. Costs that need a supplier quote say so; nothing here is an estimate or a measured result,
except the data cost per km.

**Proposal:** one GCC zone (suggested: Kodambakkam; the zone-level pothole count reported for it
could not be confirmed, [evidence.md](evidence.md) E4), about 50 delivery or
student riders, 4 weeks. BumpAhead is a rider-sourced hazard layer designed to feed the city's
existing systems ([data-feed.md](data-feed.md)); no integration exists today.

## Who deploys it

| Deployer | Role | What they get | What they give |
|---|---|---|---|
| Greater Chennai Corporation (GCC), one zone | Fixes hazards | Weekly fix-first list (CSV and printable page) for the zone, ranked by danger to two-wheelers, with location, evidence and photos | One engineer contact; reports which hazards were repaired and when |
| A delivery fleet, two-wheeler taxi operator or student riders | Riders | Warnings for their riders on daily routes | About 50 riders who mount phones on their usual routes (Rider consent level) |
| A college NSS or road-safety club | Volunteers | Field experience, certificate | Field-log measurements, pillion marking on test rides |
| The BumpAhead team | Operator | | Server, support, weekly report, evaluation |

We do not claim any integration with GCC systems today. During the pilot the list is shared as a
file (grouped by ward when GCC shares its ward boundaries) and through the open feed. Feeding the
GCC complaint system or Namma Salai is a question for after the pilot.

## Four weeks

| Week | Work | Measured |
|---|---|---|
| 0 (before) | Pick the corridor with GCC. Walk it and fill the field log. Recruit riders. Brief riders on safety ([privacy-safety.md](privacy-safety.md)) | Potholes on the corridor (field log) |
| 1 | Riders in `collect` mode only: build the map. No warnings yet | Hazards found per km; share confirmed by a second rider; E1 on pillion-marked rides |
| 2 | Warnings on for half the riders (`ride`), off for the other half (`ride_control`); swap mid-week | E4 lead time; E5 approach speed, paired by hazard |
| 3 | Same as week 2. First fix-first list to GCC | Days from first detection to repair; retired hazards checked against GCC's repair list |
| 4 | Warnings on for all. Rider survey. Final report | Near misses (self-reported), rider acceptance, false warnings per km |

**Measures, agreed before the pilot starts:**

- hazards found (per km and in total);
- share confirmed by a second rider (`bumpahead trial-summary`);
- share matching GCC's own pothole list for the zone;
- days from first detection to repair;
- change in mean and minimum approach speed over the last 50 m, warnings on vs off (E5, with CI
  and N). Not measured before the pilot: this is its first result;
- heard rate (HEARD taps / warnings played, with N);
- false warnings per km; share of riders still using the app in week 4.

Crash cross-check: planned with eDAR crash data in a pilot (`bumpahead import-crashes`). Nothing is
shown until real crash data is imported; BumpAhead never makes up crash points.

## Cost

| Item | Pilot (4 weeks) | After the pilot (per month) |
|---|---|---|
| Rider phone | ₹0: riders' own phones | ₹0 |
| Handlebar mounts | Supplier quote needed: price per mount × riders without one | |
| Server (small virtual machine, HTTPS) | Hosting quote needed | Hosting quote needed |
| Domain name | Registrar quote needed | Registrar quote needed (per year) |
| People | Volunteers + the team | Part-time maintainer: to be agreed with the pilot partner |

There is no hardware to install and no survey vehicle. Data cost per km is measured, not
claimed: `bumpahead eval cost` writes bytes per km for each consent level from real uploads
(`eval/results/data_cost.csv`). Rider level: 5.25 kB per km, ₹0.047 per 1,000 km at ₹8.97 per GB
(one ride, 5.875 km; [evidence.md](evidence.md) E6).

## Routes to fund and adopt

- A GCC or Tamil Nadu Highways pilot under existing road maintenance budgets.
- A CoERS-mentored pilot for shortlisted hackathon entries.
- Later: DPIIT startup recognition and the GeM Startup Runway for public procurement.
- Not the Smart Cities Mission: it ended on 31 Mar 2025 ([evidence.md](evidence.md) E13).
- BumpAhead is open source (AGPL-3.0) and uses OpenStreetMap, which fits the Government of India's
  policy on adopting open-source software (MeitY, 2015; [evidence.md](evidence.md) E14).

## After the pilot

- **Running costs:** one small virtual machine, the measured data cost, and city staff time to
  act on the list. Staff time is the real cost, and it already exists for complaints today.
- **One server, one maintainer.** The rebuild is deterministic and runs in seconds for a corridor.
  SQLite is enough for a city zone; a larger city would move to PostgreSQL (the models are SQLModel,
  so the change is in configuration, not code).
- **The city's existing repair teams** work from the weekly list. Retired hazards (riders pass
  without a jolt) show which repairs held.
- **More riders, same cost.** Each new rider adds coverage at no hardware cost.
- **Roadmap:** on-phone camera labels (the model already exports to ONNX), more languages (voice clips
  are files: one folder per language), complaint-system export once a city asks for it.

## Risks

| Risk | What we do |
|---|---|
| Riders forget to start the app | One-tap start; the app keeps the screen on and the last settings |
| Too few riders to confirm hazards | Repeat rides by the same fleet count as separate rides; state N honestly |
| GCC cannot act within the pilot | Report detection-to-repair time as "not measured" rather than guess |
| Phone battery | GPS and motion use battery; riders charge on the bike (USB) during long shifts |
