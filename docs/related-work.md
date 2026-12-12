# Related work

BumpAhead does not claim to be the first to find potholes with a phone. It builds on the work
below. Entries marked `TODO(cite)` were written from memory and must be checked against the
original source (authors, year, venue, link) before the submission.

## Phone and vehicle sensing of road surface

- **Pothole Patrol.** Eriksson, J., Girod, L., Hull, B., Newton, R., Madden, S., Balakrishnan, H.
  "The Pothole Patrol: Using a Mobile Sensor Network for Road Surface Monitoring." MobiSys 2008.
  Accelerometers and GPS in taxis in Boston; classifies potholes from other road events.
  TODO(cite): verify author list, pages, DOI.
- **Nericell.** Mohan, P., Padmanabhan, V. N., Ramjee, R. "Nericell: Rich Monitoring of Road and
  Traffic Conditions using Mobile Smartphones." SenSys 2008. Phones on Bangalore roads detect bumps,
  braking and honking, with orientation-independent accelerometer maths, as BumpAhead does.
  TODO(cite): verify.
- **Street Bump.** A City of Boston app (around 2012) that let drivers report bumps automatically
  from their phones. Known lesson: data came mostly from neighbourhoods with more smartphone users.
  TODO(cite): find the City of Boston page or a published evaluation.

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
  BumpAhead fine-tunes YOLO11n. TODO(cite): add the citation Ultralytics asks for.
- **Road-AI (2026).** The owner's earlier camera-only detector in this repository's history. Its
  model is the "previous baseline" in E2.

Camera-only systems degrade at night and when water fills a pothole. BumpAhead uses the camera only
to label and photograph hazards the motion sensor already found.

## Crowd-reported hazards in navigation apps

- Navigation apps let drivers report hazards by hand while driving. TODO(cite): name the apps and
  their hazard-report features from their own help pages.

BumpAhead needs no manual report, and is a crash-prevention tool, not a navigation tool.

## Warning timing

- **Perception-reaction time.** BumpAhead uses 1.5 s (`T_REACT` in `config.py`). TODO(cite): a
  road-design or human-factors source for the 1.5 s value.
- **Braking.** 3.0 m/s² (`A_DECEL`) is a chosen comfortable deceleration for a two-wheeler, not a
  measured value. TODO(cite): a source on two-wheeler braking deceleration.

## Road safety evidence for India

- TODO(cite): MoRTH, *Road Accidents in India* (latest edition): share of deaths that were
  two-wheeler occupants, and pothole-related crashes and deaths, with table numbers.
