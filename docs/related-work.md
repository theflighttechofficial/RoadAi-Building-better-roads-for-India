# Related work

BumpAhead does not claim to be the first to find potholes with a phone. It builds on the work
below. Entries were checked against search results on 17 Dec 2026; links are given so the owner
can open each one.

## Phone and vehicle sensing of road surface

- **Pothole Patrol.** Eriksson, J., Girod, L., Hull, B., Newton, R., Madden, S., Balakrishnan, H.
  "The Pothole Patrol: Using a Mobile Sensor Network for Road Surface Monitoring." MobiSys 2008.
  Accelerometers and GPS in taxis in Boston; classifies potholes from other road events.
  MobiSys '08, Breckenridge, Colorado, 17–20 June 2008. DOI 10.1145/1378600.1378605 (check in the
  ACM Digital Library). Paper: https://people.cs.rutgers.edu/~badri/553dir/papers/sensor/mobisys08.pdf
- **Nericell.** Mohan, P., Padmanabhan, V. N., Ramjee, R. "Nericell: Rich Monitoring of Road and
  Traffic Conditions using Mobile Smartphones." SenSys 2008. Phones on Bangalore roads detect bumps,
  braking and honking, with orientation-independent accelerometer maths, as BumpAhead does.
  ACM SenSys 2008, Raleigh, NC, pages 323–336. Project page:
  https://www.microsoft.com/en-us/research/project/nericell/
- **Street Bump.** A City of Boston app that used a phone's accelerometer and GPS to find bumps
  while people drove (alpha 2011, current version 2012). The City found the largest cause of bumps
  was sunk manhole covers, not potholes. City of Boston, New Urban Mechanics:
  https://www.boston.gov/departments/new-urban-mechanics/street-bump. A known critique, often
  repeated, is that data came mostly from areas with more smartphone users; we found no primary
  source for it, so the pitch does not quote it.

What BumpAhead adds: these systems report to a city. BumpAhead also sends confirmed hazards back to
riders as speed-timed, direction-aware warnings, retires hazards from clean passes, ranks by danger
to two-wheelers, and measures whether warnings change approach speed (E5).

## Camera-based road damage detection

- **RDD2022.** Arya, D., Maeda, H., Sekimoto, Y., Omata, H., Ghosh, S. K., Toshniwal, D., et al.
  "RDD2022: A multi-national image dataset for automatic Road Damage Detection." arXiv:2209.08538
  (2022). Dataset: figshare, doi:10.6084/m9.figshare.21431547. 47,420 images from six countries,
  including India; classes D00, D10, D20 (cracks) and D40 (pothole). Verified on the figshare record
  on 12 Dec 2026. Used for BumpAhead's camera model.
- **YOLO.** Ultralytics YOLO11 (software, AGPL-3.0), https://github.com/ultralytics/ultralytics.
  BumpAhead fine-tunes YOLO11n and YOLO26n and uses YOLO26n. Ultralytics asks for this citation:
  Jocher, G., Qiu, J. *Ultralytics YOLO11*, version 11.0.0, 2024,
  https://github.com/ultralytics/ultralytics (https://docs.ultralytics.com/models/yolo11/).
- **Road-AI (2026).** The owner's earlier camera-only detector in this repository's history. Its
  model is the "previous baseline" in E2.

Camera-only systems degrade at night and when water fills a pothole. BumpAhead uses the camera only
to label and photograph hazards the motion sensor already found.

## Crowd-reported hazards in navigation apps

- MapmyIndia's navigation app gives voice and visual alerts for accident-prone zones, speed
  breakers, sharp curves and potholes, under a December 2021 MoU with MoRTH and IIT Madras; users and
  authorities can report road conditions ([evidence.md](evidence.md) E8).
- In Chennai, citizens report potholes on GCC roads through the Namma Chennai app or 1913, and on
  state highways through the Tamil Nadu Highways Department's Namma Salai app (Citizen Matters,
  https://citizenmatters.in/explainer-how-citizens-can-report-potholes-and-shoddy-roads-in-chennai/).

BumpAhead needs no manual report, and is a crash-prevention tool, not a navigation tool.

## Warning timing

- **Perception-reaction time.** BumpAhead uses 1.5 s (`T_REACT` in `config.py`): Green (2000)
  reports about 1.5 s for a surprise event and about 0.7–0.75 s when the event is fully expected
  ("How long does it take to stop?", *Transportation Human Factors* 2(3),
  https://doi.org/10.1207/STHF0203_2; [evidence.md](evidence.md) E15). A warned rider is closer to the
  expected case, so 1.5 s is a cautious choice.
- **Braking.** 3.0 m/s² (`A_DECEL`) is a chosen comfortable deceleration for a two-wheeler, not a
  measured value. No source is quoted for it; it only sets how early a warning plays, and E4
  measures the lead time riders actually got.

## Road safety evidence for India

- MoRTH, *Road Accidents in India 2024*: potholes 2,385 deaths of 1,77,175 (Table 3.5), 2.6 % of
  deaths in million-plus cities (Table 6.9), two-wheeler riders 46.2 % of deaths (Table 4.4).
  Details and link: [evidence.md](evidence.md) E1, E1b, E2.
