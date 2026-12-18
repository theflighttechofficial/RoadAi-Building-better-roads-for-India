# Ride day checklist

For the owner and the pillion on each test ride. Safety rules: [privacy-safety.md](privacy-safety.md).

## More than one rider

A hazard is confirmed when two separate rides hit it, and the trial summary counts a hazard as
"confirmed by a second rider" only when the rides came from two different phones. So recruit 2–3
friends or a college bike group for one evening on the same route.

- Each rider uses their own phone: every phone is a separate anonymous device.
- Every phone chooses **Field-trial participant** on the first-run consent screen (Ride 1 and
  Ride 2 must use this level: the evaluation needs the tracks).
- List them in the README as team members (the team limit is 4) or as trial volunteers. Ask each
  one first, and use only the name they agree to.
- Same safety rules for everyone ([privacy-safety.md](privacy-safety.md)).

## The day before

- [ ] Phone charged; USB charger on the bike if the ride is longer than an hour
- [ ] Laptop: `make test` passes; `make demo` starts
- [ ] `cloudflared` installed ([phone-testing.md](phone-testing.md))
- [ ] Route and its field log ready (`eval/field_log.csv`)
- [ ] Weather noted: if rain is forecast, decide whether this is a rain ride (and log it)

## Before leaving

- [ ] Laptop: `bumpahead serve --host 0.0.0.0` (not `make demo`: it adds made-up hazards), then
      `cloudflared tunnel --url http://localhost:8000`; note the https URL
- [ ] Phone: open `https://<tunnel>/ride.html`; "Add to Home screen" once
- [ ] First run only: choose **Field-trial participant** on the consent screen. The Ride page shows
      "Data shared: Field trial" under the title; if it says "Rider", tap **Change**
- [ ] Phone volume up; Do Not Disturb on; auto-lock is handled by the app
- [ ] Mount rigid; phone cannot rotate when pushed
- [ ] Vehicle chosen on the ride screen (**Two-wheeler** for a bike ride; there is no default)
- [ ] Choose the mode:
  - Ride 1 (day and night): **Collect**, camera on, pillion marking
  - Ride 2: confirmation run in **Collect**, then A/B on a stored segment (see "Ride 2 protocol")
- [ ] Voice language; tick "Raining now" if it is
- [ ] Pre-ride checklist ticked; GPS accuracy shows 10 m or better before moving
- [ ] Helmets on

## On the ride

- The rider rides normally at legal speeds and never touches the phone.
- The pillion taps a marker button each time the bike goes over a hazard, and only then:
  **POTHOLE**, **SPEED BREAKER**, or **OTHER** (manhole, joint, rough patch).
- After a warning plays (Ride mode), a green **HEARD** button shows for 10 s. The pillion asks the
  rider and taps it if the rider heard the warning. No tap is fine: it is logged as unknown.
- Never steer into a pothole on purpose.
- If the app shows "Offline", keep riding: data is saved on the phone and sent later.

## After each run

- [ ] Stop the bike, then tap **Stop** twice
- [ ] The summary card shows the ride; tap **Send now** if uploads are waiting
- [ ] Tap **Download ride data** as a backup (and **Download video** if recorded)
- [ ] Note in a text file: run number, mode, start time, weather, anything odd

## Ride 2 protocol (D19)

Ride 2 must use the **Field-trial** level (the consent screen preselects it; the Ride page must
say "Data shared: Field trial"). Do not change the bump thresholds before Ride 2.

**(a) Confirmation run.** Ride the full route once in **Collect** mode, passenger marking. A
hazard is confirmed when two separate rides hit it (`CONFIRM_MIN_SESSIONS` = 2). On the Ride 1
route, Ride 1's jolts count as the first ride; on a new route, ride it twice. Then on the laptop:

```bash
bumpahead rebuild        # prints "Confirmed hazards: N"
```

**(b) Pick the A/B segment.** On the hazard map (`/map.html`), choose a 1–2 km stretch with at
least 4 confirmed hazards. Note the latitude and longitude of its two ends, and store it:

```bash
bumpahead segment --name ride2-ab --from-lat 13.0xxxx --from-lon 80.2xxxx --to-lat 13.0xxxx --to-lon 80.2xxxx
```

It prints the length and the number of confirmed hazards inside it (within 50 m of the line
between the ends) and warns if the segment is outside 1–2 km or has fewer than 4. E5 scores
only the hazards inside the newest stored segment.

**(c) A/B runs.** On that segment only, alternate **Ride** (warnings on) and **Control** (warnings
off, logged), 3 runs of each: Ride, Control, Ride, Control, Ride, Control. Same rider, same
direction, similar traffic. Stop and start a new session for each run. The passenger taps
**HEARD** when the rider heard a warning.

**(d) After.** `bumpahead eval` (all), then the steps under "Back at the laptop".

## Car test (phone on the dashboard, passenger marks)

A car ride is a **car proxy**, never a two-wheeler result. The bump thresholds were set for a
handlebar mount, and a car's suspension damps jolts, so expect fewer detections. Every result from
it is reported separately with `vehicle_type=car` and labelled "car proxy".

Tunnel (Windows, two terminals, from the repo folder):

1. Terminal 1: `.venv\Scripts\bumpahead.exe serve --host 0.0.0.0`. Use `serve`, not `make demo`,
   so no new demo data is added.
2. Terminal 2: `& "C:\Program Files (x86)\cloudflared\cloudflared.exe" tunnel --url http://localhost:8000`.
   If `cloudflared` is "not recognized", use this full path or open a new terminal.
3. Copy the `https://….trycloudflare.com` URL it prints. It is also shown at
   `http://127.0.0.1:20241/quicktunnel`.
4. Open `https://<tunnel>/ride.html` on the phone. Leave the laptop plugged in, awake and online,
   and both terminals running until every upload is sent. A restarted tunnel has a new URL, and
   data waiting on the phone stays with the old URL; if that happens, use **Download ride data**
   and `bumpahead import-session <file>`.

On the phone, before the car moves:

- [ ] Consent: **Field-trial participant** (the ride page shows "Data shared: Field trial"; if it
      says "Rider", tap **Change**). Field trial sends the track, which E3, E4 and E5 need.
- [ ] Vehicle: **Car**. The choice is remembered for the next ride; set it back to
      **Two-wheeler** before a bike ride.
- [ ] Phone in a rigid dashboard or windscreen mount, screen towards the passenger. It must not
      block the driver's view or an airbag.
- [ ] Mode:
  - **Collect**: sense only, no warnings. Use for the first run on a route.
  - **Ride**: warnings on (voice plays). Use for an A/B "on" run.
  - **Control**: warnings off (logged, not played). Use for an A/B "off" run.
  Alternate **Ride** and **Control** runs on the same route, at least 3 each.
- [ ] Voice language; tick **Raining now** if it is.
- [ ] Checklist ticked (mount, volume, the passenger knows the three buttons); GPS 10 m or better.
- [ ] Do not drive Sardar Patel Road (Adyar to Guindy) in Ride mode: the demo data has made-up
      hazards there and the phone will warn for them.

On the drive:

- The driver drives normally and never touches the phone.
- The passenger taps **POTHOLE**, **SPEED BREAKER** or **OTHER** each time a wheel goes over a
  hazard, and only then. After a warning in Ride mode, the passenger taps **HEARD** if the
  driver heard it.
- At the end, park, then the passenger taps **Stop** twice, then **Send now**, then
  **Download ride data** as a backup.

## Back at the laptop

```bash
bumpahead rebuild                       # hazards from all rides
bumpahead trial-summary                 # riders, sessions, km, hazards, second-rider confirmations
bumpahead calibrate --session <id>      # first pillion ride only; read the CSV, edit config by hand
bumpahead verify --session <id>         # if video was recorded and the model is trained
make eval                               # writes eval/results/
python scripts/make_sample.py --list    # after Ride 1: pick a session
python scripts/make_sample.py --session <id> --start 120 --duration 180   # cut the judges sample
```

- [ ] Copy videos and downloaded JSON to `data/raw/` (not committed)
- [ ] Check `eval/results/summary.md` says `Data source: real`
- [ ] Optional, after the evaluation: `bumpahead purge --older-than 30` keeps the 30-day retention
      promise once the raw data is no longer needed
