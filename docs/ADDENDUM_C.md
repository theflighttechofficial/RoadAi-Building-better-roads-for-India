# ADDENDUM_C.md — strategy update: "rider-sourced hazard layer" (approach C)

> Saved here from the owner's pasted text so `PLAN.md` Section 12 can link to it.
> Note for this repo: the owner commits. Claude Code does not run `git commit`, so the
> "Commit after each change" line below is done by the owner.

Claude Code: this file updates `PLAN.md` and `ONESHOT.md` after the owner's research report
(`docs/research/BumpAhead_best_approach.pdf` — the owner will copy it there; read it if present).
Keep everything already built. These are **small, targeted additions**, not a rebuild.

**How to apply:** if ONESHOT.md is still running, finish the part in progress, then fold each change below
into the ONESHOT part named in brackets. If ONESHOT.md is finished, do the changes in order as a new pass.
Run `ruff` and all tests after each change. Commit after each change.
Then add a short Section 12 "Strategy C" to `PLAN.md` that links to this file.

---

## The one-line shift
BumpAhead stays a phone-sensor rider-warning system. It is now **pitched and packaged as a
rider-sourced hazard layer that feeds systems India already runs** (GCC complaints, Namma Salai,
Mappls-style navigation alerts, the IIT Madras Integrated Road Safety Dashboard), not as one more
standalone app. **Never claim an integration exists.** Use the words "designed to feed".

New tagline (homepage, README, idea doc, deck title):
> BumpAhead — riders' phones feel potholes, warn the riders behind, and feed the city's existing systems.

---

## Change 1 — Lead with the warnings-on vs warnings-off result, and log "heard / not heard"  [ONESHOT Parts 3.2, 5, 6]
1. **Ride screen, `ride` mode only:** after a warning plays, show a large **HEARD** button for the pillion
   for 10 seconds (pillion asks the rider; the rider never touches the phone). Log
   `heard = true` if tapped, `null` if not tapped (unknown, not "false"). Add `heard` to the `Warning`
   model, API, export and replay feed.
2. **E5 (`eval_ab.py`):** add hard-jolt count per run (bump events above a "hard" threshold, set in
   `config.py`, within 15 m of a confirmed hazard) and the heard rate (`heard / warnings played`, with N).
   Keep mean and minimum approach speed over the last 50 m as the headline numbers.
3. **Order of the story:** in `submission/deck_outline.md`, slide 2 = novelty **with** the on/off headline
   numbers (`TODO(result)` until real); in `submission/video_script.md`, the A/B result appears inside the
   first 20 seconds. Same in the idea doc's impact point.

## Change 2 — Pillion marks the hazard type  [ONESHOT Parts 2.5, 3.2, 5]
Replace the single MARK button with **three large buttons**: **POTHOLE**, **SPEED BREAKER**, **OTHER**
(manhole, joint, rough patch). Marker gets a `type` field.
- `calibrate` and E1 report precision/recall **per type**, and the false-positive rate split by type.
- Hazard `type` = majority marker type when markers exist, else camera label, else `pothole` for the voice
  clip. Speed breakers stay hazards (they hurt the same riders) but use the speed-breaker voice clip.
- Keep the buttons in the bottom half; each at least 25% of screen height.

## Change 3 — Open exports ("designed to feed")  [ONESHOT Part 2.3 / Part 3.4]
1. Endpoints (confirmed hazards only, retired excluded):
   - `GET /api/feed/hazards.geojson`
   - `GET /api/feed/hazards.csv`
   Fields: `id, lat, lon, type, danger, severity, sessions_hit, first_seen, last_seen, status,
   heading_deg, photo_url`. Include `schema_version` and `generated_at` in GeoJSON properties.
2. `docs/data-feed.md`: field definitions, update frequency, licence of the feed (**ASK owner**:
   suggest CC BY 4.0), example rows, and a "Designed to feed" table: GCC complaint workflow, Namma Salai,
   navigation apps such as Mappls, the Integrated Road Safety Dashboard hazard layer — each with
   "Status: not integrated; format compatible via GeoJSON/CSV".
3. **Ward list:** printable fix-first list grouped by ward **if** the owner drops a ward boundary file at
   `data/boundaries/gcc_wards.geojson` (point-in-polygon with `shapely`, optional dependency, credited).
   Without the file, group by a 1 km grid cell and say so on the page. Do not download boundaries
   automatically; record the source in `CREDITS.md` when the owner adds it.
4. README gets a section **"Designed to feed existing systems"** (no integration claims).

## Change 4 — "Send to the city" button  [ONESHOT Part 3.4]
In the hazard drawer on `map.html` (not on the ride screen):
- Builds a pre-filled message: hazard type, danger score, landmark-free coordinates, an OpenStreetMap link,
  first seen date, photo link if any, "Reported via BumpAhead".
- Options: **WhatsApp** (`https://wa.me/<number>?text=...`), **X** (`https://twitter.com/intent/tweet?text=...`
  with a handle), **Copy text**, and the **Web Share API** on phones.
- The GCC WhatsApp number and X handle come from `config.py` and are **empty by default**. **ASK owner** to
  verify and fill them from GCC's official site. With an empty number, WhatsApp opens the share picker
  (`https://wa.me/?text=...`). Never hardcode an unverified number or handle.
- Message text in English and Tamil (follow the language toggle; Tamil marked `TODO(ta-review)`).
- The rider sends it themselves. No automatic posting.

## Change 5 — Crash-spot cross-check (optional data, no fake data)  [ONESHOT Part 5]
- Add `bumpahead import-crashes PATH` that loads a CSV with at least `lat, lon` (optional `date, severity`)
  into a `CrashPoint` table, with the source recorded.
- If crash points exist: cluster them (DBSCAN, 100 m), and flag each hazard `near_crash_cluster` with the
  distance; show it in the drawer and in the feed; add a filter on the map.
- If none exist: the feature stays hidden, and README/pilot docs say "crash cross-check planned with eDAR
  data in a pilot". Do not generate or ship synthetic crash points outside tests.

## Change 6 — Privacy by design (DPDP-aware), one page  [ONESHOT Parts 2.3, 3.2, 6]
This changes what a normal rider uploads. Keep the research data path for the owner's trial rides.
1. **Two consent levels**, chosen on a first-run consent screen (English + Tamil, versioned):
   - **Rider (default):** uploads bump events, clean-pass observations and warning logs only.
     **No GPS tracks, no raw motion data, no video.**
   - **Field-trial participant:** explicit opt-in; also uploads 1 Hz tracks, raw motion windows and optional
     video for evaluation. Used for the owner's test rides (Ride 1 and Ride 2 must use this level).
2. **Clean passes on the phone:** move clean-pass detection for Rider mode onto the phone. `warner.js`
   already knows nearby hazards; when the rider passes a confirmed or candidate hazard (rules in PLAN.md
   6.3 step 4) with no bump, send a `clean_pass` observation (hazard id, time, speed). Mirror the rule in
   Python and share fixtures. Server-side clean-pass computation from tracks stays for trial sessions.
   The two paths must produce the same result on the shared fixtures.
3. Keep the 200 m trim at ride start and end for all uploads.
4. **Retention:** `bumpahead purge --older-than DAYS` deletes raw tracks, raw motion and video
   (default 30 days, in `config.py`); hazards and aggregated counts stay. Document it.
5. **Delete my data:** a button in ride settings calls `DELETE /api/devices/{device_id}`, which removes all
   rows for that anonymous device and triggers a rebuild. Test it.
6. No accounts, no names, no phone numbers anywhere.
7. `docs/privacy.md` (one page): what is collected at each level, why, where it is stored, how long,
   how to delete; a table mapping each design choice to DPDP Act 2023 duties (notice, consent, purpose
   limitation, data minimisation, retention and erasure, security safeguards, grievance contact).
   Note that the DPDP Rules were notified on 14 Nov 2025 with duties applying from 13 May 2027
   (checked: notified 13 Nov 2025, see evidence.md E10), and add "This is a design note, not legal advice."
8. Rider safety and legal note in `docs/privacy-safety.md`: no touch while riding; voice only; the pillion
   handles buttons; the Motor Vehicles (Driving) Amendment Regulations 2020 allow a fixed device used for
   navigation only, and the wording refers to the dashboard, so a handlebar mount is a grey area — state
   this plainly. Android recommended for collecting; Apple warns that motorcycle vibration can damage
   iPhone cameras, so use a damping mount and keep the camera optional (sources in evidence.md E11, E12).

## Change 7 — Data cost measured, not claimed  [ONESHOT Part 5]
Add `analysis/eval_data_cost.py`: bytes uploaded per km for Rider level vs Field-trial level, from real
sessions (server logs request body sizes per session; add that). Output `eval/results/data_cost.csv`.
The README and deck use only this measured number. Rupee cost per km = measured MB/km × ₹ per GB, with
the ₹/GB figure taken from `docs/evidence.md` and its source.

## Change 8 — Evidence file and pitch content  [ONESHOT Part 6]
1. Create `docs/evidence.md`: every external figure used anywhere, with source name, URL, date and a
   `verified: yes/no` column. Seed it from the owner's report (Sections "Indian riders", "Cost
   effectiveness", "Government fit", "Risks"). Include at least:
   - Pothole deaths 2024: 2,385 of 1,77,175 (≈1.3%), MoRTH *Road Accidents in India 2024*, Table 3.5.
   - Two-wheeler 46.2% and pedestrian 20.6% of deaths, 2024 (MoRTH; also the hackathon page).
   - GCC after the 2026 rains: 13,227 potholes on 2,953 roads, 2,766 of them interior roads, 187 bus
     routes, 1,531 fixed (NewsBytes, 8 Nov 2026; figures attributed to GCC). Kodambakkam zone: 1,204
     potholes on 205 roads (same source).
   - GCC smartphone-camera AI survey (RoadMetrics): 419 km of bus routes + 100 km of footpaths, twice a
     year (NITI Frontier Tech, Jun 2025).
   - Mobile data ≈ ₹9.11 per GB (TRAI Annual Report 2024-25, Table 5).
   - Prior work: Boston Street Bump (2011–2014); MoRTH–IIT Madras–MapmyIndia MoU (Dec 2021) with Mappls
     pothole voice alerts; BIMSTEC 2026 "RoadWatch" citizen reporting problem.
   Use only `verified: yes` figures in the idea doc, deck and video. The owner verifies the rest.
2. **Honest framing of the impact case** (idea doc, deck, README): potholes are a small recorded cause
   (≈1.3% of deaths in 2024), and state-wise recording looks uneven; the case rests on **measured rider
   behaviour** (Change 1) and the **interior-road gap** (Change 8.3), not on crash totals. Speed breakers
   hit the same riders.
3. **Interior-road gap** — one deck slide and one idea-doc paragraph: GCC counted 2,766 of 2,953 pothole
   roads as interior roads, while the paid AI survey covers 419 km of bus routes twice a year; riders cover
   interior roads every day. Pitch line: "A survey vehicle sees a road twice a year. Riders see it every
   day, at near-zero marginal cost." No single ₹/km claim until Change 7 gives a measured number.
4. **Novelty slide:** credit Street Bump, Mappls pothole alerts (co-built by IIT Madras) and
   RoadWatch-style reporting first, then list what is new: two-rider sensor confirmation; automatic
   expiry when riders pass without a jolt; direction-aware warnings timed to speed; danger ranking by
   rider risk; measured behaviour change; open feed for existing systems; privacy by design.
5. **`docs/pilot-plan.md` update:**
   - Pilot: one GCC zone (suggest Kodambakkam), about 50 delivery or student riders, 4 weeks.
   - Measures: hazards found, share confirmed by a second rider, share matching GCC's own pothole list,
     days from first detection to repair, change in approach speed, heard rate.
   - Routes to fund and adopt: a GCC or TN Highways pilot under existing maintenance budgets; a
     CoERS-mentored pilot for shortlisted entries; later DPIIT recognition and GeM Startup Runway.
     Do not pitch Smart Cities Mission funding (it ended 31 Mar 2025).
   - Open source (AGPL-3.0) + OpenStreetMap fits the Government of India's open-source policy
     (source in evidence.md E14).
   - Running costs after the pilot: one small VM, measured data cost, city staff time to act on the list
     (the real cost, which already exists for complaints).
6. Update `submission/idea.md`, `deck_outline.md` and `video_script.md` to match items 1–5. Keep the deck
   at 10 slides by merging, not adding.

## Change 9 — Field trial with more than one rider (owner task; app support only)  [ONESHOT Part 6.3]
- `docs/ride-day.md`: recruit 2–3 friends or a college bike group for one evening on the same route;
  each phone is a separate device; all use the Field-trial consent level; list them as team members
  (team limit is 4) or as trial volunteers in the README.
- Add a `bumpahead trial-summary` CLI: riders, sessions, km, hazards candidate/confirmed, confirmations by a
  second rider. Output to `eval/results/trial_summary.csv`.

## Keep cut
Blockchain, gamification, repair-cost estimates, accounts, on-phone YOLO. Camera stays optional, only for
tagging hazard type on recorded clips.

## Do not break before Ride 1 (13 Dec)
Ride 1 needs: Field-trial consent level, the three marker buttons, uploads, and the tunnel. If Changes 1,
2 and 6 are not finished by tonight, ship the ride screen with the Field-trial level as default and the
three marker buttons first; the rest can follow.

## Final report additions
List: open **ASK** items (feed licence, GCC WhatsApp number and X handle, ward boundary file, Tamil
review), open citation items, and every `docs/evidence.md` row still `verified: no`.
</pasted_content id="7946">
