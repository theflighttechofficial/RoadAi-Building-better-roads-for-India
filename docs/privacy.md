# Privacy by design

What BumpAhead collects, why, where it goes, how long it stays and how to delete it. One page.
This is a design note, not legal advice.

## Two consent levels

A rider chooses a level on the first-run screen of the Ride page, in English or Tamil. The choice
is stored on the phone with the consent text version (`CONSENT_VERSION` in
[`bumpahead/config.py`](../bumpahead/config.py)). When the text changes, the version goes up and
the phone asks again. Every ride records the level and version it was made under.

**During the December 2026 field trial** the consent screen preselects Field-trial, because
E3–E5 and replay need tracks (D19). The rider still reads both levels and taps Continue, and can
change the level at any time. A public release sets `CONSENT_DEFAULT = "rider"` in
`bumpahead/config.py`.

| | **Rider** (default for public use) | **Field-trial participant** (opt-in; preselected during the trial) |
|---|---|---|
| Who | Anyone using BumpAhead for warnings | People who joined a test ride (the owner's Ride 1 and Ride 2 use this level) |
| Bump events (time, position, speed, heading, size of the jolt) | Yes | Yes |
| Clean passes (hazard id, time, speed) | Yes, worked out on the phone | Yes (phone and server) |
| Warning log (where a warning played, and the HEARD tap) | Yes | Yes |
| Pillion marker taps (time, position, type) | Yes | Yes |
| GPS track (1 point a second) | **No** | Yes, minus 200 m at the start and end of every ride |
| Raw motion samples | **No** | Yes, in `collect` mode only |
| Video | **No** | Only if switched on, in `collect` mode |
| Ride length | One number per ride, sent at the end | Same |

The server enforces this: a Rider-level session that sends a track, raw motion or video gets
HTTP 403 and nothing is stored (`store.check_consent`).

## Why each item is needed

- **Bump events** are the hazard evidence. They describe the road, not the trip.
- **Clean passes** let the map retire repaired hazards. At the Rider level the phone applies the
  clean-pass rule itself (`web/js/warner.js` `CleanPasser`, mirrored in
  [`bumpahead/warn.py`](../bumpahead/warn.py)), so no route has to leave the phone.
- **Warning logs and HEARD taps** measure whether warnings work (evaluation E4 and E5).
- **Tracks, raw motion and video** are only needed to test and tune the system, so they are
  limited to people who agreed to take part in a trial.

## Where it is stored, and for how long

- On the phone: in the browser's storage until it is uploaded, then removed from the upload queue.
  "Download ride data" saves a copy only if the rider asks for it.
- On the server: one SQLite database and one media folder per ride, on the machine that runs
  `bumpahead serve`. No third-party analytics, fonts or scripts. Server logs hold method, path,
  status and time taken; no IP addresses, no request bodies.
- **Retention:** `bumpahead purge --older-than 30` deletes raw tracks, raw motion and video of
  rides that ended more than 30 days ago (`RETENTION_DAYS`). Before a track goes, the clean passes
  it proved are kept as small clean-pass rows, so the map stays correct. Hazards, bump events,
  markers and warning logs stay. Run it daily (cron or Task Scheduler) in a pilot.

## How to delete

- **On the phone:** Ride page, "Delete my data". It calls `DELETE /api/devices/{device_id}`, which
  removes every ride from that anonymous device, its rows and media files, then rebuilds the map.
  A hazard only that phone found disappears.
- The device id is a random UUID made in the browser. There are no accounts, names or phone
  numbers anywhere in BumpAhead.

## Mapping to the DPDP Act 2023

The Digital Personal Data Protection Rules 2025 were notified on 13 Nov 2025.
Most duties (Rules 3, 5–16, 22 and 23) apply 18 months later, from 13 May 2027
([evidence.md](evidence.md) E10). This is a design note, not legal advice.

| DPDP duty | How BumpAhead meets it by design |
|---|---|
| Notice | First-run consent screen says what each level sends and how long it stays, in English and Tamil |
| Consent | Rider level is the default for public use (the Dec 2026 field trial preselects Field-trial, D19); the rider confirms the level on the consent screen; the level and text version are stored with every ride |
| Purpose limitation | Data is used for hazard warnings, the city list and the evaluation only; the open feed carries confirmed hazards, not rides |
| Data minimisation | Rider level sends no route, no raw motion and no video; clean passes are worked out on the phone; 200 m trim at ride start and end |
| Retention and erasure | `bumpahead purge` (30 days by default) and "Delete my data" (by anonymous device id) |
| Security safeguards | HTTPS only for the ride page; input checks on every upload; CORS off by default; no IP logging |
| Grievance contact | Not needed for the owner's own test rides. Before any pilot starts, the pilot partner names a contact and email, and it is shown on the consent screen; no pilot starts without it |

Whether a random device id with ride data is "personal data" under the Act depends on how it could
be linked to a person. BumpAhead treats it as if it were.
