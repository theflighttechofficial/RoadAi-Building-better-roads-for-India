# Privacy and rider safety

## Privacy: collect the least that works

The full privacy design is in [privacy.md](privacy.md): two consent levels (Rider by default for public use,
Field-trial by opt-in and preselected during the Dec 2026 field trial, D19), what each sends, retention (`bumpahead purge`), "Delete my data", and a
table against the DPDP Act 2023. In short:

| Data | Rider level (default) | Field-trial level |
|---|---|---|
| Name, phone number, email, account | **Never** | **Never** |
| Device id | A random UUID made in the browser; links rides from one phone, not to a person | Same |
| Jolts, clean passes, marker taps, warnings | Yes | Yes |
| GPS track | **No** | 1 Hz, minus 200 m at the start and end of every ride |
| Raw motion samples | **No** | `collect` mode only |
| Video | **No** | Only if switched on, `collect` mode only |
| Server logs | Method, path, status, time taken. No IP addresses, no bodies | Same |

Other rules:

- No third-party analytics, fonts or scripts. Fonts, icons and the map library are served from the
  app itself. Map tiles come from OpenStreetMap's tile servers, which see the map area viewed.
- CORS is off by default, so other websites cannot read the API from a visitor's browser.
- "Send to the city" on the map opens WhatsApp, X or the share sheet with a pre-filled message.
  The person sends it; BumpAhead never posts anything by itself.

## Rider safety: the app must never distract

Design rules in the ride screen (`web/ride.html`):

1. **Nothing to do while moving.** Everything is chosen before Start. While riding, the screen shows
   one large status line and the warning flash. No reading is needed.
2. **Voice first.** Warnings are a short spoken phrase and a vibration, in the rider's language.
3. **Large targets.** Three marker buttons (POTHOLE, SPEED BREAKER, OTHER) sit in the bottom half,
   each at least 25 % of the screen height, for the **pillion**. After a warning plays, a large
   HEARD button shows for 10 s, also for the pillion, who asks the rider. Every other target is at
   least 64 px. Status text is at least 28 px.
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

## Legal and device notes

- **Phone use while riding.** Since 1 Oct 2020 a device may be used while driving "solely for
  route navigation by fixing the device on the dashboard of the vehicle" without disturbing the
  driver's concentration (Motor Vehicles (Driving) (Amendment) Regulations 2020;
  [evidence.md](evidence.md) E11). A two-wheeler has no dashboard, and the rule does not say how it
  applies to a handlebar-mounted phone, so treat it as a grey area.
  BumpAhead is built so the rider never touches or reads the phone while moving: voice only, and the
  pillion handles every button.
- **Android is recommended for collecting data.** Apple warns that high-amplitude vibration from
  motorcycle engines can degrade iPhone cameras and might degrade their image stabilisation. Use a vibration-damping mount
  and keep the camera optional (Apple Support HT212803; [evidence.md](evidence.md) E12).
