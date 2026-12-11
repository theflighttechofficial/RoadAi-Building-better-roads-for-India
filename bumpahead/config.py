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

APP_VERSION = "0.1.0"

# --- Paths -----------------------------------------------------------------------------------
ROOT_DIR = Path(__file__).resolve().parent.parent
WEB_DIR = ROOT_DIR / "web"
DATA_DIR = ROOT_DIR / "data"
SAMPLE_DIR = DATA_DIR / "sample"
MEDIA_DIR = Path(os.environ.get("BUMPAHEAD_MEDIA", DATA_DIR / "media"))
DB_PATH = Path(os.environ.get("BUMPAHEAD_DB", DATA_DIR / "bumpahead.db"))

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

# --- Camera verification (PLAN 6.7) ---------------------------------------------------------
VERIFY_FRAME_OFFSETS_S = (-0.8, -0.55, -0.3, -0.05, 0.2)  # chosen: 5 frames, t-0.8 .. t+0.2 s
VERIFY_MIN_CONF = 0.25  # chosen: detections below this are ignored

# --- Evaluation (PLAN 7) --------------------------------------------------------------------
MARKER_MATCH_S = 1.5  # chosen: E1 event-to-marker match window
FALSE_WARN_RADIUS_M = 15.0  # chosen: E4 a warning with no logged pothole within this is false
APPROACH_WINDOW_M = 50.0  # chosen: E5 approach speed measured over the 50 m before a hazard

# Names exported to the web app through GET /api/config.
_PUBLIC = [
    "APP_VERSION",
    "GRAVITY_ALPHA",
    "BASELINE_WINDOW_S",
    "A_MIN",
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
]


def public_config() -> dict[str, object]:
    """Return the constants the web app needs, keyed by name."""
    g = globals()
    return {name: g[name] for name in _PUBLIC}
