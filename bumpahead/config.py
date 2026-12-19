"""All thresholds and constants for BumpAhead.

Every value has a comment saying where it came from:
- "chosen"      : a starting value picked by hand, documented in docs/algorithms.md
- "calibrate"   : starting value that must be calibrated on Ride 1 (E1) and updated here
- "literature"  : from published sources (cited in docs/algorithms.md)

The web app reads these same values from GET /api/config, so the Python reference
implementations (bumps.py, warn.py) and the JS mirrors never drift apart.
"""

from __future__ import annotations

import os
from pathlib import Path

APP_VERSION = "0.4.0"

# --- Paths -----------------------------------------------------------------------------------
ROOT_DIR = Path(__file__).resolve().parent.parent
WEB_DIR = ROOT_DIR / "web"
DATA_DIR = ROOT_DIR / "data"
SAMPLE_DIR = DATA_DIR / "sample"
MEDIA_DIR = Path(os.environ.get("BUMPAHEAD_MEDIA", DATA_DIR / "media"))
DB_PATH = Path(os.environ.get("BUMPAHEAD_DB", DATA_DIR / "bumpahead.db"))
RESULTS_DIR = Path(os.environ.get("BUMPAHEAD_RESULTS", ROOT_DIR / "eval" / "results"))

# --- Server limits and hardening -----------------------------------------------------------
MAX_BATCH_ITEMS = 5000  # chosen: rows per upload batch (30 s of data is far below this)
MAX_MOTION_SAMPLES = 20000  # chosen: raw motion samples per chunk (~5 min at 60 Hz)
VIDEO_CHUNK_MAX_MB = float(os.environ.get("BUMPAHEAD_VIDEO_CHUNK_MAX_MB", "50"))  # chosen
EARLIEST_T = 1767225600.0  # 2026-01-01T00:00:00Z: no valid BumpAhead data is older
FUTURE_SLACK_S = 300.0  # chosen: phone clocks may run up to 5 min fast
MAX_SPEED_MPS = 70.0  # chosen: 252 km/h, rejects GPS glitches
CORS_ORIGINS = [o.strip() for o in os.environ.get("BUMPAHEAD_CORS", "").split(",") if o.strip()]

# --- Sensing: bump detector (PLAN 6.1) -------------------------------------------------------
GRAVITY_ALPHA = 0.9  # chosen: low-pass factor for the gravity estimate at ~60 Hz
BASELINE_WINDOW_S = 5.0  # chosen: rolling window for median/MAD of |a_v|
A_MIN = 4.0  # calibrate: absolute floor for a bump, m/s^2
K_MAD = 6.0  # calibrate: bump threshold = median + K_MAD * MAD
SPEED_GATE_KMH = 8.0  # chosen: below this speed nothing is detected or warned (walking, stops)
REFRACTORY_S = 1.0  # chosen: no second event within this time after an event
FEATURE_WINDOW_S = 0.4  # chosen: peak / p2p are measured in +/- this window around the trigger
BASELINE_MIN_SAMPLES = 30  # chosen: no detection until ~0.5 s of baseline exists
GPS_MAX_AGE_S = 5.0  # chosen: a GPS fix older than this does not open the speed gate

# --- Upload and privacy (PLAN 6.1) ----------------------------------------------------------
UPLOAD_INTERVAL_S = 30  # chosen
TRACK_HZ = 1.0  # chosen: track points are downsampled to 1 Hz
PRIVACY_TRIM_M = 200.0  # chosen: drop track points within 200 m of session start and end
# Consent levels (ADDENDUM_C change 6, docs/privacy.md). Bump the version whenever the consent
# text changes, so phones ask again.
CONSENT_LEVELS = ["rider", "trial"]
CONSENT_VERSION = "2"  # 2 (18 Dec 2026): Field-trial preselected, "recommended" label removed
# chosen (D19): level preselected on the consent screen. "trial" during the Dec 2026 field
# trial, because E3-E5 and replay need tracks (Ride 1 used "rider" and has none). The rider still
# taps Continue on the screen that explains both levels. Set to "rider" for a public release.
CONSENT_DEFAULT = "trial"
# chosen (D18 follow-up, 18 Dec 2026): the vehicle the phone rides on, picked on the ride start
# screen. Every evaluation result is split by it. The bump thresholds were set for two-wheelers
# (handlebar mount); a car damps jolts, so a car session is a proxy, never a two-wheeler result.
VEHICLE_TYPES = ["two_wheeler", "car", "bicycle"]
# Label used in results and docs for each vehicle type.
VEHICLE_LABELS = {"two_wheeler": "two-wheeler", "car": "car proxy", "bicycle": "bicycle"}
# chosen: `bumpahead purge` default. Raw tracks, motion and video older than this are deleted.
RETENTION_DAYS = 30

# --- Hazard rebuild (PLAN 6.3) --------------------------------------------------------------
CLUSTER_EPS_M = 12.0  # chosen: DBSCAN radius; covers typical phone GPS error (5-10 m)
CLUSTER_MIN_SAMPLES = 1  # chosen: a single bump makes a candidate hazard
HEADING_SPLIT_DEG = 60.0  # chosen: events further apart in heading become separate hazards
CLEAN_PASS_RADIUS_M = 8.0  # chosen: track must pass within this distance of a hazard
CLEAN_PASS_HEADING_DEG = 45.0  # chosen: and be heading the same way
CLEAN_PASS_NO_BUMP_M = 15.0  # chosen: with no bump from that session within this distance
CONFIRM_MIN_SESSIONS = 2  # chosen: confirmed once two separate rides hit it
CONFIRM_MIN_CONF = 0.5  # chosen
CAMERA_CONFIRM_CONF = 0.5  # chosen: a camera label this confident also confirms
RETIRE_MIN_CLEAN = 3  # chosen: at least three clean passes before retiring
RETIRE_MAX_CONF = 0.3  # chosen

# --- Danger score (PLAN 6.4) — heuristic, not a validated crash model ------------------------
S_REF = 15.0  # calibrate: median peak (m/s^2) that counts as maximum severity
EXPOSURE_SESSIONS = 5  # chosen: exposure saturates at this many riders hitting it
NIGHT_FACTOR = 0.3  # chosen: extra weight if any hit was at night
WET_FACTOR = 0.3  # chosen: extra weight if any hit was in rain
# chosen: five equal bands of the 0-100 danger score for the map and list. Every colour is
# shown with its number and label, so the bands never rely on colour alone.
DANGER_BANDS = [20, 40, 60, 80]  # lower bounds of levels 2..5
DANGER_LABELS = ["Low", "Guarded", "Elevated", "High", "Severe"]
NIGHT_SUN_ELEVATION_DEG = -0.833  # literature: sun below this elevation = after sunset (astral)

# --- Warnings (PLAN 6.5) --------------------------------------------------------------------
T_REACT = 1.5  # literature: rider perception-reaction time, s
A_DECEL = 3.0  # chosen: comfortable two-wheeler braking, m/s^2
GPS_BUFFER_M = 10.0  # chosen: covers typical phone GPS error
D_MIN_M = 40.0  # chosen: never warn later than this distance
SPEED_SMOOTH_S = 3.0  # chosen: speed is averaged over the last 3 s
AHEAD_BEARING_DEG = 30.0  # chosen: hazard must be within this angle of rider heading
SAME_DIRECTION_DEG = 60.0  # chosen: hazard heading must match rider heading (same carriageway)
WARN_COOLDOWN_S = 60.0  # chosen: do not repeat a warning for the same hazard within this time
SIDE_BAND_M = 1.5  # chosen: cross-track offset beyond +/- this is left/right, else centre
SIDE_MAX_ACCURACY_M = 8.0  # chosen: no side hint when GPS accuracy is worse than this
HAZARD_SYNC_S = 120  # chosen: phone refreshes hazards every 2 minutes
HEARD_WINDOW_S = 10  # ADDENDUM_C: HEARD button stays up this long after a played warning

# --- Hazard type from pillion markers (ADDENDUM_C change 2) ----------------------------------
MARKER_TYPES = ["pothole", "speed_breaker", "other"]
MARKER_HAZARD_M = 15.0  # chosen: a marker within this distance of a hazard votes on its type
# Camera label -> hazard type when no marker votes. crack is a rough surface: "other".
TYPE_FROM_LABEL = {"pothole": "pothole", "speed_breaker": "speed_breaker", "crack": "other"}

# --- Camera verification (PLAN 6.7) ---------------------------------------------------------
VERIFY_FRAME_OFFSETS_S = (-0.8, -0.55, -0.3, -0.05, 0.2)  # chosen: 5 frames, t-0.8 .. t+0.2 s
VERIFY_MIN_CONF = 0.25  # chosen: detections below this are ignored (Ultralytics' default)
# The model ml/select_model.py picked (a copy of the best trained one; .onnx also works).
VERIFY_WEIGHTS = Path(os.environ.get("BUMPAHEAD_WEIGHTS",
                                     ROOT_DIR / "ml" / "weights" / "bumpahead_camera.pt"))
# Per-class confidence thresholds chosen on validation by ml/operating_point.py (precision >=
# 0.8). When the file or a class is missing, VERIFY_MIN_CONF applies.
CAMERA_THRESHOLDS = ROOT_DIR / "eval" / "results" / "e2_thresholds.json"
# Camera model classes. RDD2022 D00/D10/D20 are merged into "crack", D40 is "pothole" (PLAN 6.7).
# speed_breaker is only added if enough Chennai frames get labelled.
CAMERA_CLASSES = ["pothole", "crack"]

# --- Open feed and city outputs (ADDENDUM_C changes 3 and 4) ---------------------------------
FEED_SCHEMA_VERSION = "1"
FEED_LICENCE = "CC BY 4.0"  # chosen 19 Dec 2026, owner delegated (D21): reuse with credit
WARD_BOUNDARIES = DATA_DIR / "boundaries" / "gcc_wards.geojson"  # optional, owner supplies
GRID_CELL_M = 1000.0  # chosen: fix-first list groups by 1 km cells when no ward file exists
# Greater Chennai Corporation contact for "Send to the city". Empty until the owner checks them
# on GCC's official site. Never fill these from memory.
CITY_WHATSAPP = ""  # digits with country code, e.g. 91XXXXXXXXXX
CITY_X_HANDLE = ""  # without @

# --- Crash cross-check (ADDENDUM_C change 5) ---------------------------------------------------
CRASH_CLUSTER_EPS_M = 100.0  # ADDENDUM_C: DBSCAN radius for recorded crash points
CRASH_CLUSTER_MIN = 2  # chosen: at least two crashes make a cluster
CRASH_NEAR_M = 100.0  # chosen: a hazard this close to a clustered crash point is flagged

# --- Evaluation (PLAN 7) --------------------------------------------------------------------
MARKER_MATCH_S = 1.5  # chosen: E1 event-to-marker match window
APPROACH_MAX_M = 150.0  # chosen: E5 / Compare chart window, about 3x d_warn at 40 km/h
APPROACH_BIN_M = 10.0  # chosen: distance bin of the approach speed profile
EVAL_MAP_MATCH_M = 15.0  # chosen (E3): field pothole matches a hazard this close (eps + GPS)
PASS_M = 15.0  # chosen (E4): a ride "passes" a hazard if its track comes this close
AB_NEAR_M = 30.0  # chosen (E5): speed measured over the last 30 m before the hazard...
AB_FAR_M = (100.0, 150.0)  # ...compared with the speed 100-150 m before it (the rider's cruise)
BOOTSTRAP_N = 10000  # chosen (E5): bootstrap resamples for the 95 % confidence interval
BOOTSTRAP_SEED = 42  # fixed, so the interval is the same on every run
# chosen: calibration grid around the defaults (A_MIN 4, K_MAD 6). Wide enough to show the
# precision/recall trade-off on a pillion-marked ride. `bumpahead calibrate` only reports;
# it never edits this file.
CALIBRATE_A_MIN = [2.0, 3.0, 4.0, 5.0, 6.0, 8.0]
CALIBRATE_K_MAD = [3.0, 4.0, 5.0, 6.0, 7.0, 8.0, 10.0]
SYNTHETIC_APP_VERSION = "synthetic-demo"  # app_version stamped on generated rides
FALSE_WARN_RADIUS_M = 15.0  # chosen: E4 a warning with no logged pothole within this is false
APPROACH_WINDOW_M = 50.0  # chosen: E5 approach speed measured over the 50 m before a hazard
HARD_JOLT_PEAK = 12.0  # calibrate: E5 a bump event with peak >= this (m/s^2) is a hard jolt
HARD_JOLT_RADIUS_M = 15.0  # ADDENDUM_C: hard jolts counted within 15 m of a confirmed hazard
# chosen (D19): E5 scores only hazards inside the stored A/B segment (`bumpahead segment`): within
# this many metres of the straight line between its two ends. Wide enough for both carriageways
# and GPS error; narrow enough to leave out parallel streets.
AB_SEGMENT_HALF_WIDTH_M = 50.0
# Ride 2 protocol (D19, docs/ride-day.md): a 1-2 km A/B segment with at least 4 confirmed hazards.
AB_SEGMENT_MIN_M, AB_SEGMENT_MAX_M = 1000.0, 2000.0
AB_MIN_HAZARDS = 4
# Mobile data price for the rupee cost per km (eval_data_cost). Source: docs/evidence.md row E6,
# TRAI press release No. 127 of 2026: average revenue per GB of wireless data was Rs 8.97 in
# 2024-25 (the earlier 9.11 was not found in any source). verified: no -- the owner checks it.
DATA_PRICE_INR_PER_GB = 8.97
DATA_PRICE_SOURCE = "TRAI press release 127/2026, 2024-25 (docs/evidence.md E6, verified: no)"

# Names exported to the web app through GET /api/config.
_PUBLIC = [
    "APP_VERSION",
    "GRAVITY_ALPHA",
    "BASELINE_WINDOW_S",
    "A_MIN",
    "DANGER_BANDS",
    "DANGER_LABELS",
    "K_MAD",
    "SPEED_GATE_KMH",
    "REFRACTORY_S",
    "FEATURE_WINDOW_S",
    "BASELINE_MIN_SAMPLES",
    "GPS_MAX_AGE_S",
    "UPLOAD_INTERVAL_S",
    "TRACK_HZ",
    "PRIVACY_TRIM_M",
    "T_REACT",
    "A_DECEL",
    "GPS_BUFFER_M",
    "D_MIN_M",
    "SPEED_SMOOTH_S",
    "AHEAD_BEARING_DEG",
    "SAME_DIRECTION_DEG",
    "WARN_COOLDOWN_S",
    "SIDE_BAND_M",
    "SIDE_MAX_ACCURACY_M",
    "HAZARD_SYNC_S",
    "HEARD_WINDOW_S",
    "RETENTION_DAYS",
    "CLEAN_PASS_RADIUS_M",
    "CLEAN_PASS_HEADING_DEG",
    "CLEAN_PASS_NO_BUMP_M",
    "CONSENT_LEVELS",
    "CONSENT_VERSION",
    "CONSENT_DEFAULT",
    "VEHICLE_TYPES",
    "MARKER_TYPES",
    "CITY_WHATSAPP",
    "CITY_X_HANDLE",
    "NIGHT_FACTOR",
    "WET_FACTOR",
]


def public_config() -> dict[str, object]:
    """Return the constants the web app needs, keyed by name."""
    g = globals()
    return {name: g[name] for name in _PUBLIC}
