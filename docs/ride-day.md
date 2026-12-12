# Ride day checklist

For the owner and the pillion on each test ride. Safety rules: [privacy-safety.md](privacy-safety.md).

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
- The pillion taps **MARK** each time the bike goes over a pothole, and only then.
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
bumpahead calibrate --session <id>      # first pillion ride only; read the CSV, edit config by hand
bumpahead verify --session <id>         # if video was recorded and the model is trained
make eval                               # writes eval/results/
python scripts/make_sample.py --list    # after Ride 1: pick a session
python scripts/make_sample.py --session <id> --start 120 --duration 180   # cut the judges sample
```

- [ ] Copy videos and downloaded JSON to `data/raw/` (not committed)
- [ ] Check `eval/results/summary.md` says `Data source: real`
