# Open hazard feed

BumpAhead publishes its confirmed hazards in two open formats, so systems that already exist can
use them. **No integration exists today.** The feed is designed to feed them; each would need its
owner's agreement and work on their side.

| Endpoint | Format |
|---|---|
| `GET /api/feed/hazards.geojson` | GeoJSON FeatureCollection (RFC 7946), media type `application/geo+json` |
| `GET /api/feed/hazards.csv` | CSV with a header row |

Code: [`bumpahead/feed.py`](../bumpahead/feed.py), [`bumpahead/server/routes/feed.py`](../bumpahead/server/routes/feed.py).

## What is in it

Confirmed hazards only. Candidates (one rider so far) and retired hazards (likely repaired) are
left out. Rows are sorted by danger, highest first.

| Field | Type | Meaning |
|---|---|---|
| `id` | integer | Hazard id. Kept stable across rebuilds where possible, but not guaranteed forever |
| `lat`, `lon` | number | WGS 84, 6 decimals. Median of the bump positions (phone GPS: expect several metres of error) |
| `type` | text | `pothole`, `speed_breaker` or `other` (manhole, joint, rough patch). From pillion markers, else the camera label, else `pothole` |
| `danger` | integer 0–100 | Heuristic danger to two-wheeler riders: severity × riders × night/rain ([algorithms.md](algorithms.md)). Not a validated crash model |
| `severity` | number 0–1 | Median jolt size scaled to `S_REF` |
| `sessions_hit` | integer | Separate rides that jolted on it |
| `first_seen`, `last_seen` | text | UTC, ISO 8601 (`2026-12-13T14:05:00Z`) |
| `status` | text | Always `confirmed` in the feed |
| `heading_deg` | number or empty | Direction of travel when hit, degrees from north. A pothole on one carriageway is not reported for the other |
| `photo_url` | URL or empty | Camera frame that labelled it, if any |
| `crash_cluster_m` | number or empty | Only present when recorded crash data was imported (`bumpahead import-crashes`): distance to the nearest crash cluster within 100 m |

GeoJSON puts the fields in each feature's `properties` (lat/lon are in `geometry`). Feed-level
details sit in a top-level `properties` member:

```json
{"type": "FeatureCollection",
 "properties": {"schema_version": "1", "generated_at": "2026-12-13T14:05:00Z",
                "licence": null, "source": "BumpAhead", "docs": "docs/data-feed.md"},
 "features": [{"type": "Feature", "id": 5,
               "geometry": {"type": "Point", "coordinates": [<lon>, <lat>]},
               "properties": {"id": 5, "type": "pothole", "danger": <0-100>, "...": "..."}}]}
```

Example CSV (shape only, placeholders in angle brackets):

```
id,lat,lon,type,danger,severity,sessions_hit,first_seen,last_seen,status,heading_deg,photo_url
5,<lat>,<lon>,pothole,<0-100>,<0-1>,<rides>,<UTC time>,<UTC time>,confirmed,<degrees>,
```

## Update frequency

The feed is computed on request from the live database. Hazards are rebuilt after every finished
ride, so the feed is never older than the last ride. A consumer polling once an hour is plenty.

## Licence

The feed is published under **CC BY 4.0** (<https://creativecommons.org/licenses/by/4.0/>):
anyone, including the city and navigation apps, may reuse it with credit to BumpAhead. The value
is `FEED_LICENCE` in [`bumpahead/config.py`](../bumpahead/config.py) and appears as `licence` in
every feed file (D21). The feed holds hazard points derived from riders' jolts, not OpenStreetMap
data, so ODbL does not apply to it.

## Designed to feed

| System | What it could take | Status |
|---|---|---|
| Greater Chennai Corporation complaints (Namma Chennai app, helpline 1913) and repair workflow | The fix-first list (CSV or printed, grouped by ward or 1 km cell) and the "Send to the city" message | Not integrated; format compatible via GeoJSON/CSV |
| Namma Salai (Tamil Nadu Highways Department app for complaints on state roads, launched Nov 2023) | Confirmed hazards as pre-filled complaints | Not integrated; format compatible via GeoJSON/CSV |
| Navigation apps such as MapmyIndia's | Hazard points with type and direction for voice alerts | Not integrated; format compatible via GeoJSON/CSV |
| Road safety dashboards, such as those of CoERS at IIT Madras | A hazard layer, cross-checked with crash locations | Not integrated; format compatible via GeoJSON/CSV |

Names checked on 17 Dec 2026: Namma Salai belongs to the Tamil Nadu Highways Department, not GCC
(Citizen Matters, https://citizenmatters.in/explainer-how-citizens-can-report-potholes-and-shoddy-roads-in-chennai/).
GCC takes complaints through the Namma Chennai app and 1913. No source was found for an "IIT
Madras Integrated Road Safety Dashboard", so the pitch names no specific dashboard.

## Ward grouping of the fix-first list

The printable list (`/api/report.html`) groups hazards by GCC ward when the owner places a ward
boundary file at `data/boundaries/gcc_wards.geojson` and installs the optional `wards` extra
(`pip install -e ".[wards]"`, which adds shapely). Without the file it groups by 1 km grid cells
and says so on the page. BumpAhead never downloads boundaries itself. When a file is added, record
its source and licence in [CREDITS.md](../CREDITS.md).
