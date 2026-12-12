# Pilot plan

A 4-week pilot on one Chennai corridor, then a plan for running BumpAhead after the pilot. Costs
marked TODO(cost) are filled with real quotes before the pitch; nothing here is a measured result.

## Who deploys it

| Deployer | Role | What they get | What they give |
|---|---|---|---|
| Greater Chennai Corporation (GCC), one zone | Fixes hazards | Weekly fix-first list (CSV and printable page) for the zone, ranked by danger to two-wheelers, with location, evidence and photos | One engineer contact; reports which hazards were repaired and when |
| A delivery fleet or two-wheeler taxi operator | Riders | Warnings for their riders on daily routes | 20–50 riders who mount phones on their usual routes |
| A college NSS or road-safety club | Volunteers | Field experience, certificate | Field-log measurements, pillion marking on test rides |
| The BumpAhead team | Operator | | Server, support, weekly report, evaluation |

We do not claim any integration with GCC systems today. During the pilot the list is shared as a
file. Feeding the GCC complaint system is a question for after the pilot.

## Four weeks

| Week | Work | Measured |
|---|---|---|
| 0 (before) | Pick the corridor with GCC. Walk it and fill the field log. Recruit riders. Brief riders on safety ([privacy-safety.md](privacy-safety.md)) | Potholes on the corridor (field log) |
| 1 | Riders in `collect` mode only: build the map. No warnings yet | Hazards found per km; share confirmed by a second rider; E1 on pillion-marked rides |
| 2 | Warnings on for half the riders (`ride`), off for the other half (`ride_control`); swap mid-week | E4 lead time; E5 approach speed, paired by hazard |
| 3 | Same as week 2. First fix-first list to GCC | Days from first detection to repair; retired hazards checked against GCC's repair list |
| 4 | Warnings on for all. Rider survey. Final report | Near misses (self-reported), rider acceptance, false warnings per km |

**Success measures, agreed before the pilot starts:** median days from detection to repair;
change in approach speed with warnings (E5, with CI and N); false warnings per km; share of riders
still using the app in week 4.

## Cost

| Item | Pilot (4 weeks) | After the pilot (per month) |
|---|---|---|
| Rider phone | ₹0: riders' own phones | ₹0 |
| Handlebar mounts | TODO(cost) per mount × riders without one | |
| Server (small virtual machine, HTTPS) | TODO(cost) | TODO(cost) |
| Domain name | TODO(cost) | TODO(cost) per year |
| People | Volunteers + the team | Part-time maintainer: TODO(cost) |

There is no hardware to install and no survey vehicle. Data is small: a jolt is under 100 bytes and
a 1 Hz GPS track a few kB per km.

## After the pilot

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
