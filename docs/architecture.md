# Architecture

BumpAhead has three parts: a web app on the rider's phone, one server, and optional offline tools
(camera check, evaluation). There is no build step and no cloud service. The server is one Python
process with one SQLite file.

## Data flow

```mermaid
flowchart TB
  subgraph Phone["Rider phone: web/ride.html (ES modules, works offline)"]
    direction TB
    SEN["sensors.js<br/>devicemotion ~60 Hz, GPS 1 Hz"] --> BD["bumpdetector.js<br/>gravity filter, median+MAD threshold"]
    SEN --> WR["warner.js<br/>d_warn, ahead, same direction, cooldown"]
    HC[("IndexedDB<br/>hazard cache")] --> WR
    WR --> AU["audio.js<br/>Tamil / English clips"]
    BD --> OB[("IndexedDB outbox<br/>batch_id per batch")]
    WR --> OB
    WR --> CP["CleanPasser<br/>(in warner.js)"] --> OB
    MK["POTHOLE / SPEED BREAKER / OTHER<br/>+ HEARD (pillion)"] --> OB
  end

  OB -- "POST /api/sessions/{id}/events | markers | warnings | clean_passes<br/>+ track, motion, video at Field-trial level only<br/>{batch_id, items}" --> API
  API -- "GET /api/hazards?bbox&status=candidate,confirmed<br/>every 2 min" --> HC

  subgraph Server["Server: FastAPI + SQLite (bumpahead/)"]
    direction TB
    API["server/routes/*<br/>validation, limits, error JSON,<br/>consent check (403)"] --> ST["store.py<br/>idempotent inserts, 200 m privacy trim,<br/>purge, delete by device"]
    ST --> DB[("bumpahead.db<br/>session, trackpoint, bumpevent, marker,<br/>warning, clean_pass, detection,<br/>crash_point, upload_stat")]
    DB --> RB["hazards.py rebuild<br/>DBSCAN 12 m, heading split,<br/>clean passes, status, type,<br/>crash cross-check"]
    RB --> DG["danger.py<br/>severity × exposure × condition"]
    DG --> HZ[("hazard, hazardobservation")]
    HZ --> OUT["map.html (Send to the city), report.csv / .html<br/>(by ward or 1 km cell), replay.html, /api/stats"]
    HZ --> FEED["/api/feed/hazards.geojson | .csv<br/>open feed, confirmed only"]
  end

  subgraph Offline["Offline tools"]
    VID["Ride video"] --> VER["verify.py + YOLO11n<br/>5 frames per jolt"] --> DB
    DB --> EV["analysis/ E1, E3, E4, E5,<br/>data cost, trial summary<br/>eval/results/"]
    ML["ml/ RDD2022 India → YOLO11n<br/>(GPU machine)"] --> VER
  end
```

## Parts

| Part | Files | Notes |
|---|---|---|
| Ride screen | `web/ride.html`, `web/js/{sensors,bumpdetector,warner,audio,store,api}.js` | All rider state lives in one object in `ride.html`. Nothing needs a tap while moving |
| Python mirrors | `bumpahead/bumps.py`, `bumpahead/warn.py` | Same maths as the JS, including the phone-side clean-pass rule. Checked against `tests/fixtures/*.json` (pytest and `/tests.html`) |
| Server | `bumpahead/server/` | FastAPI. Errors are `{"error": {"code", "message"}}`. CORS off by default. Request log without personal data |
| Storage | `bumpahead/db.py`, `bumpahead/store.py` | SQLite through SQLModel. Uploads carry a `batch_id`; a repeated batch is ignored |
| Hazards | `bumpahead/hazards.py`, `bumpahead/danger.py` | Rebuilt from raw data every time, so a change of threshold never leaves stale state. Hazard ids are reused across rebuilds |
| City output | `web/map.html`, `bumpahead/report.py`, `bumpahead/areas.py` | Fix-first list as CSV and printable HTML, grouped by ward (optional boundary file) or 1 km cell. "Send to the city" builds a WhatsApp / X / share message; the person sends it |
| Open feed | `bumpahead/feed.py`, `server/routes/feed.py` | Confirmed hazards as GeoJSON and CSV ([data-feed.md](data-feed.md)). Designed to feed existing systems; no integration exists |
| Privacy | `server/routes/devices.py`, `store.purge`, `store.check_consent` | Rider / Field-trial consent levels, `DELETE /api/devices/{id}`, `bumpahead purge` ([privacy.md](privacy.md)) |
| Replay | `web/replay.html` | Plays a stored ride through the real `warner.js` with the real clips |
| Camera layer | `bumpahead/verify.py`, `ml/` | Optional and offline. Detector, frame reader and writer are injected, so tests need no model |
| Evaluation | `bumpahead/analysis/` | `bumpahead eval` writes `eval/results/`. Real rides only; a SYNTHETIC run when none exist |
| Settings | `bumpahead/config.py` | Every constant with the reason for its value. The phone reads them from `GET /api/config` |

## Offline behaviour

- The service worker (`web/sw.js`) caches the app shell, fonts, icons and voice clips, so the ride
  screen opens without network. `/api/` calls go to the network first and fall back to the cache.
- Every recorded row goes into the IndexedDB outbox first and is sent every 30 s. If a send fails,
  the outbox keeps it and tries again later, in order.
- The phone keeps the last hazard list, so warnings work without network.

## Deployment

One process: `bumpahead serve` (or `docker compose up`). For phones it needs HTTPS: a reverse proxy
with a certificate, or a Cloudflare quick tunnel for testing ([phone-testing.md](phone-testing.md)).
