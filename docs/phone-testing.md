# Testing on a phone

Phone browsers only give motion sensors and GPS to pages served over HTTPS (or `localhost`).
For testing, run the server on a laptop and open it on the phone through a free Cloudflare quick
tunnel. The quick tunnel needs no account.

## 1. Start the server on the laptop

```bash
make demo            # or: .venv/Scripts/bumpahead serve   (Windows)
```

The server listens on http://localhost:8000.

## 2. Open an HTTPS tunnel

Install `cloudflared` once:

- Windows: `winget install --id Cloudflare.cloudflared`
- macOS: `brew install cloudflared`
- Linux: see https://developers.cloudflare.com/cloudflare-one/connections/connect-networks/downloads/

Then run, in a second terminal:

```bash
cloudflared tunnel --url http://localhost:8000
```

It prints a URL like `https://random-words.trycloudflare.com`. The URL changes every time you
start the tunnel. Anyone with the URL can reach your server while the tunnel runs, so stop it
(Ctrl+C) when you finish.

## 3. On the phone

1. Open `https://<tunnel-url>/ride.html` in Chrome (Android) or Safari (iPhone).
2. Choose the mode, voice language and conditions.
3. Mount the phone firmly on the handlebar. A rigid mount gives fewer false bumps.
4. Tap **Start**. Allow motion (iPhone asks), location and, if chosen, camera.
5. Check the GPS accuracy figure. Wait until it shows 10 m or less before riding.
6. Ride. The pillion taps **MARK** each time the bike goes over a pothole. The rider never
   touches the phone while moving.
7. When stopped, tap **Stop** twice.

Data is kept on the phone and sent every 30 s. If the network drops, it is sent later. After the
ride, **Download ride data** saves the ride as a JSON file. Import it on the laptop with
`bumpahead import-session FILE.json` if the upload did not reach the server.

## 4. Check the data arrived

```bash
sqlite3 data/bumpahead.db "select mode, count(*) from session group by mode;"
sqlite3 data/bumpahead.db "select count(*) from bumpevent;"
```

Or open http://localhost:8000/docs and call `GET /api/sessions/{id}/export`.

## Fallback: Sensor Logger app

If the web app cannot get sensor access on a phone, record with the free **Sensor Logger** app
(Android and iPhone). Turn on *Accelerometer*, *Gravity* (or *Total Acceleration*) and
*Location*. Export the recording as a ZIP of CSV files, then:

```bash
bumpahead import-sensorlogger recording.zip
```

The importer runs the same bump detector as the web app. Its column names were written from the
app's documentation: check the first real export and fix `bumpahead/importers/sensor_logger.py` if
they differ.

## Known browser limits

- iPhone: motion permission must be granted from the Start tap each session.
- Screen lock: the app asks the browser to keep the screen on (Screen Wake Lock API). If the
  browser does not support it, set the phone's auto-lock to "never" while riding.
- Audio: warnings can only play after the Start tap. Keep the phone's media volume up.
- Background: if the browser tab is hidden or the phone locks, sensing stops. Keep the ride
  screen open.
