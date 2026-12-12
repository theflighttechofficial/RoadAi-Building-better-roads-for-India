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

- [ ] Laptop: `bumpahead serve --host 0.0.0.0` (or `make demo`), then
      `cloudflared tunnel --url http://localhost:8000`; note the https URL
- [ ] Phone: open `https://<tunnel>/ride.html`; "Add to Home screen" once
- [ ] First run only: choose **Field-trial participant** on the consent screen. The Ride page shows
      "Data shared: Field trial" under the title; if it says "Rider", tap **Change**
- [ ] Phone volume up; Do Not Disturb on; auto-lock is handled by the app
- [ ] Mount rigid; phone cannot rotate when pushed
- [ ] Choose the mode:
  - Ride 1 (day and night): **Collect**, camera on, pillion marking
  - Ride 2 (A/B): alternate **Ride** and **Control** runs, at least 3 each, same rider, similar time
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
