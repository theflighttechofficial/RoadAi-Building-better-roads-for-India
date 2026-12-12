# Privacy and rider safety

## Privacy: collect the least that works

| Data | Kept? | How |
|---|---|---|
| Name, phone number, email, account | **No** | There are no accounts |
| Device id | Yes | A random UUID made on the phone (`crypto.randomUUID()`), stored only in that browser. It links rides from one phone; it is not linked to a person |
| GPS track | Yes, trimmed | 1 Hz. Points within **200 m of the start and end** of each ride are deleted on the server when the ride finishes, so homes and workplaces do not appear. Unfinished rides are trimmed after 6 h |
| Jolts, MARK taps, warnings | Yes | Time, position, speed, heading and the jolt's size |
| Raw motion samples | Only in `collect` mode | For calibration and evaluation |
| Video | Only if the rider turns it on (`collect` mode) | Used offline to label hazards. Frames kept are the ones near jolts. Crop out faces and number plates before publishing any frame |
| Server logs | Method, path, status, time taken | No IP addresses, no request bodies |

Other rules:

- No third-party analytics, fonts or scripts. Fonts, icons and the map library are served from the
  app itself. Map tiles come from OpenStreetMap's tile servers, which see the map area viewed.
- CORS is off by default, so other websites cannot read the API from a visitor's browser.
- The ride data a rider downloads ("Download ride data") stays on their phone unless they share it.
- Deleting a ride: `bumpahead` stores everything per session id; `store.delete_session` removes a
  ride and everything derived from it. A pilot would expose this as a request by device id.

## Rider safety: the app must never distract

Design rules in the ride screen (`web/ride.html`):

1. **Nothing to do while moving.** Everything is chosen before Start. While riding, the screen shows
   one large status line and the warning flash. No reading is needed.
2. **Voice first.** Warnings are a short spoken phrase and a vibration, in the rider's language.
3. **Large targets.** MARK takes at least 40 % of the screen height and is for the **pillion**.
   Every other target is at least 64 px. Status text is at least 28 px.
4. **Hard to stop by accident.** Stop needs two taps within 3 seconds.
5. **No surprises mid-ride.** App updates are offered only after the ride stops.
6. **Pre-ride checklist.** Mount, volume and helmet must be ticked before Start is enabled.
7. **Warnings are advice.** The app never tells a rider to swerve. It says what is ahead and where.

## Safety rules for test rides

Everyone on a BumpAhead test ride follows these. The owner checks them before each ride
([ride-day.md](ride-day.md)).

- Helmets for rider and pillion. Daylight test rides first; night rides only on roads already
  ridden in daylight.
- Legal speeds and normal riding only. **Never steer into a pothole on purpose** to get a jolt.
- The rider never touches the phone while moving. The pillion handles MARK and anything else.
- A rigid handlebar mount, checked before each ride.
- Stop the ride (and the test) in heavy rain, poor visibility, or if anyone feels unsafe.
- Field-log measurements are taken from the roadside, with a second person watching traffic and
  a reflective vest. Never stand in a moving lane.
- No rider is asked to change how they ride for the A/B test: the only difference between
  `ride` and `ride_control` is whether the warning plays.
